"""c12 - parsing: a small sectioned configuration format with strings, nested lists and strict errors.

What the seed decides - every item is stated in the prompt and changes what a correct parser has to
do (12,288 different formats: 256 notations x 48 sets of rules):
  * the NOTATION (256): the comment character (4), the assignment separator (4, two of them two
    characters long), the two boolean words (4 pairs), the quote character of strings (2) and the
    separator between the names of a section header (2);
  * the RULES (48 sets = 2 x 2 x 2 x 3 x 2, five choices that do not depend on each other; RULE_KEYS):
      plus      whether an integer may carry a `+` sign (2);
      any_case  whether the boolean words are recognised in lower case only or in any letter case (2);
      trailing  whether a list may end in one trailing comma, or a trailing comma is an error (2);
      repeat    what a second assignment to a key of the same table does: an error, the last value
                counts, or the first value counts (3);
      parents   whether a section header creates the parent tables that are missing, or every
                parent must have a header of its own first (2);
  * the example (names, numbers).

build() returns the drawn rules as `_rules` - what the generator compares with the rules of the
public instance - and the whole drawn specification as `_spec` (the generator writes neither into
a set): two instances with the same `_spec` have the same notation and the same rules and differ
in their data and example only, so an answer that is correct for one is correct for the other.

How two sets of rules are told apart. Every choice has hand-written hidden cases of its own (the
block "the five seeded rules" in build()), and the verdict of each of these cases depends on that
one choice and on nothing else that is drawn: a `+` sign, a boolean word with capital letters, a
list that ends in a comma, a key that is assigned twice, a header whose parent has no header. Two
different sets of rules differ in at least one choice, so the reference answer of one fails a
hand-written case of the other, whatever the random documents hold. selftest.py runs all 48 x 47
ordered pairs (check_c12_rule_sets). Until 2026-12-09 the family had the first two choices only:
4 sets of rules, so that a season had one of 3 besides the public one.

The public instance. The reference answer of the public instance was published before the family
was widened (ref_public/c12_config_parse.py, the first publication of 2026-12-09, 117 lines).
It is the answer for these rules: a `+` sign and
any letter case are allowed, a trailing comma is an error, a repeated key is an error, parent
tables are created. The public instance must keep exactly this set: the generator never gives a
season the set of the public instance, but it would give it any other - also the set of an answer
that is already outside. So the three new choices are drawn in such a way that the public seed
gets the old behaviour (REPEATS, PARENTS and draw() below), and the reference answer of the public
instance is, byte for byte, the file that was committed. check_c12_rule_sets of selftest.py fails
when the public instance has another set of rules. Whoever adds a rule or changes a draw must
keep the public seed on this set.
"""
from lib import harness as H

# The answer templates are raw strings: what you read is the source text that is written out.
# A line that holds nothing but <<TRAILING>>, <<HEADER>> or <<STORE>> stands for the lines of one
# seeded rule (the tables TRAILING, HEADER and STORE below; answer() puts them in).
REF = r'''
import re

COMMENT = "<<COMMENT>>"
SEP = "<<SEP>>"
PATH_SEP = "<<PATH>>"
QUOTE = <<QUOTE>>
TRUE, FALSE = "<<TRUE>>", "<<FALSE>>"
_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_WORD = re.compile(r"<<SIGN>>[0-9]+|[A-Za-z]+")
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
<<TRAILING>>
    m = _WORD.match(s, i)
    if not m:
        raise ValueError("bad value")
    word = m.group()
    if <<WORD>> == TRUE:
        return True, m.end()
    if <<WORD>> == FALSE:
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
<<HEADER>>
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
<<STORE>>
    return root
'''.lstrip("\n")

# ---- the lines of the three seeded rules that change the structure of the parser ----------------
# trailing: may a list end in one comma? Inside the loop over the items of a list, after a comma
# and the blanks that follow it.
TRAILING = {
    False: "",
    True: r'''
            if i < len(s) and s[i] == "]":
                return items, i + 1
'''.lstrip("\n"),
}
# parents: a section header whose parent tables are missing. "created": every table on the path
# is made on the way. "declared": only the table of the last name is made; a missing parent is an
# error.
HEADER = {
    "created": r'''
            table = root
            for name in line[1:-1].split(PATH_SEP):
                if not _IDENT.fullmatch(name):
                    raise ValueError("bad section name")
                if name not in table:
                    table[name] = {}
                table = table[name]
                if not isinstance(table, dict):
                    raise ValueError("section name is already a value")
'''.lstrip("\n"),
    "declared": r'''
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
'''.lstrip("\n"),
}
# A wrong answer: a header of several names kept as ONE key of the root table.
FLAT_HEADER = r'''
            for name in line[1:-1].split(PATH_SEP):
                if not _IDENT.fullmatch(name):
                    raise ValueError("bad section name")
            table = root.setdefault(line[1:-1], {})
            if not isinstance(table, dict):
                raise ValueError("section name is already a value")
'''.lstrip("\n")
# repeat: a key that is assigned again in the same table. In all three a key never replaces a
# sub-table.
STORE = {
    "error": r'''
        if key in table:
            raise ValueError("duplicate key %r" % key)
        table[key] = value
'''.lstrip("\n"),
    "last": r'''
        if isinstance(table.get(key), dict):
            raise ValueError("key %r names a section" % key)
        table[key] = value
'''.lstrip("\n"),
    "first": r'''
        if isinstance(table.get(key), dict):
            raise ValueError("key %r names a section" % key)
        table.setdefault(key, value)
'''.lstrip("\n"),
}

W_LITERAL = r'''
import ast
import re

COMMENT = "<<COMMENT>>"
SEP = "<<SEP>>"
PATH_SEP = "<<PATH>>"
QUOTE = <<QUOTE>>
TRUE, FALSE = "<<TRUE>>", "<<FALSE>>"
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
<<HEADER>>
            continue
        key, sep, rest = line.partition(SEP)
        key = key.strip()
        if not sep or not _IDENT.fullmatch(key):
            raise ValueError("bad line")
        value = _value(rest.strip())
<<STORE>>
    return root
'''.lstrip("\n")

# The classic string-decoding bug, in both orders.
SEQ_UNESCAPE = r'''
def _unescape(body):
    return body.replace("\\n", "\n").replace("\\t", "\t").replace("\\" + QUOTE, QUOTE).replace("\\\\", "\\")
'''
SEQ_UNESCAPE_BACKSLASH_FIRST = r'''
def _unescape(body):
    return body.replace("\\\\", "\\").replace("\\" + QUOTE, QUOTE).replace("\\n", "\n").replace("\\t", "\t")
'''

KEYS = ["name", "port", "debug", "paths", "retries", "owner", "tags", "limit", "mode", "hosts", "level", "title",
        "depth", "flags", "color", "width", "shape", "notes"]
SECTIONS = ["server", "client", "cache", "log", "tls", "auth", "db", "ui"]

COMMENTS = ["#", ";", "%", "!"]
SEPS = ["=", ":", "->", ":="]
BOOLS = [("yes", "no"), ("on", "off"), ("true", "false"), ("enabled", "disabled")]
QUOTES = ['"', "'"]
PATHS = [".", "/"]
SWAP_QUOTES = str.maketrans("\"'", "'\"")
REPEATS = ["last", "error", "first"]            # a key that is assigned again: the last value, an error, the first value
PARENTS = ["created", "declared"]               # the missing parent tables of a header: created, or an error
# The order of REPEATS and of PARENTS and the comparison `>=` of `trailing` in draw() are chosen: with
# them the PUBLIC seed draws, for the three new choices, what the module did before the widening (a
# trailing comma is an error, a repeated key is an error, parent tables are created). The module
# docstring says why ("The public instance"); selftest.py holds the public instance to it. The
# order decides which seed gets which set, nothing else: the 48 sets stay equally likely.
# The entries of a specification that are RULES (`_rules`): they change what a parser has to do.
# The other entries are notation - the signs and words the same rules are written with.
RULE_KEYS = ("plus", "any_case", "trailing", "repeat", "parents")


def draw(rng):
    """The seeded format of one instance. The draws up to `any_case` are those of the module before the
    widening, in the same order: a seed keeps its notation and its first two rules. The three new
    draws follow them."""
    true, false = rng.choice(BOOLS)
    return {"comment": rng.choice(COMMENTS), "sep": rng.choice(SEPS), "true": true, "false": false,
            "quote": rng.choice(QUOTES), "path": rng.choice(PATHS),
            "plus": rng.random() < 0.5,             # an integer may carry a + sign
            "any_case": rng.random() < 0.5,         # the boolean words count in any letter case
            "trailing": rng.random() >= 0.5,        # a list may end in one trailing comma (`>=`: see REPEATS)
            "repeat": rng.choice(REPEATS),
            "parents": rng.choice(PARENTS)}


def all_rule_sets():
    """Every set of rules draw() can return, each equally likely: 48 dicts with the keys RULE_KEYS."""
    for n in range(8):
        for repeat in REPEATS:
            for parents in PARENTS:
                yield {"plus": bool(n & 1), "any_case": bool(n & 2), "trailing": bool(n & 4),
                       "repeat": repeat, "parents": parents}


def all_specs():
    """Every format draw() can return (for tests that build each of them): 256 notations x 48 sets
    of rules."""
    for comment in COMMENTS:
        for sep in SEPS:
            for true, false in BOOLS:
                for quote in QUOTES:
                    for path in PATHS:
                        for rules in all_rule_sets():
                            yield dict({"comment": comment, "sep": sep, "true": true, "false": false, "quote": quote,
                                        "path": path}, **rules)


def answer(template, p, header=None, **change):
    """The template filled in for the format `p`, or for `p` with some items changed. `header`: other
    lines for the walk along a section header than those of the format (a wrong answer)."""
    p = dict(p, **change)
    for name, lines in (("TRAILING", TRAILING[p["trailing"]]), ("HEADER", header or HEADER[p["parents"]]),
                        ("STORE", STORE[p["repeat"]])):
        template = template.replace("<<%s>>\n" % name, lines)
    return H.fill(template, COMMENT=p["comment"], SEP=p["sep"], PATH=p["path"], QUOTE=repr(p["quote"]),
                  TRUE=p["true"], FALSE=p["false"], **{k: v for k, v in (
                      ("SIGN", "[-+]?" if p["plus"] else "-?"), ("WORD", "word.lower()" if p["any_case"] else "word"))
                      if "<<%s>>" % k in template})


def build(rng, _spec=None):
    p = _spec or draw(rng)
    comment, sep, true, false, Q, D = p["comment"], p["sep"], p["true"], p["false"], p["quote"], p["path"]
    O = "'" if Q == '"' else '"'                # the quote character that does NOT delimit strings
    other_path = "/" if D == "." else "."
    repeat, created = p["repeat"], p["parents"] == "created"
    ref = answer(REF, p)
    fn = H.exec_source(ref)["parse_config"]

    # The hand-written cases below are written for double-quoted strings; q() turns a config text,
    # and qv() an expected value, into the same case for the format whose strings use single quotes.
    q = (lambda s: s) if Q == '"' else (lambda s: s.translate(SWAP_QUOTES))

    def qv(v):
        if isinstance(v, str):
            return q(v)
        if isinstance(v, list):
            return [qv(x) for x in v]
        if isinstance(v, dict):
            return {k: qv(x) for k, x in v.items()}
        return v

    def rstr():
        # Several pieces put a BACKSLASH in front of the letter n or t (or of a quote) as data. In the
        # file that is an escaped backslash followed by a plain letter; a decoder that replaces the
        # escapes one after the other reads a newline or a tab there. No hidden string had that
        # combination before 2026-12-05, and such a decoder passed every case.
        pieces = ["alpha", "b c", comment, " %s not a comment" % comment, Q + "q" + Q, "\\", "[x]", ",", sep, "\n", "\t", "", "7",
                  true, "a%sb" % comment, "\\n", "\\t", "\\new", "\\table", "n", "t", "\\" + Q, O, "it%ss" % O, D]
        return "".join(rng.choice(pieces) for _ in range(rng.randint(0, 3)))

    def rval(depth=0):
        r = rng.random()
        if r < 0.3:
            return rng.choice([0, 1, -1, 42, -17, 1000000, 8080])
        if r < 0.45:
            return rng.random() < 0.5
        if r < 0.75 or depth >= 2:
            return rstr()
        return [rval(depth + 1) for _ in range(rng.randint(0, 4))]

    def show(v, loose):
        if v is True or v is False:
            word = true if v else false
            if loose and p["any_case"]:
                word = rng.choice([word, word, word.upper(), word.capitalize()])
            return word
        if isinstance(v, int):
            return ("+" if loose and p["plus"] and v >= 0 and rng.random() < 0.3 else "") + str(v)
        if isinstance(v, str):
            return Q + v.replace("\\", "\\\\").replace(Q, "\\" + Q).replace("\n", "\\n").replace("\t", "\\t") + Q
        gap = (lambda: rng.choice(["", " ", "  "])) if loose else (lambda: "")
        # where the format allows it: now and then the one trailing comma, after the last item
        end = "," + gap() if loose and p["trailing"] and v and rng.random() < 0.3 else ""
        return "[" + gap() + ("," + (" " if not loose else gap())).join(show(x, loose) + gap() for x in v) + end + "]"

    def render(doc, loose=True):
        lines = []

        def assign(k, v):
            pad = (lambda: rng.choice(["", " ", "   "])) if loose else (lambda: " ")
            tail = (rng.choice(["", "", "  %s trailing note" % comment, " %s" % comment]) if loose else "")
            lines.append((rng.choice(["", "  ", "\t"]) if loose else "") + k + pad() + sep + pad() + show(v, loose) + tail)

        def emit(table, path):
            for k, v in table.items():
                if not isinstance(v, dict):
                    # where the format lets a key be assigned again: now and then a second value, one that
                    # does not count - before the real one when the last assignment counts, after it when
                    # the first one does
                    values = [v, rval()] if loose and repeat != "error" and rng.random() < 0.15 else [v]
                    for value in (values[::-1] if repeat == "last" else values):
                        assign(k, value)
                    if loose and rng.random() < 0.2:
                        lines.append(rng.choice(["", "   ", "%s a comment line" % comment, "  %s x %s 1" % (comment, sep)]))
            for k, v in table.items():
                if isinstance(v, dict):
                    head = "[" + D.join(path + [k]) + "]" + ("  %s section" % comment if loose and rng.random() < 0.3 else "")
                    inner = {x: t for x, t in v.items() if isinstance(t, dict)}
                    if loose and created and inner and rng.random() < 0.4:
                        # where a header creates its parents: now and then the nested tables first, with no
                        # header of this table before them; its own header then names a table that exists
                        emit(inner, path + [k])
                        lines.append(head)
                        emit({x: t for x, t in v.items() if x not in inner}, path + [k])
                    else:
                        lines.append(head)
                        emit(v, path + [k])
        emit(doc, [])
        return "\n".join(lines) + ("\n" if rng.random() < 0.5 else "")

    def rdoc():
        doc = {k: rval() for k in rng.sample(KEYS, rng.randint(0, 4))}
        for s in rng.sample(SECTIONS, rng.randint(0, 3)):
            sec = {k: rval() for k in rng.sample(KEYS, rng.randint(1, 3))}
            if rng.random() < 0.5:
                sub = rng.choice([x for x in SECTIONS if x != s])
                sec[sub] = {k: rval() for k in rng.sample(KEYS, rng.randint(1, 2))}
            doc[s] = sec
        return doc

    def same(got, want):
        """Equal values of equal types: True is not 1."""
        if type(got) is not type(want):
            return False
        if isinstance(want, dict):
            return set(got) == set(want) and all(same(got[k], want[k]) for k in want)
        if isinstance(want, list):
            return len(got) == len(want) and all(same(a, b) for a, b in zip(got, want))
        return got == want

    for _ in range(400):                      # cross-check: parser against the renderer's source structure
        doc = rdoc()
        text = render(doc)
        assert same(fn(text), doc), text

    cases = []

    def ok(label, text, want=None):
        got = fn(text)
        if want is not None:
            assert same(got, want), (label, got, want)
        cases.append({"label": label, "args": (text,), "want": got})

    def bad(label, text):
        try:
            fn(text)
        except ValueError:
            cases.append({"label": label, "args": (text,), "raises": "ValueError"})
            return
        raise AssertionError("reference accepts %r" % text)

    def rule(allowed, label, text, want):
        """A case whose verdict is this instance's seeded rule: accepted with `want`, or an error."""
        if allowed:
            ok(label, text, want)
        else:
            bad(label, text)

    def again(label, text, last, first):
        """A case in which a key is assigned more than once: an error, or the result when the last
        assignment counts (`last`) or the first one (`first`) - this instance's seeded rule."""
        if repeat == "error":
            bad(label, text)
        else:
            ok(label, text, last if repeat == "last" else first)

    S, C = sep, comment
    ok("empty text", "", {})
    ok("comments and blank lines only", "%s only\n\n   \n\t%s x\n" % (C, C), {})
    ok("scalars", q("a %s 1\nb%s-20\nc %s %s\nd%s%s\ne %s \"hi\"" % (S, S, S, true, S, false, S)),
       {"a": 1, "b": -20, "c": True, "d": False, "e": "hi"})
    ok("comment character inside a string", q('path %s "a%sb" %s real comment' % (S, C, C)), {"path": "a%sb" % C})
    ok("escapes", q('msg %s "say \\"hi\\"\\n\\tend \\\\ done"' % S), qv({"msg": 'say "hi"\n\tend \\ done'}))
    ok("escaped quote before a comment character", q('v %s "x\\"%sy" %s c' % (S, C, C)), qv({"v": 'x"%sy' % C}))
    ok("string ending in a backslash", q('v %s "dir\\\\" %s c' % (S, C)), {"v": "dir\\"})
    # Escapes are decoded in ONE pass from left to right: an escaped backslash is finished, whatever
    # letter follows it. (Config text is written with raw strings here: what you see is the file.)
    ok("escaped backslash before the letters n and t", q(r'p %s "C:\\new\\table"' % S), {"p": "C:\\new\\table"})
    ok("escaped backslash before n, alone", q(r'p %s "\\n"' % S), {"p": "\\n"})
    ok("escaped backslash before t, then a tab escape", q(r'p %s "\\t\t"' % S), {"p": "\\t\t"})
    ok("two escaped backslashes before n", q(r'p %s "\\\\n"' % S), {"p": "\\\\n"})
    ok("escaped backslash, then a newline escape", q(r'p %s "x\\\ny"' % S), {"p": "x\\\ny"})
    ok("escaped backslash before an escaped quote", q(r'p %s "a\\\"b"' % S), qv({"p": 'a\\"b'}))
    ok("escaped backslashes in a list", q(r'p %s ["\\n", "\n", "n\\", "\\\\t"]' % S), {"p": ["\\n", "\n", "n\\", "\\\\t"]})
    ok("string that looks like other syntax", q('v %s "[a, b] %s 1"' % (S, S)), {"v": "[a, b] %s 1" % S})
    ok("the other quote character inside a string is data", q('v %s "it\'s"' % S), qv({"v": "it's"}))
    ok("other quote characters next to the comment character", q('v %s "\'%s\'" %s \'c\'' % (S, C, C)), qv({"v": "'%s'" % C}))
    ok("lists", q("v %s [1, [2, 3], [], \"x,y\", %s]\nw %s [ ]" % (S, true, S)), {"v": [1, [2, 3], [], "x,y", True], "w": []})
    ok("sections", q("top %s 1\n[srv]\nport %s 80\n[srv%stls]\non_ %s %s\n[db]\nname %s \"x\"" % (S, S, D, S, true, S)),
       {"top": 1, "srv": {"port": 80, "tls": {"on_": True}}, "db": {"name": "x"}})
    # In the cases of this block every parent table has a header of its own before it is used, no key
    # is assigned twice and no list ends in a comma: their verdicts are the same under every set of
    # rules. What the seeded rules decide is in the block "the five seeded rules" below.
    ok("nested headers, one level at a time", "[a]\n[a%sb]\n[a%sb%sc]\nk %s 1" % (D, D, D, S), {"a": {"b": {"c": {"k": 1}}}})
    ok("header may be reopened", "[a]\nx %s 1\n[b]\ny %s 2\n[a]\nz %s 3" % (S, S, S), {"a": {"x": 1, "z": 3}, "b": {"y": 2}})
    ok("nested header reopened after its parent", "[a]\ny %s 2\n[a%sb]\nx %s 1\n[a]\nw %s 5\n[a%sb]\nz %s 3" % (S, D, S, S, D, S),
       {"a": {"y": 2, "w": 5, "b": {"x": 1, "z": 3}}})
    ok("same key in different tables", "k %s 1\n[a]\nk %s 2\n[a%sb]\nk %s 3" % (S, S, D, S), {"k": 1, "a": {"k": 2, "b": {"k": 3}}})
    ok("header with a trailing comment, empty section", "[a] %s note\n[b]" % C, {"a": {}, "b": {}})
    ok("indentation and tabs", "\t  a\t%s\t5  \n   [s]   \n\t b %s [ 1 ,2 ]\t" % (S, S), {"a": 5, "s": {"b": [1, 2]}})
    n_before = len(cases)
    for i in range(14):
        doc = rdoc()
        ok("random document %d" % (i + 1), render(doc), doc)
    random_cases = cases[n_before:]
    # The five seeded rules: each verdict is this instance's rule. A case of this block asks about ONE
    # of the five and holds nothing the other four decide (no `+` sign, capital boolean word, list
    # ending in a comma, repeated key or header without its parent outside its own group), so two
    # instances that differ in one rule differ in the verdict of that rule's cases - and the
    # reference answer of one set of rules fails these cases of every other set (the module
    # docstring; selftest.py runs all 48 x 47 pairs).
    rule(p["plus"], "plus sign", "a %s +5" % S, {"a": 5})
    rule(p["plus"], "plus signs in a list", "a %s [+1, -2, +0, 3]" % S, {"a": [1, -2, 0, 3]})
    rule(p["plus"], "plus sign without spaces around the separator", "n%s+12" % S, {"n": 12})
    rule(p["any_case"], "boolean with a capital letter", "a %s %s" % (S, true.capitalize()), {"a": True})
    rule(p["any_case"], "booleans in upper case in a list", "a %s [%s, %s, %s]" % (S, false.upper(), true, true.upper()),
         {"a": [False, True, True]})
    rule(p["any_case"], "boolean in mixed case", "a %s %s" % (S, false[0] + false[1:].upper()), {"a": False})
    rule(p["trailing"], "trailing comma in a list", "a %s [1, 2,]" % S, {"a": [1, 2]})
    rule(p["trailing"], "trailing commas in nested lists, with spaces", q('a %s [[1,], ["x,y" , ] ,\t]' % S), {"a": [[1], ["x,y"]]})
    rule(p["trailing"], "trailing comma after an empty list", "a %s [0, [],]" % S, {"a": [0, []]})
    rule(created, "nested header whose parents have no header", "[a%sb%sc]\nk %s 1" % (D, D, S), {"a": {"b": {"c": {"k": 1}}}})
    rule(created, "nested header before the header of its parent", "[a%sb]\nx %s 1\n[a]\ny %s 2\n[a%sb]\nz %s 3" % (D, S, S, D, S),
         {"a": {"b": {"x": 1, "z": 3}, "y": 2}})
    rule(created, "nested header with one parent missing", "[a]\nx %s 1\n[a%sb%sc]" % (S, D, D), {"a": {"x": 1, "b": {"c": {}}}})
    again("key assigned twice", "a %s 1\na %s 2" % (S, S), last={"a": 2}, first={"a": 1})
    again("key assigned twice inside a section that is reopened", "[s]\na %s 1\n[t]\nb %s 1\n[s]\na %s 2" % (S, S, S),
          last={"s": {"a": 2}, "t": {"b": 1}}, first={"s": {"a": 1}, "t": {"b": 1}})
    again("key assigned three times, values of three types", q('k %s [1]\nj %s 0\nk %s "x"\nk %s %s' % (S, S, S, S, true)),
          last={"k": True, "j": 0}, first={"k": [1], "j": 0})
    # under every set of rules: a key never replaces a sub-table, and a line whose value does not count
    # must still be a valid line
    bad("key equals an existing section name", "[s]\n[s%st]\nx %s 1\n[s]\nt %s 2" % (D, S, S))
    bad("key assigned again in a line that is not valid", "a %s 1\na %s 1 2" % (S, S))
    bad("header through a scalar", "a %s 1\n[a%sb]\nc %s 2" % (S, D, S))
    bad("header naming a scalar", "a %s 1\n[a]" % S)
    bad("unterminated string", q('a %s "abc' % S))
    bad("unterminated string with a comment character", q('a %s "abc %s def' % (S, C)))
    bad("unknown escape", q('a %s "x\\qy"' % S))
    bad("the other quote character escaped is not an escape", q(r'''a %s "it\'s"''' % S))
    bad("upper-case N is not the newline escape", q(r'a %s "x\Ny"' % S))
    bad("backslash before a space", q(r'a %s "x\ y"' % S))
    bad("string in the other quote characters", q("a %s 'x'" % S))
    bad("string in the other quote characters inside a list", q("a %s [1, 'x y', 2]" % S))
    bad("comma with no item in a list", "a %s [,]" % S)
    bad("two trailing commas", "a %s [1, 2,,]" % S)
    bad("missing comma in a list", "a %s [1 2]" % S)
    bad("unclosed list", "a %s [1, 2" % S)
    bad("unclosed list after a comma", "a %s [1, 2," % S)
    bad("double comma", "a %s [1,,2]" % S)
    bad("text after the value", "a %s 1 2" % S)
    bad("text after a string", q('a %s "x" y' % S))
    bad("bare word", "a %s maybe" % S)
    bad("boolean word with a letter too many", "a %s %ss" % (S, true))
    bad("decimal number", "a %s 1.5" % S)
    bad("two signs", "a %s -+5" % S)
    bad("sign without digits", "a %s -" % S)
    bad("missing value", "a %s" % S)
    bad("missing separator", "a 5")
    bad("key starting with a digit", "1a %s 2" % S)
    bad("key with a dash", "a-b %s 1" % S)
    # (the nested headers below come after a header of their parent `a`: the error is the one the label
    # names under both rules about parent tables)
    bad("empty header", "[]")
    bad("header with an empty part", "[a]\n[a%s%sb]" % (D, D))
    bad("header with trailing text", "[a] b")
    bad("header with spaces inside the brackets", "[ a ]")
    bad("header with a space after the separator", "[a]\n[a%s b]\nk %s 1" % (D, S))
    bad("header with a space before the separator", "[a]\n[a %sb]" % D)
    bad("header whose names are joined by another character", "[a]\n[a%sb]\nk %s 1" % (other_path, S))
    bad("unclosed header", "[a")
    bad("braces are not a value", "a %s {}" % S)
    bad("error after valid lines", "a %s 1\n[s]\nb %s 2\nc %s" % (S, S, S))

    # the example: every name and number in it is seeded
    e_title = rng.choice(["deployment", "staging", "build settings", "nightly job", "node setup", "test bench"])
    e_name, e_word = rng.choice(["name", "label", "host", "owner"]), rng.choice(["edge", "core", "mesa", "north", "relay"])
    e_list = rng.choice(["ports", "sizes", "steps", "levels"])
    n1, n2, n3, n4 = rng.sample([80, 443, 8080, 8081, 25, 110, 9000, 5432, 22, 3000], 4)
    e_sec, e_sub = rng.choice([("limits", "daily"), ("cache", "disk"), ("queue", "slow"), ("retry", "final"), ("audit", "local")])
    e_key, e_flag = rng.choice(["burst", "size", "depth", "spare"]), rng.choice(["strict", "sealed", "pinned", "quiet"])
    ex_text = ('%s %s\n%s %s %s%s%s%d%s   %s the %s inside the string is data\n%s %s [%d, %d, [%d, %d]]\n'
               '[%s]\n%s %s -%d\n[%s%s%s]\n%s %s %s\n'
               % (C, e_title, e_name, S, Q, e_word, C, rng.randint(1, 9), Q, C, C, e_list, S, n1, n2, n3, n4,
                  e_sec, e_key, S, rng.randint(1, 9), e_sec, D, e_sub, e_flag, S, true))
    q_name, o_name = ("double", "single") if Q == '"' else ("single", "double")
    if p["plus"]:
        int_rule = "an optional sign (`-` or `+`) followed by decimal digits -> Python `int` (`+7` is 7)"
    else:
        int_rule = "an optional `-` followed by decimal digits -> Python `int`; a `+` sign is an error"
    if p["any_case"]:
        bool_rule = ("both words are recognised in any mix of upper and lower case: `%s` and `%s` mean the same as `%s`"
                     % (true.capitalize(), true.upper(), true))
    else:
        bool_rule = "lowercase only: `%s` is an error" % true.capitalize()
    if p["trailing"]:
        comma_rule = ("One trailing comma after the last item is allowed and ignored (`[1, 2,]` is `[1, 2]`); a comma "
                      "that follows no item is an error (`[,]`, `[1,,]`).")
    else:
        comma_rule = "A trailing comma is an error (`[1, 2,]`)."
    if created:
        parent_rule = ("The header selects the nested table `root[name][name]...` as the current table, creating "
                       "any missing tables on the way (`[a%sb]` also creates `a` when no earlier header did)." % D)
    else:
        parent_rule = ("The header selects the nested table `root[name][name]...` as the current table. Only the "
                       "table of the last name is created when it is missing: every name before it must already "
                       "be a table, or it is an error (`[a%sb]` needs an earlier `[a]`)." % D)
    key_rule = {
        "error": "It is an error if `key` already exists in that table, whether as a value or as a sub-table.",
        "last": ("If `key` already holds a value in that table, the new value replaces it: the last assignment "
                 "counts. It is an error if `key` names a sub-table of that table."),
        "first": ("If `key` already holds a value in that table, that value stays and the new one is dropped: the "
                  "first assignment counts (the line must still be a valid assignment). It is an error if `key` "
                  "names a sub-table of that table."),
    }[repeat]
    prompt = (
        "Write a Python function `parse_config(text: str) -> dict` that parses the configuration format "
        "described below into nested dicts. The format resembles INI/TOML but is its own format: follow "
        "these rules exactly.\n\n"
        "LINES. `text` is split into lines at `\\n`. On each line a comment starts at a `%s` that is not "
        "inside a string and runs to the end of the line; it is removed. Leading and trailing spaces and "
        "tabs are ignored. Lines that are then empty are skipped. Every other line is a section header "
        "or an assignment.\n\n"
        "SECTION HEADER. `[name]` or `[name%sname%sname]`: one or more identifiers separated by `%s`, "
        "nothing else between the brackets. An identifier is a letter or `_` followed by letters, digits "
        "or `_`. %s A header may name a table that already exists (later assignments "
        "are added to it). It is an error if a name on the path already holds a non-table value.\n\n"
        "ASSIGNMENT. `key %s value`: `key` is an identifier; spaces or tabs around `%s` are optional. The "
        "value is stored under `key` in the current table (the root table before the first header). %s "
        "Nothing but whitespace (or a comment) may follow the value.\n\n"
        "VALUES.\n"
        "- integer: %s.\n"
        "- boolean: `%s` -> `True`, `%s` -> `False` (%s).\n"
        "- string: text between %s quotes (`%s`) on one line -> Python `str`. Inside a string, `\\%s` is a "
        "%s quote, `\\\\` a backslash, `\\n` a newline and `\\t` a tab; a backslash followed by anything "
        "else is an error. All other characters, including `%s`, `[`, `]`, `,`, `%s` and the %s quote, stand "
        "for themselves. Text between %s quotes is not a string.\n"
        "- list: `[` values separated by commas `]` -> Python `list`. Lists nest, may be empty (`[]`), and "
        "may have spaces or tabs around items and commas. %s A list is "
        "written on one line.\n\n"
        "ERRORS. Any line that does not fit these rules makes the whole call raise `ValueError`.\n\n"
        "Example input:\n```\n%s```\nResult: `%r`\n\n"
        % (C, D, D, D, parent_rule, S, S, key_rule, int_rule, true, false, bool_rule, q_name, Q, Q, q_name, C, S, o_name, o_name,
           comma_rule, ex_text, fn(ex_text))
    ) + H.footer_python("`parse_config`")

    # typed=True: the prompt promises `int`, `True` / `False`, `str` and `list`. A parser whose result
    # cannot tell the boolean from the integer 1 has lost information, and == alone accepts it.
    asserts = H.py_prelude() + H.cases_block("parse_config", cases, typed=True)

    def variant(old, new):
        return H.swap(ref, old, new)

    def chained(helper):
        """The reference with its one-pass string decoder taken out: escapes are still validated from
        left to right, then the text between the quotes is handed to `helper` (chained replaces)."""
        out = variant("                out.append(_ESCAPES[s[i + 1]])\n", "                out.append(s[i:i + 2])\n")
        done = '                return "".join(out), i + 1\n'
        head = "\n\ndef _value(s, i):\n"
        assert out.count(done) == 1 and out.count(head) == 1
        return (out.replace(done, '                return _unescape("".join(out)), i + 1\n')
                .replace(head, "\n\n" + helper.strip("\n") + "\n\n" + head))
    # The reference answer with ONE of the five seeded rules taken from another set of rules: the
    # answer of a solver who has the task right and one rule of another instance. A rule with two
    # values has one such answer, the rule about a repeated key has two (its other two values, in
    # the order of REPEATS after the value of this instance). The labels are the same in every
    # instance; what the answer does, and what the format asks for, is in `why`.
    does = {"error": "a key that is assigned again raises ValueError", "last": "a key that is assigned again takes the new value",
            "first": "a key that is assigned again keeps its first value"}
    asks = {"error": "this format makes it an error", "last": "in this format the last assignment counts",
            "first": "in this format the first assignment counts"}
    others = [REPEATS[(REPEATS.index(repeat) + k) % 3] for k in (1, 2)]
    wrong = [
        {"label": "split_comment", "why": "comment removed with split(): breaks strings containing the comment character",
         "text": variant("        line = _strip_comment(raw).strip()", "        line = raw.split(COMMENT)[0].strip()")},
        {"label": "repeated_key_other_rule_1", "why": "%s although %s" % (does[others[0]], asks[repeat]),
         "text": answer(REF, p, repeat=others[0])},
        {"label": "repeated_key_other_rule_2", "why": "%s although %s" % (does[others[1]], asks[repeat]),
         "text": answer(REF, p, repeat=others[1])},
        {"label": "literal_eval_values",
         "why": "values handed to ast.literal_eval: accepts floats, both kinds of quotes, %sother escapes"
                % ("" if p["trailing"] else "trailing commas, "),
         "text": answer(W_LITERAL, p)},
        {"label": "flat_sections", "why": "a header of several names stored as one flat key instead of nested tables",
         "text": answer(REF, p, header=FLAT_HEADER)},
        {"label": "ignores_trailing_text", "why": "text after a complete value is ignored instead of rejected",
         "text": variant('''        if rest[end:].strip():
            raise ValueError("unexpected text after the value")
''', "")},
        {"label": "lenient_escapes", "why": "unknown backslash escapes are kept instead of rejected",
         "text": variant('''                if i + 1 >= len(s) or s[i + 1] not in _ESCAPES:
                    raise ValueError("bad escape")
                out.append(_ESCAPES[s[i + 1]])''', '''                if i + 1 >= len(s):
                    raise ValueError("bad escape")
                out.append(_ESCAPES.get(s[i + 1], s[i + 1]))''')},
        {"label": "sequential_replace_unescape",
         "why": "escapes validated, then decoded by chained str.replace calls: an escaped backslash followed by n becomes a newline",
         "text": chained(SEQ_UNESCAPE)},
        {"label": "unescape_backslash_first",
         "why": "chained str.replace with the backslash pair first: the backslash it leaves joins the next letter into a new escape",
         "text": chained(SEQ_UNESCAPE_BACKSLASH_FIRST)},
        {"label": "header_inner_spaces", "why": "spaces inside the brackets of a section header are accepted: [ a %s b ]" % D,
         "text": variant('''                if not _IDENT.fullmatch(name):
''', '''                name = name.strip()
                if not _IDENT.fullmatch(name):
''')},
        {"label": "bool_as_int", "why": "the boolean words become the integers 1 and 0 instead of True and False",
         "text": variant("        return True, m.end()\n", "        return 1, m.end()\n")
                 .replace("        return False, m.end()\n", "        return 0, m.end()\n")},
        {"label": "plus_sign_other_rule",
         "why": ("a + sign in front of an integer is rejected although this format allows it" if p["plus"] else
                 "a + sign in front of an integer is accepted although this format forbids it"),
         "text": answer(REF, p, plus=not p["plus"])},
        {"label": "boolean_case_other_rule",
         "why": ("the boolean words are recognised in lower case only although this format takes any letter case"
                 if p["any_case"] else "the boolean words are recognised in any letter case although this format wants lower case"),
         "text": answer(REF, p, any_case=not p["any_case"])},
        {"label": "both_quotes_delimit_strings", "why": "text between the other kind of quotes is taken as a string too",
         "text": variant('''    if s[i] == QUOTE:
        out, i = [], i + 1
        while True:
            if i >= len(s):
                raise ValueError("unterminated string")
            c = s[i]
            if c == QUOTE:
                return "".join(out), i + 1
''', '''    if s[i] in "\\"'":
        close = s[i]
        out, i = [], i + 1
        while True:
            if i >= len(s):
                raise ValueError("unterminated string")
            c = s[i]
            if c == close:
                return "".join(out), i + 1
''')},
        {"label": "trailing_comma_other_rule",
         "why": ("a trailing comma in a list is rejected although this format allows one" if p["trailing"] else
                 "one trailing comma in a list is accepted although this format makes it an error"),
         "text": answer(REF, p, trailing=not p["trailing"])},
        {"label": "parent_tables_other_rule",
         "why": ("a header whose parent tables are missing is rejected although this format creates them on the way"
                 if created else
                 "a header creates the parent tables that are missing although this format wants each of them to exist"),
         "text": answer(REF, p, parents="declared" if created else "created")},
    ]
    by_label = {w["label"]: w["text"] for w in wrong}
    assert len(by_label) == len(wrong)
    assert "return 0, m.end()" in by_label["bool_as_int"] and "return False, m.end()" not in by_label["bool_as_int"]
    assert len(set(w["text"] for w in wrong + [{"text": ref}])) == len(wrong) + 1
    hand = [c for c in cases if c not in random_cases]
    assert not H.failed_cases(ref, "parse_config", cases, typed=True)
    for w in wrong:       # for every format: at least two HAND-WRITTEN cases catch each of them (no luck involved)
        assert len(H.failed_cases(w["text"], "parse_config", hand, typed=True)) >= 2, w["label"]
    return {"title": "Sectioned configuration parser with strict errors", "group": "algorithmic",
            "category": "parsing", "difficulty": 4,
            "measures": "hand-written tokenising (strings with escapes, nested lists), comment handling inside strings, nested tables, a dozen distinct error rules",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_spec": dict(p), "_rules": {k: p[k] for k in RULE_KEYS}}
