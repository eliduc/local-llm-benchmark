"""c25 - bug-fix project: a small template engine; two defects in two files, both needed for the
one failing test (missing names resolve to "" instead of None; the filter chain runs in the wrong
direction).

What the seed changes in the RULES of the package (returned as `_rules`), all of them in the two
files that carry the defects and that a repair has to return (context.py, filters.py):
  filters          a filter chain is applied left to right, or right to left (the filter written
                   last runs first); the defect is a chain that runs the other way
  first_position   positions in a path count from 0 (rows.0 is the first item) or from 1
                   (rows.1 is the first item, there is no position 0)
  text_positions   a string has no positions (name.0 is MISSING), or a position selects a
                   character of a string as it selects an item of a list
  missing_length   the `length` of a MISSING value is MISSING, as with every other filter, or 0
  join_none        an item of a joined list that is None counts as the text "None", counts as the
                   empty string, or is left out
2 x 2 x 2 x 2 x 3 = 48 sets of rules (all_rules); the package docstring states each of the five. A
repair written for one set of rules fails the hidden test of every other set. The seed also draws
the words of the shown test and of the hidden cases. (Until 2026-12-09 the family had the first
two choices only: 4 sets of rules.)

The public instance keeps the rules it was published with before the family was widened
(PUBLISHED_RULES): then every package had no positions in a string, a missing `length` of a
missing value, and the text "None" for a None item. The reference answer published then passes
the instances of that one set and of no other set (measured once through the grader, on
2026-12-09). The public seed must go on drawing that set, because the generator never gives a
live instance the rules of the public instance; for this, "text" is the THIRD value of
JOIN_NONE. selftest.py (check_c25_rule_sets) holds the public instance against PUBLISHED_RULES.

The hidden test holds two tables. RULE_CASES is the FIXED group (rule_cases): it depends on the
set of rules and on nothing else the seed draws, so every instance of a set holds the same ones.
Each of its cases belongs to one rule, and its expected text is different for every value of that
rule; two sets differ in at least one rule, so the reference answer of one set fails a fixed case
of every other set, whatever words the seed drew. CASES is the table with the seeded words.

What build() checks before it returns, for every instance, inside the generator process
(load_render runs the package files without writing them; H.project_task runs the shown test
and the hidden test in processes of their own as before):
  - the repaired package passes every hidden case and the defective one does not, judged here as
    the hidden test judges them;
  - every stored wrong repair fails a hidden case;
  - the reference answer of EACH of the 47 other sets of rules, put over the files of this
    instance as the grader puts an answer over them, fails a case of RULE_CASES.
selftest.py repeats the last one for all 48 x 47 ordered pairs of sets (check_c25_rule_sets).
"""
import importlib.machinery
import importlib.util
import itertools
import sys
import textwrap

from lib import harness as H

DIRECTIONS = ("left_to_right", "right_to_left")
FIRST_POSITIONS = (0, 1)
TEXT_POSITIONS = (False, True)
MISSING_LENGTHS = ("missing", "zero")
JOIN_NONE = ("empty", "skipped", "text")       # this order is held by PUBLISHED_RULES below: do not change it
# the five choices, in the order the rules are named and drawn; their product is the family
RULES = (("filters", DIRECTIONS), ("first_position", FIRST_POSITIONS), ("text_positions", TEXT_POSITIONS),
         ("missing_length", MISSING_LENGTHS), ("join_none", JOIN_NONE))
# The rules of the public instance as it was published before 2026-12-09, when the family had the first two
# rules only. The public seed must still draw exactly this set (the order of the values above decides that),
# so that no live instance has it: the answer published then passes this set and no other.
PUBLISHED_RULES = {"filters": "right_to_left", "first_position": 0, "text_positions": False,
                   "missing_length": "missing", "join_none": "text"}
ANSWER_FILES = ("minitpl/context.py", "minitpl/filters.py")       # the files a repair returns
MAX_PROMPT_CHARS = 12600       # see build(): this is the longest prompt of the suite


def all_rules():
    """Every set of rules build() can draw: 2 x 2 x 2 x 2 x 3 = 48."""
    names = [name for name, _ in RULES]
    return [dict(zip(names, values)) for values in itertools.product(*[values for _, values in RULES])]


def neighbour(rules, name):
    """The set of rules that differs from `rules` in the rule `name` alone: its next value."""
    values = dict(RULES)[name]
    return dict(rules, **{name: values[(values.index(rules[name]) + 1) % len(values)]})


DIR_DOC = {"left_to_right": "a filter chain, applied LEFT TO RIGHT",
           "right_to_left": "a filter chain, applied RIGHT TO LEFT: the filter\n"
                            "                                       written last is applied first"}
MISSING_DOC = {
    "missing": "A missing value (None) passes through every filter except `default` unchanged: its `length`\n"
               "  is missing as well, not 0.",
    "zero": "A missing value (None) passes through every filter except `default` and `length` unchanged:\n"
            "  the `length` of a missing value is 0.",
}
JOIN_NONE_DOC = {"text": 'counts as the text "None"', "empty": "counts as the empty string", "skipped": "is left out"}
JOINED_NONE = {"text": ["None"], "empty": [""], "skipped": []}     # what a None item adds to the joined items


def lookup_doc(base, text):
    """The LOOKUP paragraph of the package docstring for a first position and a rule on strings."""
    said = ("The first part of a path is looked up in the innermost enclosing loop scope first, then in the outer "
            "ones, finally in `data`. Each further part selects a dict key or (for %s) an integer position counted "
            "from %d: " % ("lists and strings" if text else "lists", base))
    if text:
        said += "rows.%d is the first item of a list, name.%d the first character of a string" % (base, base)
    else:
        said += "rows.%d is the first item" % base
    said += ", and there is no position 0. " if base == 1 else ". "
    if not text:
        said += "A string has no positions: name.%d is MISSING. " % base
    said += "A path that cannot be resolved is MISSING: its value is None. Lookup never raises."
    return textwrap.fill(said, 98, initial_indent="  ", subsequent_indent="  ", break_long_words=False,
                         break_on_hyphens=False)


INIT = '''\
"""minitpl - a very small template language.

    render(template, data) -> str          `data` is a dict

SYNTAX
    {{ path }}                         the value of a dotted path, e.g. user.name or rows.<<FIRST>>.price
    {{ path|filter|filter:"arg" }}     <<DIR_DOC>>
    {% for x in path %} ... {% endfor %}
    {% if path %} ... {% else %} ... {% endif %}        (the else part is optional)
  A filter chain may follow the path in `for` and `if` as well.

LOOKUP
<<LOOKUP_DOC>>

OUTPUT
  None renders as the empty string, everything else as str(value).

FILTERS
    upper, lower, title     str(value) converted
    length                  len(value)
    join:"sep"              the items of value joined by sep, each as str(item); an item that is
                            None <<JOIN_NONE_DOC>>
    default:"text"          replaces a MISSING value (None) by `text`; every other value is kept,
                            including "" and 0
  <<MISSING_DOC>>
  An unknown filter raises TemplateError.

LOOPS
  Inside {% for x in path %} the name x is the current item, and loop.index (1-based),
  loop.first and loop.last are available. A missing or empty sequence renders nothing. After
  {% endfor %} the names x and loop are gone again: an outer x or loop is visible as before.

CONDITIONS
  {% if path %} renders its first part when the value is truthy in Python's sense, otherwise the
  else part (if any).

A malformed template raises TemplateError, a subclass of ValueError.
"""
from .lexer import TemplateError
from .render import render

__all__ = ["render", "TemplateError"]
'''

LEXER = '''\
"""Splitting a template into text, {{ variable }} and {% tag %} tokens."""
import re


class TemplateError(ValueError):
    """A malformed template or an unknown filter."""


_TOKEN = re.compile(r"(\\{\\{.*?\\}\\}|\\{%.*?%\\})", re.S)


def tokenize(source):
    """[(kind, text), ...] with kind "text", "var" or "tag"; var and tag text is stripped."""
    tokens = []
    for piece in _TOKEN.split(source):
        if not piece:
            continue
        if piece.startswith("{{"):
            tokens.append(("var", piece[2:-2].strip()))
        elif piece.startswith("{%"):
            tokens.append(("tag", piece[2:-2].strip()))
        else:
            tokens.append(("text", piece))
    return tokens
'''

PARSER = '''\
"""Tokens -> a tree of nodes.

Nodes: ("text", str), ("var", expr), ("for", name, expr, body), ("if", expr, yes, no)
where expr is (path, [(filter name, argument or None), ...]) and body/yes/no are node lists.
"""
import re

from .lexer import TemplateError, tokenize

_PATH = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\\.[A-Za-z0-9_]+)*")
_FILTER = re.compile(r'([a-z]+)\\s*(?::\\s*"([^"]*)")?')
_FOR = re.compile(r"for\\s+([A-Za-z_][A-Za-z0-9_]*)\\s+in\\s+(.+)", re.S)


def _split_pipes(text):
    """Split at | characters that are not inside double quotes."""
    parts, current, quoted = [], [], False
    for ch in text:
        if ch == '"':
            quoted = not quoted
        if ch == "|" and not quoted:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    parts.append("".join(current))
    return parts


def parse_expr(text):
    """'user.name|default:"x"|upper' -> ("user.name", [("default", "x"), ("upper", None)])"""
    parts = _split_pipes(text)
    path = parts[0].strip()
    if not _PATH.fullmatch(path):
        raise TemplateError("bad path %r" % path)
    filters = []
    for part in parts[1:]:
        m = _FILTER.fullmatch(part.strip())
        if not m:
            raise TemplateError("bad filter %r" % part)
        filters.append((m.group(1), m.group(2)))
    return path, filters


def parse(source):
    tokens = tokenize(source)
    pos = 0

    def block(stop):
        """Parse nodes until a tag whose first word is in `stop` (not consumed) or the end."""
        nonlocal pos
        nodes = []
        while pos < len(tokens):
            kind, text = tokens[pos]
            if kind == "text":
                nodes.append(("text", text))
                pos += 1
                continue
            if kind == "var":
                nodes.append(("var", parse_expr(text)))
                pos += 1
                continue
            word = text.split()[0] if text.split() else ""
            if word in stop:
                return nodes, word
            pos += 1
            if word == "for":
                m = _FOR.fullmatch(text)
                if not m:
                    raise TemplateError("bad for tag %r" % text)
                body, end = block(("endfor",))
                if end != "endfor":
                    raise TemplateError("for without endfor")
                pos += 1
                nodes.append(("for", m.group(1), parse_expr(m.group(2)), body))
            elif word == "if":
                cond = parse_expr(text[2:])
                yes, end = block(("else", "endif"))
                no = []
                if end == "else":
                    pos += 1
                    no, end = block(("endif",))
                if end != "endif":
                    raise TemplateError("if without endif")
                pos += 1
                nodes.append(("if", cond, yes, no))
            else:
                raise TemplateError("unexpected tag %r" % text)
        return nodes, None

    nodes, _ = block(())
    return nodes
'''

CONTEXT_T = '''\
"""Name lookup through nested scopes."""

_NOTHING = object()


def _step(value, part):
    """Select `part` inside `value`, or _NOTHING. <<STEP_DOC>>"""
    if isinstance(value, dict) and part in value:
        return value[part]
<<STEP_LIST>>    return _NOTHING


class Context:
    """A stack of scopes: `data` at the bottom, one scope per active loop above it."""

    def __init__(self, data):
        self._scopes = [data]

    def push(self, scope):
        self._scopes.append(scope)

    def pop(self):
        self._scopes.pop()

    def lookup(self, path):
        """The value of a dotted path; None if it cannot be resolved (a MISSING value)."""
        first, *rest = path.split(".")
        value = _NOTHING
        for scope in reversed(self._scopes):
            if first in scope:
                value = scope[first]
                break
        for part in rest:
            if value is _NOTHING:
                break
            value = _step(value, part)
        return None if value is _NOTHING else value
'''

STEP_DOC = {False: "List positions count from <<FIRST>>; a string has none.",
            True: "Positions in a list or a string count from <<FIRST>>."}
SEQUENCES = {False: "(list, tuple)", True: "(list, tuple, str)"}
STEP_LIST = {
    0: '''    if isinstance(value, <<SEQUENCES>>) and part.isdigit() and int(part) < len(value):
        return value[int(part)]
''',
    1: '''    if isinstance(value, <<SEQUENCES>>) and part.isdigit() and 1 <= int(part) <= len(value):
        return value[int(part) - 1]
''',
}

LOOKUP_GOOD = '''        return None if value is _NOTHING else value
'''
LOOKUP_BAD = '''        return "" if value is _NOTHING else value
'''

FILTERS_T = '''\
"""Filters and filter chains."""
from .lexer import TemplateError

FILTERS = {
    "upper": lambda value, arg: str(value).upper(),
    "lower": lambda value, arg: str(value).lower(),
    "title": lambda value, arg: str(value).title(),
    "length": lambda value, arg: len(value),
    # an item that is None <<JOIN_NONE_DOC>>
    "join": lambda value, arg: (arg or "").join(<<JOIN_ITEMS>>),
}


def apply_filters(value, filters):
    """<<CHAIN_DOC>>

    <<APPLY_DOC>>
    """
<<CHAIN_LOOP>>        if name == "default":
            if value is None:
                value = arg if arg is not None else ""
        elif name not in FILTERS:
            raise TemplateError("unknown filter %r" % name)
<<ON_VALUE>>    return value
'''

CHAIN_DOC = {
    "left_to_right": "Run `value` through the chain [(name, argument), ...] in the order written.",
    "right_to_left": "Run `value` through the chain [(name, argument), ...], which is in the order written:\n"
                     "    the LAST filter of the chain is applied first, the first one last.",
}
FORWARD = '''    for name, arg in filters:
'''
BACKWARD = '''    for name, arg in reversed(filters):
'''
JOIN_ITEMS = {"text": "str(item) for item in value",
              "empty": '"" if item is None else str(item) for item in value',
              "skipped": "str(item) for item in value if item is not None"}
APPLY_DOC = {
    "missing": "`default` replaces a missing value (None) by its argument. Every other filter leaves a\n"
               "    missing value as it is.",
    "zero": "`default` replaces a missing value (None) by its argument, and `length` turns it into 0.\n"
            "    Every other filter leaves a missing value as it is.",
}
ON_VALUE = {
    "missing": '''        elif value is not None:
            value = FILTERS[name](value, arg)
''',
    "zero": '''        elif value is not None:
            value = FILTERS[name](value, arg)
        elif name == "length":
            value = 0
''',
}
ON_NONE_TOO = '''        else:
            value = FILTERS[name](value, arg)
'''

RENDER = '''\
"""Rendering a node tree."""
from .context import Context
from .filters import apply_filters
from .parser import parse


def _value(ctx, expr):
    path, filters = expr
    return apply_filters(ctx.lookup(path), filters)


def _render(nodes, ctx, out):
    for node in nodes:
        kind = node[0]
        if kind == "text":
            out.append(node[1])
        elif kind == "var":
            value = _value(ctx, node[1])
            out.append("" if value is None else str(value))
        elif kind == "for":
            _, name, expr, body = node
            items = _value(ctx, expr)
            items = list(items) if items else []
            for i, item in enumerate(items):
                ctx.push({name: item, "loop": {"index": i + 1, "first": i == 0, "last": i == len(items) - 1}})
                _render(body, ctx, out)
                ctx.pop()
        else:
            _, expr, yes, no = node
            _render(yes if _value(ctx, expr) else no, ctx, out)


def render(template, data):
    out = []
    _render(parse(template), Context(data), out)
    return "".join(out)
'''

VISIBLE = '''\
"""Run with: python test_minitpl.py"""
from minitpl import render


def test_default_then_upper():
    got = render('Hello {{ <<CHAIN>> }}!', {"user": {"name": "<<NAME>>"}})
    assert got == "Hello <<GUEST_UP>>!", "got %r" % got


def test_loop_with_separator():
    template = "{% for p in people %}{{ loop.index }}.{{ p.name|upper }}{% if loop.last %}.{% else %}, {% endif %}{% endfor %}"
    got = render(template, {"people": [{"name": "<<W1>>"}, {"name": "<<W2>>"}]})
    assert got == "1.<<W1_UP>>, 2.<<W2_UP>>.", "got %r" % got


def test_missing_renders_empty():
    got = render("[{{ nothing }}][{{ user.age }}]", {"user": {"name": "<<NAME>>"}})
    assert got == "[][]", "got %r" % got


def test_join():
    got = render('{{ tags|join:", " }}', {"tags": ["<<W1>>", None, "<<W2>>", "<<W3>>"]})
    assert got == "<<JOINED>>", "got %r" % got
''' + H.VISIBLE_RUNNER

HIDDEN = '''\
from minitpl import render

RULE_CASES = <<RULE_CASES>>
CASES = <<CASES>>
for rule, template, data, want in RULE_CASES:
    check_eq(render(template, data), want, "rule %s: render(%r, %r)" % (rule, template, data))
for template, data, want in CASES:
    check_eq(render(template, data), want, "render(%r, %r)" % (template, data))
for template in <<ERRORS>>:
    check_raises(ValueError, lambda: render(template, {"a": 1, "xs": [1]}), "malformed template %r" % template)
'''

ERRORS = ['{% for x in xs %}never closed', '{% endif %}', '{{ a|nosuchfilter }}', '{% frobnicate %}',
          '{% if a %}x{% else %}y', '{{ a b }}']
ERROR_DATA = {"a": 1, "xs": [1]}

WORDS = ["amber", "basil", "cedar", "delta", "ember", "fable", "gamma", "hazel", "indigo", "jasper", "kappa", "lotus"]
NAMES = ["Ada", "Borg", "Cleo", "Dara", "Elmo", "Faye"]
GUESTS = ["guest", "nobody", "anon", "visitor"]


def package(rules):
    """{path: text} of the six files of the REPAIRED package for a set of rules. Nothing but the
    rules goes into them: every instance of a set of rules has this package, and its reference
    answer is the two files named in ANSWER_FILES."""
    direction, base, text = rules["filters"], rules["first_position"], rules["text_positions"]
    context = H.fill(CONTEXT_T, STEP_DOC=STEP_DOC[text], STEP_LIST=STEP_LIST[base], SEQUENCES=SEQUENCES[text], FIRST=base)
    filters = H.fill(FILTERS_T, CHAIN_DOC=CHAIN_DOC[direction], APPLY_DOC=APPLY_DOC[rules["missing_length"]],
                     CHAIN_LOOP=FORWARD if direction == "left_to_right" else BACKWARD,
                     ON_VALUE=ON_VALUE[rules["missing_length"]], JOIN_NONE_DOC=JOIN_NONE_DOC[rules["join_none"]],
                     JOIN_ITEMS=JOIN_ITEMS[rules["join_none"]])
    init = H.fill(INIT, FIRST=base, DIR_DOC=DIR_DOC[direction], LOOKUP_DOC=lookup_doc(base, text),
                  JOIN_NONE_DOC=JOIN_NONE_DOC[rules["join_none"]], MISSING_DOC=MISSING_DOC[rules["missing_length"]])
    return {"minitpl/__init__.py": init, "minitpl/lexer.py": LEXER, "minitpl/parser.py": PARSER,
            "minitpl/context.py": context, "minitpl/filters.py": filters, "minitpl/render.py": RENDER}


def answer_files(rules):
    """The reference answer of a set of rules as files: the two files a repair returns."""
    files = package(rules)
    return {path: files[path] for path in ANSWER_FILES}


def rule_cases(rules):
    """The FIXED hidden cases of a set of rules: [(rule, template, data, expected text), ...].

    They hold no seeded word, so every instance of the set has exactly these. `rule` names the one
    rule a case belongs to: its template and data are the same in every set, and its expected text
    follows from the value of that rule and from no other rule - a different text for every value.
    (The two cases of text_positions read the first three or four positions of a string, so that
    they give one text under both first positions; that a string counts from the first position
    of the instance is a case with seeded words, in build.) Expectations are written by hand from
    the package docstring, not computed by the package."""
    ltr = rules["filters"] == "left_to_right"
    base, text = rules["first_position"], rules["text_positions"]
    zero = rules["missing_length"] == "zero"
    none = JOINED_NONE[rules["join_none"]]
    return [
        # the same chain text in every instance: the direction decides what it gives
        ("filters", '{{ nope|default:"x"|upper }}', {}, "X" if ltr else "x"),
        ("filters", '{{ nope|upper|default:"x" }}', {}, "x" if ltr else "X"),
        ("filters", '{{ name|default:"x"|lower|title }}', {"name": "aB cD"}, "Ab Cd" if ltr else "ab cd"),
        ("first_position", '{{ xs.0 }}|{{ xs.1 }}|{{ xs.2 }}|{{ xs.3 }}', {"xs": ["a", "b", "c"]},
         "a|b|c|" if base == 0 else "|a|b|c"),
        ("first_position", '{{ rows.1.0 }}{{ rows.1.1 }}{{ rows.2.1 }}', {"rows": [["p", "q"], ["r", "s"]]},
         "rs" if base == 0 else "pr"),
        ("text_positions", '[{{ word.0 }}{{ word.1 }}{{ word.2 }}]', {"word": "ab"}, "[ab]" if text else "[]"),
        ("text_positions", '{% for w in ws %}{{ w.0 }}{{ w.1 }}{{ w.2 }}{{ w.3 }},{% endfor %}', {"ws": ["ab", "cde"]},
         "ab,cde," if text else ",,"),
        ("missing_length", '[{{ nope|length }}]', {}, "[0]" if zero else "[]"),
        ("missing_length", '{{ user.age|length }}|{{ xs|length }}', {"user": {}, "xs": []}, "0|0" if zero else "|0"),
        ("join_none", '{{ xs|join:"-" }}', {"xs": ["a", None, "b"]}, "-".join(["a"] + none + ["b"])),
        ("join_none", '[{{ xs|join:", " }}]', {"xs": [None, None, 7]}, "[%s]" % ", ".join(none + none + ["7"])),
    ]


_LOADED = itertools.count()
_RENDER = {}                   # the six texts of a package -> its render(): a package is loaded once per process
_CODE = {}                     # (file name, text) -> code object: a text is compiled once per process


def _code(name, text):
    if (name, text) not in _CODE:
        _CODE[(name, text)] = compile(text, "<%s>" % name, "exec")
    return _CODE[(name, text)]


def load_render(files, package_name="minitpl"):
    """render() of the package in `files` ({path: text}), loaded inside this process.

    The six modules are compiled from their texts and run under a name of their own; nothing is
    written, and nothing stays in sys.modules. Other entries of `files` (the test file) are not
    read. For texts this suite wrote itself - the package of a set of rules, a stored wrong repair
    - never for the answer of a model: those go to the grader."""
    order = ("lexer", "parser", "context", "filters", "render")          # each after the modules it imports
    paths = ["%s/%s.py" % (package_name, name) for name in order + ("__init__",)]
    texts = tuple(files[path] for path in paths)
    if texts in _RENDER:
        return _RENDER[texts]
    root = "_c25_%s_%d" % (package_name, next(_LOADED))
    made = []
    try:
        pkg = importlib.util.module_from_spec(importlib.machinery.ModuleSpec(root, None, is_package=True))
        sys.modules[root] = pkg
        made.append(root)
        for name, path, text in zip(order, paths, texts):
            full = "%s.%s" % (root, name)
            mod = importlib.util.module_from_spec(importlib.machinery.ModuleSpec(full, None))
            sys.modules[full] = mod
            made.append(full)
            exec(_code(path, text), mod.__dict__)
            setattr(pkg, name, mod)
        exec(_code(paths[-1], texts[-1]), pkg.__dict__)
        _RENDER[texts] = pkg.render
        return pkg.render
    finally:
        for full in made:
            sys.modules.pop(full, None)


def _wrong(render, template, data, want):
    try:
        return render(template, data) != want
    except Exception:                                   # noqa: BLE001 - a package that raises fails the case
        return True


def hidden_failures(render, fixed, cases):
    """The hidden cases `render` gets wrong, judged as the hidden test judges them: `fixed` is the
    table RULE_CASES, `cases` the table CASES, and the malformed templates of ERRORS come last."""
    out = ["rule %s: %s" % (rule, template) for rule, template, data, want in fixed if _wrong(render, template, data, want)]
    out += [template for template, data, want in cases if _wrong(render, template, data, want)]
    for template in ERRORS:
        try:
            render(template, dict(ERROR_DATA))
        except ValueError:
            continue
        except Exception:                               # noqa: BLE001 - another exception is not the one asked for
            pass
        out.append("no ValueError: %s" % template)
    return out


def build(rng, rules=None):
    """The task instance drawn from `rng`. With `rules` (one of all_rules()) the instance of that
    set of rules is built and `rng` draws the rest: selftest.py builds every set this way."""
    if rules is None:
        rules = {name: rng.choice(values) for name, values in RULES}
    assert rules in all_rules(), rules
    direction, base, text = rules["filters"], rules["first_position"], rules["text_positions"]
    ltr, zero = direction == "left_to_right", rules["missing_length"] == "zero"
    none = JOINED_NONE[rules["join_none"]]
    w1, w2, w3 = rng.sample(WORDS, 3)
    n1 = rng.choice(NAMES)
    g = rng.choice(GUESTS)
    k = rng.randrange(2, 9)
    U = str.upper

    def ch(path, *filters):
        """`path` with a chain that APPLIES `filters` in the order given, written this instance's way."""
        return "|".join([path] + list(filters if ltr else reversed(filters)))

    def D(text):
        return 'default:"%s"' % text

    def ix(n):
        """The path part that selects item number n (counted from 0) of a list."""
        return str(n + base)

    # (template, data, expected): expectations written by hand from the package docstring
    cases = [
        ('Hello {{ %s }}!' % ch("user.nick", D(g), "upper"), {"user": {"name": n1}}, "Hello %s!" % U(g)),
        ('{{ %s }}' % ch("user.name", D(g), "upper"), {"user": {"name": n1}}, U(n1)),
        ('{{ %s }}' % ch("user.name", "upper", D("x")), {"user": {"name": n1}}, U(n1)),
        ('{{ %s }}' % ch("nope", "upper", D("x")), {}, "x"),
        ('{{ %s }}' % ch("nope", D("x"), "upper"), {}, "X"),
        ('{{ %s }}' % ch("nope", D("%s %s" % (w1, w2)), "title"), {}, "%s %s" % (w1.title(), w2.title())),
        ('{{ %s }}' % ch("nope", D(w1), "upper", "lower", "title"), {}, w1.title()),
        ('{{ v|default:"x" }}', {"v": ""}, ""),
        ('{{ v|default:"x" }}', {"v": 0}, "0"),
        ('{{ v|default:"x" }}', {"v": None}, "x"),
        ('{{ nope|default:"" }}|', {}, "|"),
        ('{{ %s }}' % ch("words", 'join:"-"', "upper"), {"words": [w1, w2]}, U(w1 + "-" + w2)),
        ('{{ %s }}' % ch("words", "length", D("x")), {"words": [w1, w2]}, "2"),
        ('{{ words|join:" | " }}', {"words": [w1, w2, w3]}, " | ".join([w1, w2, w3])),
        ('{{ words|length }}', {"words": [w1, w2, w3]}, "3"),
        # the length of a missing value, by itself and in front of `default`
        ('{{ nope|length }}', {}, "0" if zero else ""),
        ('{{ %s }}' % ch("nope", "length", D("x")), {}, "0" if zero else "x"),
        ('{{ nope|upper }}', {}, ""),
        # items that are None in a joined list
        ('{{ row|join:"/" }}', {"row": [None, w1, None, w2]}, "/".join(none + [w1] + none + [w2])),
        ('{{ %s }}' % ch("row", 'join:", "', "upper"), {"row": [w1, None]}, U(", ".join([w1] + none))),
        ('{{ %s }}' % ch("name", "lower", "title"), {"name": U(w1) + " " + U(w2)}, w1.title() + " " + w2.title()),
        ('{{ %s }}' % ch("name", "title", "lower"), {"name": U(w1)}, w1),
        ('{{ a.b.c }}|{{ a.x.c }}|{{ a.b.c.d }}|{{ z.b }}', {"a": {"b": {"c": k}}}, "%d|||" % k),
        ('{{ rows.%s.%s }}{{ rows.%s }}{{ rows.%s.%s }}' % (ix(1), ix(0), ix(5), ix(0), ix(1)), {"rows": [[1, 2], [3, 4]]}, "32"),
        # both ends of a list, written out for this instance's way of counting positions
        ('{{ xs.0 }}|{{ xs.1 }}|{{ xs.2 }}|{{ xs.3 }}', {"xs": [w1, w2, w3]},
         "%s|%s|%s|" % (w1, w2, w3) if base == 0 else "|%s|%s|%s" % (w1, w2, w3)),
        ('{{ people.%s.name }}{{ people.%s.name }}' % (ix(1), ix(2)), {"people": [{"name": w1}, {"name": w2}]}, w2),
        # positions in a string: both ends and one past the end; a number has no positions under any rule
        ('{{ user.name.%s }}{{ user.name.%s }}|{{ user.name.%s }}' % (ix(0), ix(len(n1) - 1), ix(len(n1))),
         {"user": {"name": n1}}, (n1[0] + n1[-1] if text else "") + "|"),
        ('{{ n.%s }}|{{ xs.%s.%s }}' % (ix(0), ix(1), ix(0)), {"n": 10 * k, "xs": [w1, w2]}, "|" + (w2[0] if text else "")),
        ('{% for p in people %}{{ loop.index }}:{{ p.name }}{% if loop.last %}.{% else %}, {% endif %}{% endfor %}',
         {"people": [{"name": w1}, {"name": w2}, {"name": w3}]}, "1:%s, 2:%s, 3:%s." % (w1, w2, w3)),
        ('{% for x in xs %}{% for x in ys %}{{ x }}{% endfor %}{{ x }};{% endfor %}{{ x|default:"none" }}',
         {"xs": [1, 2], "ys": ["a", "b"]}, "ab1;ab2;none"),
        ('{{ x }}{% for x in xs %}{{ x }}{% endfor %}{{ x }}', {"x": "o", "xs": [1, 2]}, "o12o"),
        ('{% for i in xs %}{{ pre }}{{ i }}{% endfor %}', {"pre": "#", "xs": [7, 8]}, "#7#8"),
        ('{% for i in xs %}{% if loop.first %}[{% endif %}{{ i }}{% if loop.last %}]{% endif %}{% endfor %}', {"xs": [1, 2, 3]}, "[123]"),
        ('{% for r in rows %}{% for c in r %}{{ loop.index }}{% endfor %}/{{ loop.index }} {% endfor %}', {"rows": [[9, 9], [9]]}, "12/1 1/2 "),
        ('a{% for i in nope %}x{% endfor %}b{% for i in empty %}y{% endfor %}c', {"empty": []}, "abc"),
        ('{% if n %}yes{% else %}no{% endif %}', {"n": 0}, "no"),
        ('{% if n %}yes{% else %}no{% endif %}', {"n": k}, "yes"),
        ('{% if n %}yes{% else %}no{% endif %}', {}, "no"),
        ('{% if a %}x{% endif %}y', {}, "y"),
        ('{% if words|length %}some{% else %}none{% endif %}', {"words": []}, "none"),
        ('{% if words|length %}some{% else %}none{% endif %}', {"words": [w1]}, "some"),
        ('{% if nope|default:"x" %}set{% else %}unset{% endif %}', {}, "set"),
        ('{% for ch in nope|default:"ab" %}{{ ch|upper }}{% endfor %}', {}, "AB"),
        ('{% for p in people %}{{ ' + ch("p.nick", D(g), "upper") + ' }} {% endfor %}', {"people": [{"nick": w1}, {}, {"nick": w2}]},
         "%s %s %s " % (U(w1), U(g), U(w2))),
        ('plain text, no tags', {}, "plain text, no tags"),
        ('{{ loop.index|default:"-" }}{% for i in xs %}{{ loop.index }}{% endfor %}{{ loop.index|default:"-" }}', {"xs": [5, 5]}, "-12-"),
    ]
    fixed_cases = rule_cases(rules)
    files = package(rules)
    CONTEXT, FILTERS = files["minitpl/context.py"], files["minitpl/filters.py"]
    ORDER_GOOD, ORDER_BAD = (FORWARD, BACKWARD) if ltr else (BACKWARD, FORWARD)
    fixed = dict(files)
    fixed["test_minitpl.py"] = H.fill(VISIBLE, CHAIN=ch("user.nick", D(g), "upper"), GUEST_UP=U(g), NAME=n1, W1=w1, W2=w2,
                                      W3=w3, W1_UP=U(w1), W2_UP=U(w2), JOINED=", ".join([w1] + none + [w2, w3]))
    hidden = H.fill(HIDDEN, RULE_CASES=repr(fixed_cases), CASES=repr(cases), ERRORS=repr(ERRORS))
    empty_is_missing = H.swap(FILTERS, '''            if value is None:
                value = arg if arg is not None else ""
''', '''            if value is None or value == "":
                value = arg if arg is not None else ""
''')
    upper_none = H.swap(H.swap(FILTERS, ORDER_GOOD, ORDER_BAD), ON_VALUE[rules["missing_length"]], ON_NONE_TOO)
    wrong_fixes = [
        ("lookup_fixed_only", "missing values become None again, but the filter chain still runs the wrong way round",
         {"minitpl/context.py": CONTEXT}),
        ("order_fixed_only", "filters run in the documented direction, but a missing name still resolves to an empty string",
         {"minitpl/filters.py": FILTERS}),
        ("empty_string_counts_as_missing", "makes `default` fire on \"\" instead of repairing the lookup",
         {"minitpl/filters.py": empty_is_missing}),
        ("lookup_fixed_filters_touch_none", "repairs the lookup, keeps the reversed order and lets filters run on None",
         {"minitpl/context.py": CONTEXT, "minitpl/filters.py": upper_none}),
    ]
    # The reference answer of five other sets of rules: for each rule, the set that differs in that rule alone.
    for name, why in (("filters", "the filter chain runs in the other direction"),
                      ("first_position", "positions count from the other number"),
                      ("text_positions", "the other rule on positions in a string"),
                      ("missing_length", "the other length of a missing value"),
                      ("join_none", "another rule for an item that is None in a joined list")):
        wrong_fixes.append(("rules_of_another_set_" + name, "both defects repaired, but with the rules of another instance: "
                            + why, answer_files(neighbour(rules, name))))
    task = H.project_task(
        package="minitpl", test_file="test_minitpl.py", fixed=fixed,
        bugs=[("minitpl/context.py", LOOKUP_GOOD, LOOKUP_BAD), ("minitpl/filters.py", ORDER_GOOD, ORDER_BAD)],
        hidden_body=hidden,
        intro="`test_default_then_upper` fails; the other three tests pass.",
        order=["minitpl/__init__.py", "minitpl/context.py", "minitpl/filters.py", "minitpl/lexer.py", "minitpl/parser.py",
               "minitpl/render.py", "test_minitpl.py"],
        expect_fail=["test_default_then_upper"],
        expect_pass=["test_join", "test_loop_with_separator", "test_missing_renders_empty"],
        wrong_fixes=wrong_fixes,
        title="Bug-fix: template engine ignores `default` in a filter chain", difficulty=4,
        measures="two defects in two files, both required by the single failing test; reading a seven-file package against "
                 "its written specification; the direction of a filter chain, the first position, positions in a string, "
                 "the length of a missing value and a None item in a joined list are the instance's own")
    # The context size of the whole suite follows its longest prompt, and this is the longest: 36,864 tokens hold
    # while it has at most 13,056 characters (gen.assemble). A change that passes this mark must be a decision.
    assert len(task["prompt"]) <= MAX_PROMPT_CHARS, "c25: the prompt has %d characters" % len(task["prompt"])
    buggy = task["_buggy"]
    assert task["ref"] == H.project_response(answer_files(rules))
    # judged inside this process as the hidden test judges: the repaired package passes, the defective one fails ...
    assert not hidden_failures(load_render(fixed), fixed_cases, cases), \
        "c25: the repaired package fails %s" % hidden_failures(load_render(fixed), fixed_cases, cases)[:3]
    assert hidden_failures(load_render(buggy), fixed_cases, cases), "c25: the defective package passes the hidden cases"
    # ... every stored wrong repair fails ...
    for label, _, changed in wrong_fixes:
        assert hidden_failures(load_render(dict(buggy, **changed)), fixed_cases, cases), \
            "c25: the wrong repair %s passes the hidden cases of %s" % (label, rules)
    # ... and the reference answer of every other set of rules fails a FIXED case, whatever words were drawn.
    for other in all_rules():
        if other != rules:
            answer = load_render(dict(buggy, **answer_files(other)))
            assert any(_wrong(answer, template, data, want) for _, template, data, want in fixed_cases), \
                "c25: no fixed hidden case tells the rules %s from %s" % (rules, other)
    task["_rules"] = dict(rules)
    return task
