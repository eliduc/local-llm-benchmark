# -*- coding: utf-8 -*-
"""Task builders of the long-context code suite.

Three kinds of task over a synthetic code base (lc_world.py + lc_filler.py):

  trace      "what does this call return?"            answer: one integer        (exact_int)
  fix        a defect described only by its symptom   answer: the fixed function (python)
  implement  a new function bound by conventions      answer: the new function   (python)
             that are defined in other modules

Guarantees enforced HERE, at generation time (a violation aborts the generator):
  * every rule a task needs is stated exactly once in the prompt (SIGNATURES, unique anchors);
  * no needed module lies in the last TAIL_FREE of the prompt - the tail is filler only - and the
    modules a task designates as "spread" are pairwise at least MIN_GAP of the prompt apart;
  * the task text after the listing names no function of the code base (fix), only the new
    function (implement) or only the entry call (trace);
  * the reference answer passes the hidden cases, and every listed wrong answer fails them -
    including the one that is fitted to the visible example(s) of the prompt;
  * an independent implementation written from the documentation (lc_oracle.py) agrees with the
    generated code on every hidden case, i.e. documentation and code say the same thing;
  * the hidden cases of an implement task tell the project's rounding of charges from every other
    rounding IN THE NEW FUNCTION'S OWN STEPS (uplift and class discount, each with fractions
    dropped, the other documented rule and Python's round()): at least ROUNDING_MIN cases each.
"""
import ast
import datetime
import itertools
import random
import re

from lc_skins import SKINS, SKIN_ORDER
from lc_world import World, WEEKDAYS, banner, pyval, render_listing, run_call
from lc_filler import filler_stream
from lc_oracle import Oracle

CHARS_PER_TOKEN = 3.6      # the estimate named in the suite brief
TAIL_FREE = 0.15           # no needed fact in the last 15 % of the prompt
MIN_GAP = 0.08             # "spread" modules are pairwise >= 8 % of the prompt apart
CORE_SPAN = 0.55           # first-to-last core module covers >= 55 % of the prompt
ROUNDING_MIN = 4           # implement tasks: hidden cases that catch each wrong rounding of each own step
PRICE_DRAWS = 16           # implement tasks: how often the prices are drawn again to reach ROUNDING_MIN
# The size of a prompt, for EVERY seed (Layout stops the generator otherwise):
BUILT_FILL = (0.965, 1.015)  # a listing built as asked for has 96.5 % to 101.5 % of the characters asked for
                             # (30,000 tokens by characters / 3.6 asked for: 28,950 to 30,450)
SHRUNK_FILL_MIN = 0.92       # a listing whose size the room decides - it was shrunk to fit, or the room was less
                             # than what the tier asks for - fills at least 92 % of that room by the pessimistic
                             # estimate (a room of 60,000 tokens: 55,200 to 60,000)

# The ways a percentage of an amount gets rounded by hand: (label, expression, the world rule it IS).
# A new function that computes its uplift or its discount itself, instead of calling the project's
# charge helper, uses one of these; all but the world's own rule are wrong answers.
ROUNDINGS = (
    ("fraction_dropped", "{a} * {p} // 100", "floor"),
    ("always_up", "-(-{a} * {p} // 100)", "ceil"),
    ("half_up", "({a} * {p} + 50) // 100", "half_up"),
    ("python_round", "round({a} * {p} / 100)", "banker"),
)
# ... and the one-liner that never computes the percentage amount at all: the uplifted or the
# discounted amount as a float, rounded with round(). Wrong under either rule of the project, but in
# a "half a cent up" world only on exact halves - and there depending on the last bit of the float.
ROUND_THE_WHOLE = {
    "uplift": ("python_round_of_the_total", "{a} = round({a} * (1 + {p} / 100))"),
    "discount": ("python_round_of_the_remainder", "{a} = round({a} * (1 - {p} / 100))"),
}


class Redraw(Exception):
    """The prices drawn for an implement task cannot carry a guarantee; draw them again."""

SIGNATURES = (             # each rule sentence must occur exactly once in a prompt
    "The exception always wins",
    "includes both its first and its last number",
    "Monday is 0 and Sunday is 6",
    "falls on a weekend day is a holiday",
    "an exact multiple is never rounded up",
    "the bound itself included",
    "BOTH of them count",
    "The minimum is always enforced last",
    "must not be mixed up",
    "the LONGEST one decides",
)

HEADER = (
    'Below is the complete source code of "{project}": {blurb}. The project consists of {n} modules. For this '
    "listing they have been concatenated into ONE Python file with a single shared namespace: a banner comment "
    "marks the start of each module, every top-level name is unique across the project, and no imports between "
    "modules are needed. The modules are listed in no particular order. Your task follows after the listing.\n\n"
    "```python\n")
FENCE_END = "```\n\n"

# Verification code appended to the hidden cases. It runs in the grader's driver, whose globals
# hold the listing plus the model's code. A case is (function name, args, expectation); the
# expectation is ("ok", value) or ("raises", name of a project exception class).
HARNESS = r'''
def _lc_outcome(_name, _args):
    try:
        return ("ok", globals()[_name](*_args))
    except Exception as _exc:
        return ("raises", _exc)


def _lc_matches(_got, _want):
    if _want[0] == "ok":
        return (_got[0] == "ok" and isinstance(_got[1], bool) == isinstance(_want[1], bool)
                and _got[1] == _want[1])
    _cls = globals().get(_want[1])
    return _got[0] == "raises" and isinstance(_cls, type) and isinstance(_got[1], _cls)


def _lc_show(_got):
    return repr(_got[1]) if _got[0] == "ok" else "raised " + type(_got[1]).__name__


_lc_bad = []
for _lc_name, _lc_args, _lc_want in _LC_CASES:
    _lc_got = _lc_outcome(_lc_name, _lc_args)
    if not _lc_matches(_lc_got, _lc_want):
        _lc_bad.append("%s%r -> %s, expected %s" % (
            _lc_name, _lc_args, _lc_show(_lc_got),
            repr(_lc_want[1]) if _lc_want[0] == "ok" else "an exception of type " + _lc_want[1]))
assert not _lc_bad, "%d of %d hidden cases failed; first: %s" % (len(_lc_bad), len(_LC_CASES), _lc_bad[0][:300])
'''


# ---- generic helpers ----------------------------------------------------------------------
def est_tokens(text):
    return int(round(len(text) / CHARS_PER_TOKEN))


_DENSE_PIECE = re.compile(r"[A-Za-z]+|\d|([^\sA-Za-z\d])\1{3,}|[^\sA-Za-z\d]|\n[ \t]*")


def est_tokens_dense(text):
    """A deliberately pessimistic token count for code: every digit one token (Qwen-family
    tokenizers split numbers digit by digit), every punctuation mark one token - underscores
    inside names and each quote of a docstring included -, words by length, ALL-CAPS names in
    three-letter pieces. The only thing ever merged is a rule of four or more identical marks
    ("=====", "--------"), counted as one token per three characters. Used only to check that
    prompt + budget fit into num_ctx.

    One outside data point, for what it is worth: the v1 long-context prompt (184,787 characters
    of one-line docstrings with small numbers) is recorded in the benchmark's notes as "~54K"
    tokens on a Qwen model; this function gives 56,617 for it, i.e. 5 % more. The listings of
    this suite hold far more identifiers and punctuation than that text, which is where this
    count overshoots most, so the margin here should be larger - but it is not measured."""
    n = 0
    for m in _DENSE_PIECE.finditer(text):
        piece = m.group()
        if piece[0].isalpha():
            n += -(-len(piece) // 3) if (piece.isupper() and len(piece) > 2) else 1 + (len(piece) > 8) + (len(piece) > 14)
        elif m.group(1):
            n += -(-len(piece) // 3)
        else:
            n += 1
    return n


def make_asserts(cases):
    rows = ["    (%r, %r, %r)," % (name, args, want) for name, args, want in cases]
    return "_LC_CASES = [\n" + "\n".join(rows) + "\n]\n" + HARNESS


def check_inproc(listing, code, asserts):
    """Run a candidate answer against hidden cases in this process (the generator's own check;
    the self-test repeats it through the real grader)."""
    ns = {"__name__": "__model_under_test__"}
    try:
        exec(compile(listing + "\n\n" + code, "<candidate>", "exec"), ns)
        exec(compile(asserts, "<asserts>", "exec"), ns)
    except BaseException as e:            # noqa: BLE001
        return False, "%s: %s" % (type(e).__name__, str(e)[:240])
    return True, "ok"


def dedupe(calls):
    seen, out = set(), []
    for name, args in calls:
        k = (name, repr(args))
        if k not in seen:
            seen.add(k)
            out.append((name, args))
    return out


def weekday_note(days):
    days = sorted(set(days))
    parts = ["%s is a %s" % (d, WEEKDAYS[datetime.date.fromisoformat(d).weekday()]) for d in days]
    return "For reference: " + ", ".join(parts) + "."


def special_case(src, pairs):
    """`src` with an early return for each (args, value) pair, inserted after its docstring line."""
    lines = src.split("\n")
    params = [a.arg for a in ast.parse(src).body[0].args.args]
    cond = "(%s)" % ", ".join(params) if len(params) > 1 else params[0]
    patch, seen = [], set()
    for args, value in pairs:
        val = repr(tuple(args)) if len(params) > 1 else repr(args[0])
        if val not in seen:
            seen.add(val)
            patch += ["    if %s == %s:        # the reported request" % (cond, val), "        return %r" % (value,)]
    return "\n".join(lines[:2] + patch + lines[2:])


def traced(ns, fname, call_name, call_args):
    """[(args, result)] of every call of ns[fname] made while ns[call_name](*call_args) runs."""
    log, orig = [], ns[fname]

    def wrapper(*a):
        r = orig(*a)
        log.append((a, r))
        return r
    ns[fname] = wrapper
    try:
        ns[call_name](*call_args)
    finally:
        ns[fname] = orig
    return log


def call_tree(W, name, args):
    """(result, text) - the calls of core functions made by one call, as an indented tree."""
    ns = W.namespace()
    log, depth = [], [0]

    def wrap(fn_name, fn):
        def inner(*a):
            depth[0] += 1
            slot, d = len(log), depth[0]
            log.append("")
            try:
                r = fn(*a)
            finally:
                depth[0] -= 1
            log[slot] = "%s%s(%s) -> %r" % ("  " * (d - 1), fn_name, ", ".join(map(repr, a)), r)
            return r
        return inner
    for fn_name in W.fname.values():
        ns[fn_name] = wrap(fn_name, ns[fn_name])
    return ns[name](*args), "\n".join(log)


def round_robin(calls, limit):
    """Up to `limit` calls, taken in turn from each function name so that no function dominates."""
    by_fn = {}
    for c in calls:
        by_fn.setdefault(c[0], []).append(c)
    out, order = [], sorted(by_fn)
    while len(out) < limit and any(by_fn.values()):
        for fn in order:
            if by_fn[fn] and len(out) < limit:
                out.append(by_fn[fn].pop(0))
    return out


def rule_coverage(W, pool, pool_ok, extra=""):
    """{(rule, alternate): calls of `pool` whose result that misreading of the rule changes}.

    The hidden cases of every code task take some calls from EACH entry: an answer is wrong if it
    misreads any rule of the code base, not only the one a task happens to be about, and a
    battery that cannot tell the misreading from the rule would let it pass.
    """
    out = {}
    for k, a in W.variants():
        ns = W.namespace({k: a}, extra=extra)
        out[(k, a)] = [c for c, r in zip(pool, pool_ok) if run_call(ns, c[0], c[1]) != r]
    return out


# ---- listing layout -----------------------------------------------------------------------
class Layout:
    """Core + filler modules in their final order, and the prompt built from them."""

    def __init__(self, W, tag, spec, footer, spread, overrides=None):
        """spec["chars"] is the size asked for; spec["room"] the tokens the context leaves for a
        prompt. A prompt that is too long by the pessimistic estimate is rebuilt with fewer filler
        modules - same world, same task, same footer - until it fits.

        The size that comes out is held to a corridor, for EVERY seed, or the generator stops:
        a prompt whose size the room decides (it was shrunk, or spec["room_bound"] says that the
        room is less than what the tier asks for) fills at least SHRUNK_FILL_MIN of the room by
        the pessimistic estimate; a prompt built as asked for has BUILT_FILL of the characters
        asked for. (_build aims at 97 % to 101.2 % of its target, and each rebuild aims 0.6 %
        below the room, so neither bound is expected to bind.)"""
        self.W = W
        self.funcs = W.sources(overrides)
        self.footer = footer
        self.spread = list(spread)
        target = spec["chars"]
        for _ in range(12):
            self._build(tag, target)
            dense = est_tokens_dense(self.prompt)
            if dense <= spec["room"]:
                break
            target = int(target * min(spec["room"] / dense, 0.999) * 0.994)
        else:
            raise SystemExit("%s: cannot fit the prompt into %d tokens" % (tag, spec["room"]))
        if (target < spec["chars"] or spec.get("room_bound")) and dense < SHRUNK_FILL_MIN * spec["room"]:
            raise SystemExit("%s: the listing comes to %d tokens, less than %d %% of the %d tokens of room that decide "
                             "its size" % (tag, dense, round(SHRUNK_FILL_MIN * 100), spec["room"]))
        if target == spec["chars"] and not BUILT_FILL[0] * target <= len(self.prompt) <= BUILT_FILL[1] * target:
            raise SystemExit("%s: the prompt has %d characters, outside %.1f %% to %.1f %% of the %d asked for"
                             % (tag, len(self.prompt), BUILT_FILL[0] * 100, BUILT_FILL[1] * 100, target))
        self._check()

    def _build(self, tag, target_chars):
        W, funcs, footer, spread = self.W, self.funcs, self.footer, self.spread
        rng = random.Random("layout:%s" % (tag,))
        S = W.skin
        core = list(W.modules)
        rendered = {m.name: m.render(funcs) for m in core}
        header_len = len(HEADER.format(project=S["project"], blurb=S["blurb"], n=99)) + len("import datetime\n\n\n")
        size = header_len + len(FENCE_END) + len(footer) + sum(len(r) + 2 for r in rendered.values())
        filler, self.smoke, misses = [], [], 0
        dense = target_chars - size > 150000        # very big listings get bigger filler modules, not only more
        for m, calls in filler_stream(W, tag, dense):
            r = m.render(funcs)
            if size + len(r) + 2 > target_chars * 1.012:
                misses += 1
                if misses > 12 or size >= target_chars * 0.988:
                    break
                continue
            filler.append(m)
            rendered[m.name] = r
            self.smoke += calls
            size += len(r) + 2
            if size >= target_chars * 0.995:
                break
        if size < target_chars * 0.97:
            raise SystemExit("%s: only %d of %d characters - the skin has too few topics for this size"
                             % (tag, size, target_chars))
        errors, rest = core[0], core[1:]
        for attempt in range(6000):
            fill = filler[:]
            rng.shuffle(fill)
            tail, acc = [], 0
            while fill and acc < (TAIL_FREE + 0.02) * size:
                m = fill.pop()
                tail.append(m)
                acc += len(rendered[m.name]) + 2
            body = rest + fill
            rng.shuffle(body)
            order = [errors] + body + tail
            pos, off = {}, header_len
            for m in order:
                pos[m.name] = off
                off += len(rendered[m.name]) + 2
            core_pos = [pos[m.name] for m in rest]
            if (all(abs(pos[x] - pos[y]) >= MIN_GAP * size for x, y in itertools.combinations(spread, 2))
                    and max(core_pos) - min(core_pos) >= CORE_SPAN * size):
                break
        else:
            raise SystemExit("%s: no module order satisfies the placement rules" % tag)
        self.order = order
        self.listing = render_listing(order, funcs)
        self.prompt = (HEADER.format(project=S["project"], blurb=S["blurb"], n=len(order))
                       + self.listing + FENCE_END + footer)

    def _check(self):
        W, prompt = self.W, self.prompt
        assert "```" not in self.listing
        flat = re.sub(r"\s+", " ", prompt)
        for sig in SIGNATURES:
            assert flat.count(sig) == 1, "rule sentence not unique: %r x%d" % (sig, flat.count(sig))
        # every top-level name defined once
        tree = ast.parse(self.listing)
        names = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
        names += [t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets]
        dup = sorted(set(x for x in names if names.count(x) > 1))
        assert not dup, "duplicate top-level names: %s" % dup
        self.names = names
        # needed modules: unique banner, outside the tail
        self.facts = []
        for m in W.modules:
            anchor = banner(m.name) + "\n"
            assert prompt.count(anchor) == 1, anchor
            start = prompt.index(anchor)
            end = start + len(m.render(self.funcs))
            assert end <= (1 - TAIL_FREE) * len(prompt) + 1, "core module %s in the tail" % m.name
            self.facts.append({"module": m.name, "role": m.role, "pos": round(start / len(prompt), 4),
                               "spread": m.name in self.spread})
        assert prompt.endswith(self.footer) and len(self.footer) < 0.05 * len(prompt)
        # the filler really runs
        ns = {}
        exec(compile(self.listing, "<listing>", "exec"), ns)
        for name, args in self.smoke:
            ns[name](*args)

    def footer_names(self):
        """Top-level names of the listing that the task text mentions."""
        words = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", self.footer))
        return sorted(words & set(self.names))

    def meta(self):
        p = self.prompt
        return {"prompt_chars": len(p), "prompt_tokens_est": est_tokens(p),
                "prompt_tokens_dense_est": est_tokens_dense(p), "modules": len(self.order),
                "top_level_names": len(self.names), "facts": self.facts,
                "tail_free": TAIL_FREE, "min_gap": MIN_GAP}


EPILOGUE_MARK = "# ---- harness epilogue: not part of the listing shown to the model"


def listing_of(test):
    """The listing of a code test - its preamble without the harness epilogue - as check_inproc
    takes it."""
    return test["preamble"].split("\n\n" + EPILOGUE_MARK, 1)[0]


def epilogue(W, order):
    """Harness code appended to the preamble only (never shown to a model): registers every
    section name as an importable alias of the shared namespace, so that an answer which writes
    `from <module> import <name>` is not failed for its import style."""
    import sys
    names = [m.name for m in order]
    clash = [n for n in names if n in sys.stdlib_module_names]
    assert not clash, "section names shadow stdlib modules: %s" % clash
    return '''

''' + EPILOGUE_MARK + ''' -------------------------
import sys as _lc_sys
import types as _lc_types


class _LcSection(_lc_types.ModuleType):
    def __getattr__(self, name):
        if name in _lc_namespace:
            return _lc_namespace[name]
        sub = _lc_sys.modules.get(self.__name__ + "." + name)
        if sub is None:
            raise AttributeError(name)
        return sub


_lc_namespace = globals()
_lc_package = _LcSection(%r)
_lc_package.__path__ = []
_lc_sys.modules.setdefault(%r, _lc_package)
for _lc_section in %r:
    _lc_sys.modules.setdefault(_lc_section, _LcSection(_lc_section))
    _lc_sys.modules.setdefault(%r + _lc_section, _LcSection(%r + _lc_section))
''' % (W.skin["pkg"], W.skin["pkg"], tuple(names), W.skin["pkg"] + ".", W.skin["pkg"] + ".")


def base_test(spec, layout, extra_meta):
    meta = layout.meta()
    meta["package"] = layout.W.skin["pkg"]
    meta.update(extra_meta)
    return {"id": spec["id"], "title": spec["title"], "category": spec["category"],
            "difficulty": spec["difficulty"], "task_type": spec["kind"], "prompt": layout.prompt,
            "budget_tokens": spec["budget"], "num_ctx": spec["num_ctx"], "meta": meta}


def python_test(spec, layout, asserts, extra_meta):
    t = base_test(spec, layout, extra_meta)
    t.update({"verify_type": "python", "lang": "python",
              "preamble": layout.listing + epilogue(layout.W, layout.order), "asserts": asserts})
    return t


# ---- TRACE --------------------------------------------------------------------------------
def show_call(name, args):
    return "%s(%s)" % (name, ", ".join(pyval(a) for a in args))


def trace_footer(call_text, days):
    return (
        "QUESTION\n\n"
        "What value does the call\n\n"
        "    %s\n\n"
        "return when it is executed in this code base? %s\n\n"
        "Work it out from the code. Finish your reply with one line of exactly this form, giving the value as a "
        "plain integer:\n\n"
        "ANSWER: <integer>\n" % (call_text, weekday_note(days)))


def build_trace(spec, skin_key, seed):
    """A call whose result depends on rules in many modules.

    The input is searched for, not drawn: it must make as many rules as possible MATTER, i.e. for
    each of them the realistic misreading (a wrong alternate of the world) gives another result.
    Those other results are the wrong answers of the self-test.
    """
    large = spec["size"] == "large"
    tag = "%s:%s" % (seed, spec["id"])
    # large: a stored sheet with one line of each service; the rebate threshold is set to that
    # very number of lines, so that "at least" and "more than" give different totals
    W = World(SKINS[skin_key], tag, cons_min=3 if large else None)
    rng = random.Random("trace:%s" % tag)
    N, F, M = W.N, W.fname, W.M
    ok = W.namespace()
    alts = {(k, a): W.namespace({k: a}) for k, a in W.variants()}

    def biased_line(flow):
        num = W.rand_site(rng, kind=rng.choice(("exception", "exception", "edge", "plain")))
        code = W.render_site(rng, num, messy=True)
        qty = W.rand_qty(rng)
        if flow == "A":
            return (N["A"], code, qty, W.rand_day(rng))
        if flow == "C":
            return (N["C"], code, qty, W.rand_day(rng, kind=rng.choice(("any", "any", "weekend"))),
                    rng.randrange(40, 900) * 1000 + rng.randrange(0, 1000))
        first = W.rand_day(rng)
        last = (datetime.date.fromisoformat(first) + datetime.timedelta(rng.choice((1, 2)))).isoformat()
        return (N["B"], code, qty, first, last)

    def misreadings(call_name, call_args, truth):
        wrong = {}
        for (k, a), ns in alts.items():
            r2 = run_call(ns, call_name, call_args)
            if r2 != truth:
                wrong.setdefault(k, []).append((a, r2))
        return wrong

    ranked = []            # (number of rules that matter, not clamped to the minimum, payload, answer, wrong)
    if not large:
        call_name, need = F["quoteA"], 4
        for i in range(5000):
            line = biased_line("A")
            args = (line[1], line[2], line[3], W.rand_account(rng, messy=rng.random() < 0.5))
            r = run_call(ok, call_name, args)
            if r[0] != "ok":
                continue
            wrong = misreadings(call_name, args, r)
            clamped = r[1] == W.P["minimum"][ok[N["account_class"]](args[3])]
            ranked.append((len(wrong), not clamped, i, args, r[1], wrong))
    else:
        call_name, need, table = F["sheet_total"], 8, N["SHEETS"]
        reach = len(set(k for k, _ in W.variants()))       # every rule lies on the path of such a sheet
        sid = "%s-%04d" % (W.P["sheet_prefix"], rng.randrange(100, 9900))
        while sid in W.P["sheets"]:
            sid = "%s-%04d" % (W.P["sheet_prefix"], rng.randrange(100, 9900))
        slot = rng.randrange(len(W.P["sheets"]))
        full = near = 0
        for i in range(5000):
            lines = [biased_line("A"), biased_line("B"), biased_line("C")]
            rng.shuffle(lines)
            sheet = {"account": W.rand_account(rng), "lines": tuple(lines)}
            for ns in [ok] + list(alts.values()):
                ns[table][sid] = sheet
            r = run_call(ok, call_name, (sid,))
            if r[0] != "ok":
                continue
            n = len(misreadings(call_name, (sid,), r))
            ranked.append((n, True, i, sheet, r[1], None))
            full += n >= reach
            near += n >= reach - 1
            # a dozen inputs on which every rule matters - or, in a world where that hardly ever
            # happens, a dozen on which all but one do
            if full >= 12 or (i >= 1500 and near >= 12):
                break
    if large:
        ranked.sort(key=lambda c: (-c[0], c[2]))                      # as many rules as possible
    else:
        ranked.sort(key=lambda c: (abs(c[0] - need), not c[1], c[2]))  # exactly `need`, result not the class minimum

    spread = [M["quotesA"], M["exceptions"], M["calendar"], M["terms"]] + ([M["sheets"]] if large else [])
    layout = None
    for n_rules, _, _, payload, answer, wrong in ranked[:40]:
        assert n_rules >= need, "%s: only %d rules matter for the best input" % (spec["id"], n_rules)
        if large:
            W.replace_sheet(slot, sid, payload["account"], payload["lines"])
            call_args = (sid,)
            days = [l[3] for l in payload["lines"]] + [l[4] for l in payload["lines"] if l[0] == N["B"]]
            for ns in [ok] + list(alts.values()):
                ns[table][sid] = payload
            wrong = misreadings(call_name, call_args, ("ok", answer))
        else:
            call_args, days = payload, [payload[2]]
        assert W.namespace()[call_name](*call_args) == answer
        call_text = show_call(call_name, call_args)
        layout = Layout(W, tag, spec, trace_footer(call_text, days), spread)
        if not re.search(r"(?<!\d)%d(?!\d)" % answer, layout.prompt):
            break                                   # the value itself must not stand anywhere in the prompt
        layout = None
    assert layout, "%s: every candidate answer also occurs as a number in the prompt" % spec["id"]
    mentioned = layout.footer_names()
    assert mentioned == [call_name], mentioned

    result, tree = call_tree(W, call_name, call_args)
    assert result == answer
    by_the_book = Oracle(W).dispatch()[call_name](*call_args)
    assert by_the_book == answer, "documentation says %r, code says %r" % (by_the_book, answer)
    wrong_values = {}
    for k in sorted(wrong):
        for a, r2 in wrong[k]:
            if r2[0] == "ok" and r2[1] != answer and r2[1] not in wrong_values.values():
                wrong_values["%s.%s" % (k, a)] = r2[1]
    assert len(wrong_values) >= 2
    notes = ("%s\n= %d\n\nCall tree (correct code):\n%s\n\nRules that matter for this input (%d): the result "
             "changes if one of them is misread\n%s\n"
             % (call_text, answer, tree, len(wrong),
                "\n".join("  %-30s %s -> %s" % ("%s.%s" % (k, a), W.alts[k][a]["what"],
                                                r2[1] if r2[0] == "ok" else "raises " + r2[1])
                          for k in sorted(wrong) for a, r2 in wrong[k])))
    test = base_test(spec, layout, {"skin": skin_key, "world_seed": tag, "call": call_text,
                                    "rules_that_matter": sorted(wrong), "mentions": mentioned})
    test.update({"verify_type": "exact_int", "expected": answer})
    return {"test": test, "ref": "ANSWER: %d\n" % answer, "ref_ext": "txt", "notes": notes,
            "wrong": {"misread_" + k.replace(".", "_"): "ANSWER: %d\n" % v
                      for k, v in list(wrong_values.items())[:6]}}


# ---- FIX ----------------------------------------------------------------------------------
def report_text(S, flow, args):
    f = S["flows"][flow]["report"]
    if flow == "A":
        code, qty, day, acct = args
        return f.format(qty=qty, code=code, day=day, account=acct), [day]
    if flow == "B":
        code, qty, first, last, acct = args
        return f.format(qty=qty, code=code, first=first, last=last, account=acct), [first, last]
    code, qty, day, acct, value = args
    return f.format(qty=qty, code=code, day=day, account=acct, value=value), [day]


def build_fix(spec, skin_key, seed):
    tag = "%s:%s" % (seed, spec["id"])
    S = SKINS[skin_key]
    W = World(S, tag)
    rng = random.Random("fix:%s" % tag)
    F, M = W.fname, W.M
    ok = W.namespace()
    quote = {"A": F["quoteA"], "B": F["quoteB"], "C": F["quoteC"]}
    levels = {"clean": ("clean", "medium"), "subtle": ("subtle",)}[spec["level"]]
    cands = [c for c in W.variants(levels) if c[0] != "sheet_total" and c[0] not in spec.get("avoid", ())]
    rng.shuffle(cands)
    pool = []
    for i in range(6):
        pool += W.regression_calls(random.Random("pool:%s:%d" % (tag, i)), n_flow=120)
    pool = dedupe(pool)
    pool_ok = [run_call(ok, n, a) for n, a in pool]
    coverage = rule_coverage(W, pool, pool_ok)
    chosen = None
    for key, alt in cands:
        bad = W.namespace({key: alt})
        sens = coverage[(key, alt)]
        direct = [c for c in sens if c[0] == F[key]]
        via_quote = [c for c in sens if c[0] in quote.values()]
        examples = []
        exrng = random.Random("example:%s:%s.%s" % (tag, key, alt))
        for flow in "ABC":
            for _ in range(500):
                args = W.flow_args(exrng, flow, messy=False)
                r1, r2 = run_call(ok, quote[flow], args), run_call(bad, quote[flow], args)
                if r1[0] == "ok" and r1 != r2:
                    examples.append((flow, args, r1[1], r2[1] if r2[0] == "ok" else None))
        if len(direct) >= 4 and len(via_quote) >= 8 and len(examples) >= 3:
            chosen = (key, alt, bad, sens, examples)
            break
    assert chosen, "%s: no usable defect" % spec["id"]
    key, alt, bad, sens, examples = chosen
    flows = sorted(set(e[0] for e in examples))
    flow = rng.choice(flows)
    ex = rng.choice([e for e in examples if e[0] == flow])
    _, ex_args, good_value, bad_value = ex

    # hidden cases: a regression sweep over every core function, calls that the planted defect
    # changes, and calls that every OTHER misreading of every rule changes
    calls = W.regression_calls(random.Random("hidden:%s" % tag), n_flow=40)
    targeted = round_robin(sens, 60)
    for k, a in W.variants():
        if (k, a) != (key, alt):
            targeted += round_robin(coverage[(k, a)], 8)
    calls = dedupe(calls + targeted + [(quote[flow], ex_args)])
    cases = [(n, a, run_call(ok, n, a)) for n, a in calls]
    n_sens = sum(1 for n, a, want in cases if run_call(bad, n, a) != want)
    sens_fns = sorted(set(n for n, a, want in cases if run_call(bad, n, a) != want))
    assert n_sens >= 12 and F[key] in sens_fns and len(sens_fns) >= 2, (n_sens, sens_fns)
    for k, a in W.variants():
        ns = W.namespace({k: a})
        caught = sum(1 for n, args, want in cases if run_call(ns, n, args) != want)
        assert caught >= (1 if k == "sheet_total" else 3), "hidden cases cannot tell %s.%s from the rule" % (k, a)
    differ = Oracle(W).disagreements(cases)
    assert not differ, "documentation and code disagree: %r" % (differ[:2],)
    for k, src in sorted(W.rewrites.items()):      # a correct rewrite of ANY rule is the rule: no case may tell
        ns = W.namespace(extra=src)
        told = [(n, a) for n, a, want in cases if run_call(ns, n, a) != want]
        assert not told, "%s: hidden cases reject a correct rewrite of %s: %r" % (spec["id"], k, told[:2])
    asserts = make_asserts(cases)

    sentence, days = report_text(S, flow, ex_args)
    if bad_value is None:
        symptom = ("A user reports a wrong result. The request for %s is refused with an error instead of being "
                   "priced. By the rules that the code base itself documents, it is a valid request and its price "
                   "is %d cents." % (sentence, good_value))
    else:
        symptom = ("A user reports a wrong price. The price for %s comes out as %d cents. By the rules that the "
                   "code base itself documents, it has to be %d cents." % (sentence, bad_value, good_value))
    footer = (
        "TASK: find and fix a defect\n\n"
        "%s %s\n\n"
        "What you can rely on:\n"
        "- Exactly one function of the code base is defective: its code does not do what the project's "
        "documentation (module docstrings and comments) says. All documentation and all data tables are "
        "correct.\n"
        "- The defect is not limited to the reported request. Other inputs, and other features that use the same "
        "function, are wrong as well. Fix the cause; do not special-case the reported request.\n\n"
        "Reply with one fenced ```python block that contains the complete corrected definition of that one "
        "function - same name, same parameters - and no other code. A short explanation outside the block is "
        "welcome but not required.\n" % (symptom, weekday_note(days)))
    policy = W.alts[key][alt]["policy"]
    spread = [M["quotes" + flow], W.module_of(key), policy]     # entry point, defect, documentation
    assert len(set(spread)) == 3, spread
    layout = Layout(W, tag, spec, footer, spread, overrides={key: alt})
    mentioned = layout.footer_names()
    assert not mentioned, "the task text names code-base identifiers: %s" % mentioned

    ref = W.funcs[key]
    buggy = W.alts[key][alt]["src"]
    wrong = {"unchanged_defect": buggy}
    # fitted to the report, inside the defective function
    log = traced(W.namespace(), F[key], quote[flow], ex_args)
    hit = [(a, r) for a, r in log if run_call(bad, F[key], a) != ("ok", r)]
    assert hit, "the reported request does not reach the defective function with a differing result"
    wrong["fitted_to_report"] = special_case(buggy, hit)
    # symptom patched in the quote function of the report
    wrong["symptom_patch_in_quote"] = special_case(W.funcs["quote" + flow], [(ex_args, good_value)])
    # a different mistake in the right function
    for other in sorted(W.alts[key]):
        if other != alt:
            wrong["other_mistake_same_function"] = W.alts[key][other]["src"]
            break
    # a "fix" applied to an innocent function of the same chain
    innocent = [(k, a) for k, a in W.variants() if k != key and k != "sheet_total"]
    k2, a2 = rng.choice(innocent)
    wrong["wrong_function_changed"] = W.alts[k2][a2]["src"]
    # a second innocent function broken, and an innocent function rewritten CORRECTLY: with these the
    # self-test builds replies that rewrite several functions in separate blocks (checker.py grades
    # such a reply as one answer, so "one of these three" must fail and fix + harmless rewrite pass)
    k3, a3 = rng.choice([x for x in innocent if x[0] != k2])
    wrong["second_wrong_function_changed"] = W.alts[k3][a3]["src"]
    kr = rng.choice(sorted(k for k in W.rewrites if k not in (key, k2, k3)))
    other_rewrite = W.rewrites[kr]

    ok_ref, why = check_inproc(layout.listing, ref, asserts)
    assert ok_ref, "reference fails: %s" % why
    ref_alt = W.rewrites[key]                 # the same fix, written from scratch in another way
    assert ref_alt != ref
    ok_alt, why = check_inproc(layout.listing, ref_alt, asserts)
    assert ok_alt, "%s: a correct rewrite of %s fails the hidden cases: %s" % (spec["id"], F[key], why)
    for label, code in wrong.items():
        passed, _ = check_inproc(layout.listing, code, asserts)
        assert not passed, "%s: wrong answer %s passes the hidden cases" % (spec["id"], label)
    # several functions rewritten in one reply = one answer: the fix does not excuse a broken neighbour,
    # and a correct rewrite of a neighbour does not spoil the fix
    for label in ("wrong_function_changed", "second_wrong_function_changed"):
        passed, _ = check_inproc(layout.listing, ref + "\n\n\n" + wrong[label], asserts)
        assert not passed, "%s: the fix next to %s passes the hidden cases" % (spec["id"], label)
    passed, why = check_inproc(layout.listing, ref + "\n\n\n" + other_rewrite, asserts)
    assert passed, "%s: the fix next to a correct rewrite of %s fails: %s" % (spec["id"], F[kr], why)
    # the fitted answers really do satisfy the visible report
    for label in ("fitted_to_report", "symptom_patch_in_quote"):
        ns = {}
        exec(compile(layout.listing + "\n\n" + wrong[label], "<fitted>", "exec"), ns)
        assert ns[quote[flow]](*ex_args) == good_value, label

    defect = {"function": F[key], "module": W.module_of(key), "rule": key, "kind": "%s.%s" % (key, alt),
              "what": W.alts[key][alt]["what"], "rule_documented_in": policy, "reported_feature": quote[flow],
              "reported_args": list(ex_args), "reported_value": bad_value, "documented_value": good_value}
    notes = ("Defective function: %s (module %s)\nMistake: %s\nThe rule is documented in module: %s\n"
             "Reported request: %s%r -> %s, documented rules give %d\nHidden cases: %d, of which %d give a "
             "different result with the defect (functions: %s)\n"
             % (F[key], W.module_of(key), W.alts[key][alt]["what"], policy, quote[flow], tuple(ex_args),
                "an error" if bad_value is None else bad_value,
                good_value, len(cases), n_sens, ", ".join(sens_fns)))
    test = python_test(spec, layout, asserts, {
        "skin": skin_key, "world_seed": tag, "defect": defect, "hidden_cases": len(cases),
        "bug_sensitive_cases": n_sens, "mentions": mentioned,
        "hedge_material": {"wrong_function_changed": F[k2], "second_wrong_function_changed": F[k3],
                           "other_function_rewritten": F[kr]}})
    return {"test": test, "ref": ref + "\n", "ref_alt": ref_alt + "\n", "ref_ext": "py", "notes": notes,
            "ref_extra": {"other_function_rewritten": other_rewrite + "\n"},
            "wrong": {k: v + "\n" for k, v in wrong.items()}}


# ---- IMPLEMENT ----------------------------------------------------------------------------
def build_implement(spec, skin_key, seed):
    """The prices of the new service are drawn again until the hidden cases carry the rounding guarantee."""
    why = None
    for draw in range(PRICE_DRAWS):
        try:
            return _build_implement(spec, skin_key, seed, draw)
        except Redraw as e:
            why = e
    raise SystemExit("%s: none of %d price draws carries the rounding guarantee (%s)" % (spec["id"], PRICE_DRAWS, why))


def _build_implement(spec, skin_key, seed, draw):
    large = spec["size"] == "large"
    tag = "%s:%s" % (seed, spec["id"])
    S = SKINS[skin_key]
    wrng = random.Random("implworld:%s" % tag)
    W = World(S, tag, weekend=wrng.choice(((4, 5), (6,), (6, 0))),      # never the Saturday/Sunday default
              odd_discount=True)
    rng = random.Random("impl:%s:%d" % (tag, draw))
    N, P, M, F = W.N, W.P, W.M, W.fname
    site, q, uph = S["site"], S["qty_var"], S["unit_phrase"]
    d = N["D"]
    fname = "quote_%s_run" % d if large else "quote_%s" % d
    # Prices that end in 5, on purpose. The uplift percentages are multiples of 5; with prices that are
    # multiples of 10 every uplift ended on .0 or .5 of a cent - exactly where "half a cent up" and
    # "any fraction up" agree, so an answer that rounded its uplift by the wrong one of the two rules
    # passed every hidden case. Now a base amount ends in 5 or 0 and an uplift on .25, .5, .75 or .0.
    # One price is 15 and the other 5 above a multiple of 20: for every odd discount percentage, ten
    # units at one of the two prices then give a discount of exactly half a cent above an EVEN number
    # of cents - the one place where Python's round() and "half a cent up" part ways.
    same = rng.randrange(25, 45) * 20 + 15
    cross = same + rng.randrange(8, 25) * 20 + 10
    wpct, hpct = rng.choice((15, 25, 35)), rng.choice((45, 55, 65))
    extra = rng.randrange(6, 20) * 10 + 10
    top_band = P["bandsA"][0][0]
    fmt = dict(N, fname=fname, site=site, q=q, same=same, cross=cross, w=wpct, h=hpct, extra=extra, d=d,
               a=N["A"], AU=N["AU"], BU=N["BU"], cp=N["charge_pct"], pp=N["commission_pct"], dk=N["day_kind"],
               ac=N["account_class"], st=N["settle"], regf=N["region"], unitsf=N["units"],
               step=P["step"], min_units=P["min_units"], doc=S["flows"]["D"]["doc"])

    if not large:
        ref = '''
def {fname}(from_{site}_code, to_{site}_code, {q}, day, account):
    """Price in cents for {doc}."""
    origin = {norm}(from_{site}_code)
    target = {norm}(to_{site}_code)
    rate = {same} if {regf}(origin) == {regf}(target) else {cross}
    amount = rate * {unitsf}({q})
    uplift_pct = {{"regular": 0, "weekend": {w}, "holiday": {h}}}[{dk}(day)]
    amount += {cp}(amount, uplift_pct)
    return {st}(amount, account)
'''.format(**fmt).strip("\n")
        ref_alt = '''
def {fname}(from_{site}_code, to_{site}_code, {q}, day, account):
    codes = [{norm}(raw) for raw in (from_{site}_code, to_{site}_code)]
    regions = [{regf}(code) for code in codes]
    amount = ({same} if regions[0] == regions[1] else {cross}) * {unitsf}({q})
    kind = {dk}(day)
    if kind == "weekend":
        amount += {cp}(amount, {w})
    elif kind == "holiday":
        amount += {cp}(amount, {h})
    name = {ac}(account)
    amount -= {cp}(amount, {DISCOUNT}[name])
    return max(amount, {MINIMUM}[name])
'''.format(**fmt).strip("\n")
        naive = '''
def {fname}(from_{site}_code, to_{site}_code, {q}, day, account):
    def region_of(code):
        number = int(code.split("-")[1])
        for first, last, region in {RANGES}:
            if first <= number <= last:
                return region
        raise {UnknownSiteError}(code)

    rate = {same} if region_of(from_{site}_code) == region_of(to_{site}_code) else {cross}
    amount = rate * max(-(-{q} // {step}), {min_units})
    date = datetime.date.fromisoformat(day)
    if (date.month, date.day) in {HOLIDAYS}:
        amount += amount * {h} // 100
    elif date.weekday() >= 5:
        amount += amount * {w} // 100
    return {st}(amount, account)
'''.format(**fmt).strip("\n")
        wrong = {
            "fitted_to_examples": naive,
            "payout_rounding": ref.replace("%s(amount, uplift_pct)" % fmt["cp"], "%s(amount, uplift_pct)" % fmt["pp"]),
            "saturday_sunday_weekend": ref.replace(
                "    uplift_pct = {\"regular\": 0, \"weekend\": %d, \"holiday\": %d}[%s(day)]" % (wpct, hpct, fmt["dk"]),
                "    date = datetime.date.fromisoformat(day)\n"
                "    if (date.month, date.day) in %s or day in %s:\n        uplift_pct = %d\n"
                "    elif date.weekday() >= 5:\n        uplift_pct = %d\n    else:\n        uplift_pct = 0"
                % (N["HOLIDAYS"], N["CLOSURES"], hpct, wpct)),
            "codes_not_normalised": ref.replace("%s(from_%s_code)" % (N["norm"], site), "from_%s_code" % site)
                                       .replace("%s(to_%s_code)" % (N["norm"], site), "to_%s_code" % site),
            "exceptions_ignored": ref.replace(
                "    rate = %d if %s(origin) == %s(target) else %d" % (same, fmt["regf"], fmt["regf"], cross),
                "    def region_of(code):\n        number = %s(code)\n        for first, last, region in %s:\n"
                "            if first <= number <= last:\n                return region\n"
                "        raise %s(code)\n\n    rate = %d if region_of(origin) == region_of(target) else %d"
                % (N["number"], N["RANGES"], N["UnknownSiteError"], same, cross)),
        }

        uplift_line = "    amount += %s(amount, uplift_pct)" % fmt["cp"]
        terms_line = "    return %s(amount, account)" % fmt["st"]
        by_hand = {      # the reference with one percentage step written out by hand (a whole statement)
            "uplift": lambda stmt: ref.replace(uplift_line, "    " + stmt.format(a="amount", p="uplift_pct")),
            "discount": lambda stmt: ref.replace(
                terms_line, "    name = %s(account)\n    %s\n    return max(amount, %s[name])"
                % (fmt["ac"], stmt.format(a="amount", p="%s[name]" % N["DISCOUNT"]), N["MINIMUM"])),
        }

        def rand_args(r, plain=False):
            a = W.rand_site(r, kind="plain" if plain else None)
            if r.random() < 0.4:
                first, last, _ = next(x for x in P["ranges"] if x[0] <= a <= x[1]) if any(
                    x[0] <= a <= x[1] for x in P["ranges"]) else P["ranges"][0]
                b = r.randrange(first, last + 1)
            else:
                b = W.rand_site(r, kind="plain" if plain else None)
            ca = W.render_site(r, a, messy=(not plain) and r.random() < 0.5)
            cb = W.render_site(r, b, messy=(not plain) and r.random() < 0.5)
            if not plain and r.random() < 0.1:
                bad = W.bad_site(r) if r.random() < 0.5 else W.canon(W.rand_site(r, kind="unknown"))
                if r.random() < 0.5:
                    ca = bad
                else:
                    cb = bad
            return (ca, cb, W.rand_qty(r), W.rand_day(r), W.rand_account(r, messy=(not plain) and r.random() < 0.3))
        signature = "def %s(from_%s_code, to_%s_code, %s, day, account):" % (fname, site, site, q)
        rules = [
            "Both %s codes arrive as typed by a clerk. They are brought to canonical form and checked exactly as "
            "the %s code of every existing quote is; a code that an existing quote would refuse is refused here "
            "with the same exception." % (site, site),
            "The quantity is charged in the project's chargeable %ss." % uph,
            "Each chargeable %s costs %d cents if both %ss belong to the same region and %d cents otherwise. "
            "The region of a %s is the one the project assigns to it. The base amount is the number of "
            "chargeable %ss times that price." % (uph, same, site, cross, site, uph),
            "On a weekend day the base amount is increased by %d percent of itself, on a holiday by %d percent; "
            "a regular day adds nothing. What kind of day `day` (an ISO date string) is, is decided by the "
            "project's service calendar. The increase is a charge, computed once on the whole base amount and "
            "rounded the way the project rounds charges." % (wpct, hpct),
            "Finally the commercial terms of the account's class are applied, exactly as existing quotes apply "
            "them.",
        ]
        n_examples = 2
    else:
        ref = '''
def {fname}(legs, account):
    """Price in cents for a run of {d} legs, each (from code, to code, quantity, day)."""
    total = 0
    for from_code, to_code, {q}, day in legs:
        origin = {norm}(from_code)
        target = {norm}(to_code)
        if origin == target:
            raise {Rejected}("a leg needs two different {site}s")
        units = {unitsf}({q})
        amount = ({same} if {regf}(origin) == {regf}(target) else {cross}) * units
        if {a}_band({q}) == {AU}_BANDS[0][0]:
            amount += {extra} * units
        amount += {cp}(amount, {AU}_UPLIFT_PCT[{dk}(day)])
        total += amount
    name = {ac}(account)
    total -= {cp}(total, {DISCOUNT}[name])
    return max(total, {MINIMUM}[name] * len(legs))
'''.format(**fmt).strip("\n")
        ref_alt = '''
def _{d}_leg_amount(from_code, to_code, {q}, day):
    origin, target = {norm}(from_code), {norm}(to_code)
    if origin == target:
        raise {Rejected}("the same {site} twice")
    per_unit = {same} if {regf}(origin) == {regf}(target) else {cross}
    if {a}_band({q}) == max({AU}_BANDS, key=lambda item: item[1])[0]:
        per_unit += {extra}
    base = per_unit * {unitsf}({q})
    return base + {cp}(base, {AU}_UPLIFT_PCT[{dk}(day)])


def {fname}(legs, account):
    if not legs:
        return 0
    total = sum(_{d}_leg_amount(*leg) for leg in legs)
    return max({st}(total, account), {MINIMUM}[{ac}(account)] * len(legs))
'''.format(**fmt).strip("\n")
        naive = '''
def {fname}(legs, account):
    def region_of(code):
        number = int(code.split("-")[1])
        for first, last, region in {RANGES}:
            if first <= number <= last:
                return region
        raise {UnknownSiteError}(code)

    total = 0
    for from_code, to_code, {q}, day in legs:
        if from_code == to_code:
            raise {Rejected}("a leg needs two different {site}s")
        units = max(-(-{q} // {step}), {min_units})
        amount = ({same} if region_of(from_code) == region_of(to_code) else {cross}) * units
        if {a}_band({q}) == {AU}_BANDS[0][0]:
            amount += {extra} * units
        date = datetime.date.fromisoformat(day)
        if (date.month, date.day) in {HOLIDAYS}:
            amount += amount * {AU}_UPLIFT_PCT["holiday"] // 100
        elif date.weekday() >= 5:
            amount += amount * {AU}_UPLIFT_PCT["weekend"] // 100
        total += amount
    return {st}(total, account)
'''.format(**fmt).strip("\n")
        wrong = {
            "fitted_to_examples": naive,
            "minimum_not_per_leg": ref.replace(
                "    name = %s(account)\n    total -= %s(total, %s[name])\n    return max(total, %s[name] * len(legs))"
                % (fmt["ac"], fmt["cp"], N["DISCOUNT"], N["MINIMUM"]),
                "    return %s(total, account) if legs else 0" % fmt["st"]),
            "payout_rounding": ref.replace("%s(" % fmt["cp"], "%s(" % fmt["pp"]),
            "top_band_addition_missing": ref.replace(
                "        if %s_band(%s) == %s_BANDS[0][0]:\n            amount += %d * units\n" % (fmt["a"], q, fmt["AU"], extra), ""),
            "uplift_table_of_other_tariff": ref.replace("%s_UPLIFT_PCT[" % fmt["AU"], "%s_UPLIFT_PCT[" % fmt["BU"]),
            "minimum_before_discount": ref.replace(
                "    total -= %s(total, %s[name])\n    return max(total, %s[name] * len(legs))"
                % (fmt["cp"], N["DISCOUNT"], N["MINIMUM"]),
                "    total = max(total, %s[name] * len(legs))\n    return total - %s(total, %s[name])"
                % (N["MINIMUM"], fmt["cp"], N["DISCOUNT"])),
            "same_site_compared_as_typed": ref.replace("if origin == target:", "if from_code == to_code:"),
            "same_site_checked_on_first_leg_only": ref.replace(
                "    for from_code, to_code, %s, day in legs:" % q,
                "    for index, (from_code, to_code, %s, day) in enumerate(legs):" % q).replace(
                "        if origin == target:", "        if index == 0 and origin == target:"),
        }
        uplift_line = "        amount += %s(amount, %s_UPLIFT_PCT[%s(day)])" % (fmt["cp"], fmt["AU"], fmt["dk"])
        terms_line = "    total -= %s(total, %s[name])" % (fmt["cp"], N["DISCOUNT"])
        by_hand = {      # the reference with one percentage step written out by hand (a whole statement)
            "uplift": lambda stmt: ref.replace(
                uplift_line,
                "        " + stmt.format(a="amount", p="%s_UPLIFT_PCT[%s(day)]" % (fmt["AU"], fmt["dk"]))),
            "discount": lambda stmt: ref.replace(
                terms_line, "    " + stmt.format(a="total", p="%s[name]" % N["DISCOUNT"])),
        }
        def rand_leg(r, plain=False, small=False):
            a = W.rand_site(r, kind="plain" if plain else None)
            if r.random() < 0.4 and any(x[0] <= a <= x[1] for x in P["ranges"]):
                first, last, _ = next(x for x in P["ranges"] if x[0] <= a <= x[1])
                b = r.randrange(first, last + 1)
            else:
                b = W.rand_site(r, kind="plain" if plain else None)
            if b == a:
                b = a + 1 if any(x[0] <= a + 1 <= x[1] for x in P["ranges"]) else a - 1
            qty = r.randrange(1, P["step"] + 1) if small else W.rand_qty(r)
            return [W.render_site(r, a, messy=(not plain) and r.random() < 0.5),
                    W.render_site(r, b, messy=(not plain) and r.random() < 0.5), qty, W.rand_day(r)]

        def rand_args(r, plain=False):
            n = r.choice((1, 1, 2, 2, 3, 4)) if plain else r.choice((0, 1, 1, 2, 2, 3, 3, 4))
            small = r.random() < 0.35
            legs = [rand_leg(r, plain, small) for _ in range(n)]
            if small and not plain and r.random() < 0.5:
                discounted = [pre for pre, name in P["prefixes"] if P["discount"][name]]
                return ([tuple(l) for l in legs], W.rand_account(r, cls=r.choice(discounted)))
            if legs and not plain and r.random() < 0.12:
                leg = r.choice(legs)
                kind = r.choice(("malformed", "unknown", "same", "same"))
                if kind == "malformed":
                    leg[r.randrange(2)] = W.bad_site(r)
                elif kind == "unknown":
                    leg[r.randrange(2)] = W.canon(W.rand_site(r, kind="unknown"))
                else:
                    num = W.rand_site(r, kind="plain")
                    leg[0], leg[1] = W.render_site(r, num, messy=True), W.canon(num)
            return ([tuple(l) for l in legs], W.rand_account(r, messy=(not plain) and r.random() < 0.3))
        signature = "def %s(legs, account):" % fname
        rules = [
            "`legs` is a list of tuples (from %s code, to %s code, quantity, day); `account` is the account code "
            "that pays for the whole run. The %s codes arrive as typed by a clerk. They are brought to canonical "
            "form and checked exactly as the %s code of every existing quote is; a code that an existing quote "
            "would refuse is refused here with the same exception." % (site, site, site, site),
            "A leg whose two %ss are the same %s (after bringing both codes to canonical form) is refused with "
            "the exception that the project uses for requests that break a documented limit." % (site, site),
            "The quantity of a leg is charged in the project's chargeable %ss." % uph,
            "Each chargeable %s of a leg costs %d cents if both %ss belong to the same region and %d cents "
            "otherwise. The region of a %s is the one the project assigns to it." % (uph, same, site, cross, site),
            "A leg whose quantity lies in the highest band of the %s tariff pays %d cents more per chargeable %s."
            % (N["A"], extra, uph),
            "The base amount of a leg is the number of its chargeable %ss times the price per %s of rules 4 "
            "and 5. It is increased by the day-kind uplift of the %s tariff for the leg's day (an ISO date "
            "string): the same percentages, the same notion of day kind, computed once on the whole base amount "
            "of the leg with the project's rounding for charges." % (uph, uph, N["A"]),
            "The price of the run is the sum of the leg amounts after the commercial terms of the account's "
            "class: the class discount is taken off the sum, once, as existing quotes do it; the minimum is "
            "enforced last as usual, but the minimum that applies is the class minimum multiplied by the number "
            "of legs. A run without legs costs 0.",
        ]
        n_examples = 2

    assert uplift_line in ref and terms_line in ref
    # every wrong rounding of the two percentage steps the new function has: its uplift and its discount
    rounding = {}
    for step, sign in (("uplift", "+="), ("discount", "-=")):
        for label, expr, rule in ROUNDINGS:
            if rule != P["rounding"]:
                rounding["%s_%s" % (step, label)] = by_hand[step]("{a} %s %s" % (sign, expr))
        label, stmt = ROUND_THE_WHOLE[step]
        rounding["%s_%s" % (step, label)] = by_hand[step](stmt)
    # a code normaliser written from memory instead of the project's: zeros stripped, range checked
    wrong["four_digit_code_accepted"] = ('''
def _own_{site}_code(raw):
    text = str(raw).strip().upper()
    if not text.startswith({SITE}_PREFIX):
        raise {SiteCodeError}(raw)
    text = text[len({SITE}_PREFIX):]
    if text.startswith("-"):
        text = text[1:]
    if not text.isdigit() or not 1 <= int(text) <= 999:
        raise {SiteCodeError}(raw)
    return "%s-%03d" % ({SITE}_PREFIX, int(text))
'''.format(site=site, SITE=site.upper(), SiteCodeError=N["SiteCodeError"]).strip("\n") + "\n\n\n"
        + ref.replace("%s(" % N["norm"], "_own_%s_code(" % site))
    every = dict(wrong, **rounding)
    for label, code in every.items():
        assert code != ref, "wrong answer %s is identical to the reference" % label
    ok = W.namespace(extra=ref)
    wrong_ns = {label: W.namespace(extra=code) for label, code in every.items()}

    def refusal_reasons(args):
        """How many independent reasons for refusal a call carries (tests use 0 or 1)."""
        n = 0
        for leg in (args[0] if large else [args[:2]]):
            codes = []
            for raw in leg[:2]:
                r = run_call(ok, N["norm"], (raw,))
                codes.append(r[1] if r[0] == "ok" else None)
                n += r[0] != "ok"
            if large and None not in codes and codes[0] == codes[1]:
                n += 1
            n += sum(1 for c in codes if c is not None and run_call(ok, N["region"], (c,))[0] != "ok")
        return n
    crng = random.Random("implcases:%s" % tag)
    pool = [a for a in (rand_args(crng) for _ in range(2600)) if refusal_reasons(a) <= 1][:2200]
    pool_ok = [run_call(ok, fname, a) for a in pool]
    calls = [(fname, a) for a in pool[:170]]

    # Refusals that a random sweep reaches too rarely to rely on: a zero-padded four-digit code
    # ("T-0038": refused, although its number is in service), and - multi-leg task - the offending
    # leg NOT in first place (an answer that checks only the first leg must not pass).
    xrng = random.Random("implrefuse:%s" % tag)

    def valid_args(min_legs=1):
        while True:
            a = rand_args(xrng, plain=True)
            if run_call(ok, fname, a)[0] == "ok" and (not large or len(a[0]) >= min_legs):
                return a
    explicit = []
    if not large:
        for style in range(3):
            a = list(valid_args())
            a[style % 2] = W.padded_site(W.rand_site(xrng, kind="plain"), style)
            explicit.append(tuple(a))
    else:
        plan = [("padded", "first"), ("padded", "last"), ("padded", "middle"), ("same", "last"), ("same", "last"),
                ("same", "middle"), ("same", "middle"), ("malformed", "last"), ("malformed", "middle"),
                ("unknown", "last"), ("unknown", "middle")]
        for j, (kind, where) in enumerate(plan):
            while True:
                legs, acct = valid_args(3 if where == "middle" else 2)
                legs = [list(l) for l in legs]
                i = {"first": 0, "middle": 1, "last": len(legs) - 1}[where]
                if kind == "same":
                    num = W.rand_site(xrng, kind="plain")
                    legs[i][0], legs[i][1] = W.render_site(xrng, num, messy=True), W.canon(num)
                elif kind == "padded":
                    legs[i][xrng.randrange(2)] = W.padded_site(W.rand_site(xrng, kind="plain"), j)
                elif kind == "malformed":
                    legs[i][xrng.randrange(2)] = W.bad_site(xrng)
                else:
                    legs[i][xrng.randrange(2)] = W.canon(W.rand_site(xrng, kind="unknown"))
                a = ([tuple(l) for l in legs], acct)
                if refusal_reasons(a) == 1:
                    explicit.append(a)
                    break
    explicit_ok = [run_call(ok, fname, a) for a in explicit]
    assert all(r[0] == "raises" for r in explicit_ok), explicit_ok
    calls += [(fname, a) for a in explicit]

    must_stay = ("fitted_to_examples", "four_digit_code_accepted", "same_site_checked_on_first_leg_only")
    for label in sorted(wrong):
        sens = [(fname, a) for a, r in zip(pool, pool_ok) if run_call(wrong_ns[label], fname, a) != r]
        told = sum(1 for a, r in zip(explicit, explicit_ok) if run_call(wrong_ns[label], fname, a) != r)
        if len(sens) + told < 4 and label not in must_stay:
            del wrong[label]            # in this world the mistake has (almost) no observable effect
            continue
        assert len(sens) >= 8 or label != "fitted_to_examples", (label, len(sens))
        assert len(sens[:10]) + told >= 3, (label, len(sens), told)
        calls += sens[:10]
    assert len(wrong) >= 4, sorted(wrong)

    # The percentage steps of the new function itself, rounded by hand in each wrong way. A random
    # sweep does not reach every one of them (round() differs from "half a cent up" only on an exact
    # half with an even whole part), so calls are searched for until six tell the answer apart.
    discounted = [pre for pre, name in P["prefixes"] if P["discount"][name]]
    for label in sorted(rounding):
        sens = [(fname, a) for a, r in zip(pool, pool_ok)
                if r[0] == "ok" and run_call(wrong_ns[label], fname, a) != r][:6]
        if len(sens) < 6:
            hrng = random.Random("implhunt:%s:%s:%d" % (tag, label, draw))
            for _ in range(12000):
                a = rand_args(hrng)
                if label.startswith("discount"):
                    a = a[:-1] + (W.rand_account(hrng, cls=hrng.choice(discounted)),)
                r = run_call(ok, fname, a)
                if r[0] == "ok" and run_call(wrong_ns[label], fname, a) != r and (fname, a) not in sens:
                    sens.append((fname, a))
                    if len(sens) == 6:
                        break
        if len(sens) < ROUNDING_MIN:
            raise Redraw("%s differs on %d calls only" % (label, len(sens)))
        calls += sens
    wrong.update(rounding)
    # the conventions themselves: for every misreading of a rule the new function depends on, calls on
    # which a function built on that misreading gives another result
    new_pool = [(fname, a) for a in pool]
    coverage = rule_coverage(W, new_pool, pool_ok, extra=ref)
    relevant = ("region", "day_kind", "units", "charge_pct", "account_class") + (("bandA",) if large else ("settle",))
    weak = []
    for (k, a), sens in sorted(coverage.items()):
        if k in relevant and len(sens) < 3:
            weak.append("%s.%s" % (k, a))       # recorded in the test's meta; rare, and never a core rule
        calls += sens[:6]
    assert len(weak) <= 2 and not any(w.startswith(("region", "day_kind", "units")) for w in weak), weak
    if large:
        calls.append((fname, ([], W.rand_account(crng))))
    # a regression sweep as well: an answer must not break the code base it is added to
    calls += W.regression_calls(random.Random("implreg:%s" % tag), n_flow=12)
    calls = dedupe(calls)
    cases = [(n, a, run_call(ok, n, a)) for n, a in calls]
    n_err = sum(1 for n, a, want in cases if n == fname and want[0] == "raises")
    assert n_err >= 6, n_err
    caught = {label: sum(1 for n, a, want in cases if run_call(wrong_ns[label], n, a) != want)
              for label in sorted(wrong)}
    for label, count in caught.items():
        assert count >= (ROUNDING_MIN if label in rounding else 3), "%s fails %d hidden cases only" % (label, count)
    late = []                     # multi-leg: refusals whose offending leg is not the first one
    if large:
        for n, a, want in cases:
            if n == fname and want[0] == "raises":
                first_bad = next(i for i, leg in enumerate(a[0]) if refusal_reasons(([leg], a[1])))
                if first_bad > 0:
                    late.append(want[1])
        assert (late.count(N["Rejected"]) >= 3 and late.count(N["SiteCodeError"]) >= 3
                and late.count(N["UnknownSiteError"]) >= 2), late
    oracle = Oracle(W)
    terms = {"same": same, "cross": cross, "w": wpct, "h": hpct, "extra": extra}
    by_the_book = (lambda *a: oracle.new_run(terms, *a)) if large else (lambda *a: oracle.new_single(terms, *a))
    differ = oracle.disagreements(cases, fname, by_the_book)
    assert not differ, "task text and reference disagree: %r" % (differ[:2],)
    asserts = make_asserts(cases)

    # visible examples: plain inputs on which the fitted answer agrees with the reference
    erng = random.Random("implex:%s" % tag)
    shown, kinds = [], set()
    for _ in range(4000):
        a = rand_args(erng, plain=True)
        r1, r2 = run_call(ok, fname, a), run_call(wrong_ns["fitted_to_examples"], fname, a)
        if r1[0] != "ok" or r1 != r2:
            continue
        legs = a[0] if large else [a]
        day_kinds = tuple(W.kind_of(l[3]) for l in legs)
        cls = ok[N["account_class"]](a[-1])
        if r1[1] <= P["minimum"][cls] * (len(legs) if large else 1):
            continue
        shape = (len(legs), day_kinds[0] != "regular")
        if shape in kinds or (large and len(shown) == 1 and len(legs) < 2):
            continue
        kinds.add(shape)
        shown.append((a, r1[1]))
        if len(shown) == n_examples:
            break
    assert len(shown) == n_examples, "no visible examples found"

    def show(args):
        return show_call(fname, args)
    footer = (
        "TASK: add a new quote function\n\n"
        "%s is going to offer %s. Write the quote function for it:\n\n"
        "    %s\n\n"
        "It returns the price in cents as an int. The business rules follow. Wherever a rule refers to something "
        "the project already defines, your function must behave exactly as the existing code base does:\n\n%s\n\n"
        "No test combines two different reasons for refusing a request.\n\n"
        "Examples (they do not exercise every rule):\n\n%s\n\n"
        "Reply with one fenced ```python block that contains the complete definition of %s (helper functions of "
        "your own may be defined in the same block). Your code is appended to the listing above, so every name "
        "of the project can be used directly; do not import project modules. A short explanation outside the "
        "block is welcome but not required.\n"
        % (S["project"], S["flows"]["D"]["offer"], signature,
           "\n".join("%d. %s" % (i + 1, r) for i, r in enumerate(rules)),
           "\n".join("    %s == %d" % (show(a), v) for a, v in shown), fname))
    spread = [M["codes"], M["calendar"], M["money"], M["terms"]] + ([M["tariffA"]] if large else [])
    layout = Layout(W, tag, spec, footer, spread)
    mentioned = layout.footer_names()
    assert not mentioned, "the task text names code-base identifiers: %s" % mentioned
    assert fname not in layout.names

    ok_ref, why = check_inproc(layout.listing, ref, asserts)
    assert ok_ref, "reference fails: %s" % why
    ok_alt, why = check_inproc(layout.listing, ref_alt, asserts)      # the same rules, written another way
    assert ok_alt, "%s: a second correct rendering fails the hidden cases: %s" % (spec["id"], why)
    for label, code in wrong.items():
        passed, _ = check_inproc(layout.listing, code, asserts)
        assert not passed, "%s: wrong answer %s passes the hidden cases" % (spec["id"], label)
    ns = {}
    exec(compile(layout.listing + "\n\n" + wrong["fitted_to_examples"], "<fitted>", "exec"), ns)
    for a, v in shown:
        assert ns[fname](*a) == v

    notes = ("New function: %s\nConventions it has to take from the code base (module): canonical %s codes and "
             "their exceptions (%s), regions incl. regional exceptions (%s, %s, %s), chargeable units (%s), "
             "service calendar (%s, %s), charge rounding (%s, %s), account terms (%s, %s, %s)%s\n"
             "Hidden cases: %d (%d expect a refusal%s)\n"
             "Charges are rounded in this code base: %s\n"
             "Hidden cases failed by each wrong answer in ref/wrong:\n%s\n"
             % (fname, site, M["codes"], M["register"], M["exceptions"], M["region_logic"], M["unit_policy"],
                M["calendar"], M["day_logic"], M["money"], M["pct_logic"], M["classes"], M["terms"],
                M["account_logic"],
                (", bands and uplift of the %s tariff (%s, %s)" % (N["A"], M["bands"], M["tariffA"])) if large else "",
                len(cases), n_err, (", %d of them with the offending leg not in first place" % len(late)) if large else "",
                {"half_up": "to the nearest cent, half a cent up", "ceil": "any fraction of a cent up"}[P["rounding"]],
                "\n".join("  %-40s %d" % (label, count) for label, count in caught.items())))
    test = python_test(spec, layout, asserts, {
        "skin": skin_key, "world_seed": tag, "new_function": fname, "hidden_cases": len(cases),
        "rules_with_little_effect_here": weak,
        "charge_rounding": P["rounding"], "price_draw": draw,
        "prices": {k: v for k, v in terms.items() if large or k != "extra"},
        "rounding_answers": sorted(rounding), "hidden_cases_failed_by": caught,
        "refusals_with_a_later_leg": len(late),
        "refusal_cases": n_err, "visible_examples": [show(a) for a, _ in shown], "mentions": mentioned})
    return {"test": test, "ref": ref + "\n", "ref_alt": ref_alt + "\n", "ref_ext": "py", "notes": notes,
            "wrong": {k: v + "\n" for k, v in wrong.items()}}


BUILDERS = {"trace": build_trace, "fix": build_fix, "implement": build_implement}


def assign_skins(seed, n):
    order = list(SKIN_ORDER)
    random.Random("skins:%s" % (seed,)).shuffle(order)
    return [order[i % len(order)] for i in range(n)]
