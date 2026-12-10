"""c18 - data structure (hard): union-find where groups carry bans that are inherited on merge.

Needs per-group foe sets that are kept pointing at current representatives, merged small into
large. The scale case punishes scanning the ban list per link, scanning a group's foes per link,
and merging in a fixed direction. That part is the same in every instance.

What the seed decides - every item reaches the prompt, and all but the names change what a correct
function has to do:
  names        the function and the three operation words
  tuple        an operation is (kind, a, b), (a, b, kind) or (a, kind, b)
  numbering    people are numbered 0 .. n-1 or 1 .. n
  link result  a link of two people who are already in one group gives True, or False
  ban result   a ban between two groups that are banned from each other already is recorded again
               (True), or is redundant (False, nothing recorded)
  last element the list of results ends there, or is followed by the number of groups that are
               left, or by the number of bans that were recorded
  example      the same ten operations with the five people renamed by a seeded permutation

The hidden cases are written with the plain words same / ban / link and people 0 .. n-1 and are
translated into the instance's own form (written()). build() asserts for every seed that the
reference agrees with the definition-level answer on every case, that each wrong answer that is
not merely slow gets a small case wrong, and that the slow ones and the accepted alternative get
all of them right.
"""
from lib import harness as H

REF = '''\
def <<FN>>(n, ops):
    parent = list(range(n<<SIZE>>))
    foes = [None] * (n<<SIZE>>)       # representative -> set of representatives it must never join

    def find(x):
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    out = []
    for <<UNPACK>> in ops:
        ra, rb = find(a), find(b)
        if op == "<<SAME>>":
            out.append(ra == rb)
        elif op == "<<BAN>>":
            if ra == rb:
                out.append(<<VOID>>)
<<REDUNDANT>>            else:
                if foes[ra] is None:
                    foes[ra] = set()
                if foes[rb] is None:
                    foes[rb] = set()
                foes[ra].add(rb)
                foes[rb].add(ra)
                out.append(True)
        else:
            if ra == rb:
                out.append(<<LINK_SAME>>)
            elif foes[ra] is not None and rb in foes[ra]:
                out.append(False)
            else:
                fa = foes[ra] if foes[ra] is not None else set()
                fb = foes[rb] if foes[rb] is not None else set()
<<SMALLER>>                parent[rb] = ra
                for f in fb:                      # everyone who banned rb now bans ra
                    foes[f].discard(rb)
                    foes[f].add(ra)
                    fa.add(f)
                foes[ra] = fa if fa else None
                foes[rb] = None
                out.append(True)
<<RETURN>>
'''
REDUNDANT = '''\
            elif foes[ra] is not None and rb in foes[ra]:
                out.append(False)                 # the two groups are banned from each other already
'''
SMALLER = '''\
                if len(fa) < len(fb):             # move the smaller foe set
                    ra, rb, fa, fb = rb, ra, fb, fa
'''

# straight from the definition: relabel groups, scan every recorded ban on each link
NAIVE = '''\
def <<FN>>(n, ops):
    group = list(range(n<<SIZE>>))
    bans = []
    out = []
    for <<UNPACK>> in ops:
        ga, gb = group[a], group[b]
        if op == "<<SAME>>":
            out.append(ga == gb)
        elif op == "<<BAN>>":
            if ga == gb:
                out.append(False)
<<REDUNDANT>>            else:
                bans.append((a, b))
                out.append(True)
        else:
            if ga == gb:
                out.append(<<LINK_SAME>>)
            elif any({group[x], group[y]} == {ga, gb} for x, y in bans):
                out.append(False)
            else:
                for i in range(n<<SIZE>>):
                    if group[i] == gb:
                        group[i] = ga
                out.append(True)
<<RETURN>>
'''
NAIVE_REDUNDANT = '''\
            elif any({group[x], group[y]} == {ga, gb} for x, y in bans):
                out.append(False)
'''

# bans remembered for the two people only: not inherited by their groups
W_PAIR_ONLY = '''\
def <<FN>>(n, ops):
    parent = list(range(n<<SIZE>>))
    banned = set()

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    out = []
    for <<UNPACK>> in ops:
        ra, rb = find(a), find(b)
        if op == "<<SAME>>":
            out.append(ra == rb)
        elif op == "<<BAN>>":
            if ra == rb:
                out.append(False)
<<REDUNDANT>>            else:
                banned.add((a, b))
                banned.add((b, a))
                out.append(True)
        else:
            if ra == rb:
                out.append(<<LINK_SAME>>)
            elif (a, b) in banned:
                out.append(False)
            else:
                parent[rb] = ra
                out.append(True)
<<RETURN>>
'''
PAIR_REDUNDANT = '''\
            elif (a, b) in banned:
                out.append(False)
'''

# foe sets are united on merge, but the sets of third parties keep pointing at the old representative
W_STALE = '''\
def <<FN>>(n, ops):
    parent = list(range(n<<SIZE>>))
    foes = [set() for _ in range(n<<SIZE>>)]

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    out = []
    for <<UNPACK>> in ops:
        ra, rb = find(a), find(b)
        if op == "<<SAME>>":
            out.append(ra == rb)
        elif op == "<<BAN>>":
            if ra == rb:
                out.append(False)
<<REDUNDANT>>            else:
                foes[ra].add(rb)
                foes[rb].add(ra)
                out.append(True)
        else:
            if ra == rb:
                out.append(<<LINK_SAME>>)
            elif rb in foes[ra] or ra in foes[rb]:
                out.append(False)
            else:
                if len(foes[ra]) < len(foes[rb]):
                    ra, rb = rb, ra
                parent[rb] = ra
                foes[ra] |= foes[rb]
                out.append(True)
<<RETURN>>
'''
STALE_REDUNDANT = '''\
            elif rb in foes[ra] or ra in foes[rb]:
                out.append(False)
'''

# ---- another CORRECT answer (accept/) ----------------------------------------------------------
# Foe sets hold PEOPLE and are resolved with find() when two groups are checked: the smaller of the
# two sets is scanned, sets are united small-to-large, groups by size. No reciprocal bookkeeping.
ALT_LAZY_MEMBERS = '''\
def <<FN>>(n, ops):
    parent = list(range(n<<SIZE>>))
    size = [1] * (n<<SIZE>>)
    foes = {}                  # representative -> set of people banned against that group

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def banned(ra, rb):        # does a recorded ban stand between these two groups?
        fa, fb = foes.get(ra, ()), foes.get(rb, ())
        if len(fa) <= len(fb):
            return any(find(x) == rb for x in fa)
        return any(find(x) == ra for x in fb)

    out = []
    for <<UNPACK_KIND>> in ops:
        ra, rb = find(a), find(b)
        if kind == "<<SAME>>":
            out.append(ra == rb)
        elif kind == "<<BAN>>":
            if ra == rb<<LAZY_REDUNDANT>>:
                out.append(False)
            else:
                foes.setdefault(ra, set()).add(b)
                foes.setdefault(rb, set()).add(a)
                out.append(True)
        elif ra == rb:
            out.append(<<LINK_SAME>>)
        elif banned(ra, rb):
            out.append(False)
        else:
            if size[ra] < size[rb]:
                ra, rb = rb, ra
            parent[rb] = ra
            size[ra] += size[rb]
            fa, fb = foes.pop(ra, None), foes.pop(rb, None)
            if fa is None or (fb is not None and len(fa) < len(fb)):
                fa, fb = fb, fa
            if fb:
                fa |= fb
            if fa:
                foes[ra] = fa
            out.append(True)
<<RETURN>>
'''

SCALE = '''\
def _T_scale_ops():
    nxt = _T_lcg(<<SEED>>).__next__
    n, B = 300000, 90000

    def op(kind, a, b):                                             # this instance's form of an operation
        return <<TUPLE>>
    ops = [op("<<BAN>>", 0, i) for i in range(1, B + 1)]             # the first person collects B bans
    for i in range(B + 1, 2 * B + 1):                               # B newcomers join that person, both argument orders
        ops.append(op("<<LINK>>", i, 0) if i % 2 else op("<<LINK>>", 0, i))
    for i in range(1, B + 1, 3):                                    # banned people try to get in
        ops.append(op("<<LINK>>", i, B + 1 + nxt() % B))
        ops.append(op("<<SAME>>", i, 0))
    lo = 2 * B + 1
    for _ in range(120000):                                         # ordinary traffic among the rest
        a, b, r = lo + nxt() % (n - lo), lo + nxt() % (n - lo), nxt() % 10
        ops.append(op("<<BAN>>" if r < 3 else "<<LINK>>" if r < 8 else "<<SAME>>", a, b))
    return n, ops
_T_n, _T_ops = _T_scale_ops()
'''

# tuple form -> (how a program unpacks it, with %s for the name of the kind; how the prompt shows it)
LAYOUTS = {"kind_first": ("%s, a, b", "(kind, a, b)"), "kind_last": ("a, b, %s", "(a, b, kind)"),
           "kind_middle": ("a, %s, b", "(a, kind, b)")}
FUNCTIONS = ["process", "run_ops", "apply_ops", "replay"]
WORDS = [("same", "ban", "link"), ("together", "forbid", "merge"), ("check", "deny", "join"), ("ask", "veto", "unite")]


def build(rng):
    name = rng.choice(FUNCTIONS)
    same_w, ban_w, link_w = rng.choice(WORDS)
    layout = rng.choice(sorted(LAYOUTS))
    base = rng.choice([0, 1])
    link_same = rng.random() < 0.5
    redundant = rng.random() < 0.5              # a ban between groups that are banned already: False, nothing recorded
    final = rng.choice(["none", "groups", "bans"])     # one more element after the results: nothing / groups left / bans recorded
    plus = " + 1" if base else ""
    word = {"same": same_w, "ban": ban_w, "link": link_w}
    unpack, tuple_shown = LAYOUTS[layout]

    def program(template, size=plus, link_same_=link_same, redundant_=redundant, void="False", smaller=SMALLER, final_=final):
        extra = {REF: REDUNDANT, NAIVE: NAIVE_REDUNDANT, W_PAIR_ONLY: PAIR_REDUNDANT, W_STALE: STALE_REDUNDANT}.get(template, "")
        var = "kind" if template is ALT_LAZY_MEMBERS else "op"
        if final_ == "groups" and template is NAIVE:
            ret = "    return out + [len(set(group%s))]" % ("[1:]" if base else "")
        elif final_ == "groups":
            ret = "    return out + [len({find(x) for x in %s})]" % ("range(1, n + 1)" if base else "range(n)")
        elif final_ == "bans":                  # the bans that were recorded: the ban operations that gave True
            ret = ('    return out + [sum(1 for (%s), result in zip(ops, out) if %s == "%s" and result)]'
                   % (unpack % var, var, ban_w))
        elif final_ == "every ban":             # a wrong count: void and redundant bans included
            ret = '    return out + [sum(1 for %s in ops if %s == "%s")]' % (unpack % var, var, ban_w)
        else:
            ret = "    return out"
        return H.fill(template, FN=name, SIZE=size, UNPACK=unpack % "op", UNPACK_KIND=unpack % "kind", SAME=same_w, BAN=ban_w,
                      LINK=link_w, VOID=void, LINK_SAME=link_same_, REDUNDANT=extra if redundant_ else "", SMALLER=smaller,
                      LAZY_REDUNDANT=" or banned(ra, rb)" if redundant_ else "", RETURN=ret)

    def one(kind, a, b):
        return {"kind_first": (kind, a, b), "kind_last": (a, b, kind), "kind_middle": (a, kind, b)}[layout]

    def written(ops):
        """Operations given as (plain word, a, b) with people from 0, in this instance's form."""
        return [one(word[k], a + base, b + base) for k, a, b in ops]

    ref = program(REF)
    naive = program(NAIVE)
    fn = H.exec_source(ref)[name]
    brute = H.exec_source(naive)[name]
    plain = H.exec_source(program(REF, link_same_=True))[name]      # here a link that gives False is a BLOCKED link

    cases = []

    def add(label, n, ops):
        ops = written(ops)
        want = fn(n, list(ops))
        assert want == brute(n, list(ops)), label
        cases.append({"label": label, "args": (n, ops), "want": want})

    add("no operations", 3, [])
    add("link and query", 4, [("same", 0, 1), ("link", 0, 1), ("same", 0, 1), ("same", 1, 2), ("link", 1, 0)])
    add("same person", 2, [("same", 1, 1), ("link", 1, 1), ("ban", 1, 1)])
    add("direct ban blocks a link, both orders", 3, [("ban", 0, 1), ("link", 0, 1), ("link", 1, 0), ("same", 0, 1)])
    add("ban inside one group is void", 3, [("link", 0, 1), ("ban", 0, 1), ("ban", 1, 0), ("link", 0, 1), ("same", 0, 1)])
    add("ban is inherited by the groups", 5,
        [("ban", 0, 1), ("link", 0, 2), ("link", 1, 3), ("link", 2, 3), ("link", 3, 2), ("same", 2, 3), ("link", 4, 2), ("link", 4, 3)])
    add("ban recorded before the groups grew", 6,
        [("ban", 0, 5), ("link", 1, 0), ("link", 2, 1), ("link", 4, 5), ("link", 3, 4), ("link", 2, 3), ("same", 0, 5), ("link", 2, 1)])
    add("the same ban again, both orders", 3, [("ban", 0, 1), ("ban", 1, 0), ("ban", 0, 1), ("link", 0, 1)])
    add("a ban between two groups that are banned through other members", 6,
        [("ban", 0, 1), ("link", 0, 2), ("link", 1, 3), ("ban", 2, 3), ("ban", 3, 0), ("ban", 4, 2), ("ban", 0, 4), ("link", 4, 5),
         ("ban", 5, 2), ("link", 5, 0)])
    add("both sides merged away from the banned pair", 6,
        [("ban", 0, 1), ("link", 2, 0), ("link", 3, 1), ("link", 4, 2), ("link", 5, 3), ("link", 4, 5), ("link", 5, 4), ("same", 4, 5)])
    add("three groups, bans between two pairs", 6,
        [("ban", 0, 2), ("ban", 2, 4), ("link", 0, 4), ("link", 4, 2), ("link", 0, 2), ("link", 1, 2), ("link", 1, 0), ("link", 3, 5),
         ("link", 5, 1), ("same", 3, 2)])
    add("the last person takes part", 4, [("link", 3, 0), ("ban", 3, 1), ("link", 0, 1), ("same", 3, 0), ("link", 2, 3), ("link", 3, 2)])
    # the people named in a ban stop being their group's representative, on BOTH sides, whatever the
    # merge heuristic (argument order, member count, number of bans): the ban must still hold
    for k in range(6):
        o = [rng.random() < 0.5 for _ in range(6)]
        lk = lambda flip, a, b: ("link", b, a) if flip else ("link", a, b)
        ops = [("ban", 0, 1), ("ban", 2, 10), ("ban", 2, 11), ("ban", 3, 12), ("ban", 3, 13), ("ban", 14, 6), ("ban", 15, 7),
               ("link", 4, 5), ("link", 6, 7), ("link", 7, 8), ("link", 14, 15),
               lk(o[0], 2, 0), lk(o[1], 4, 0), lk(o[2], 3, 1), lk(o[3], 6, 1),
               lk(o[4], 5, 8), lk(not o[4], 5, 8), ("same", 4, 7), lk(o[5], 2, 3), ("link", 0, 1), ("link", 1, 0),
               lk(o[0], 14, 2), lk(o[1], 15, 5), ("same", 14, 6), lk(o[2], 10, 12), lk(o[3], 10, 4), ("same", 10, 2), ("same", 12, 3)]
        add("ban survives merges that replace both representatives (%d)" % (k + 1), 16, ops)
    n_false_links = 0
    for i in range(40):
        n = rng.randint(3, 12)
        ops = []
        for _ in range(rng.randint(8, 60)):
            r = rng.random()
            ops.append(("ban" if r < 0.25 else "link" if r < 0.75 else "same", rng.randrange(n), rng.randrange(n)))
        add("random %d" % (i + 1), n, ops)
        n_false_links += sum(1 for o, w in zip(ops, plain(n, written(ops))) if o[0] == "link" and not w)
    assert n_false_links > 60

    tuple_expr = "(%s)" % ", ".join(one("kind", "a" + plus, "b" + plus))
    setup =H.fill(SCALE, SEED=rng.randrange(1, 10 ** 9), TUPLE=tuple_expr, SAME=same_w, BAN=ban_w, LINK=link_w)
    ns = H.run_scale_setup(setup)
    big = fn(ns["_T_n"], ns["_T_ops"])
    # B = 90,000 (60,000 in the first release): an answer that merges in a fixed direction with
    # C-speed set unions needed 20 s there, 2.0x the limit - too close to call on a faster host. Its
    # cost grows with B * B, that of the near-linear answers with B.
    scale = H.scale_block("scale case (%d people, %d operations)" % (ns["_T_n"], len(ns["_T_ops"])), setup,
                          "%s(_T_n, _T_ops)" % name, "_T_digest(_T_got) == %d" % H.digest(big))

    perm = list(range(5))
    rng.shuffle(perm)
    ex = written([(k, perm[a], perm[b]) for k, a, b in
                  [("ban", 0, 1), ("link", 0, 2), ("link", 2, 1), ("link", 1, 3), ("link", 3, 0), ("same", 1, 3), ("ban", 1, 3),
                   ("link", 2, 0), ("ban", 3, 2), ("link", 4, 0)]])
    ex_want = fn(5, list(ex))
    ex_last = {"none": [], "groups": [2], "bans": [1 if redundant else 2]}[final]
    assert ex_want == brute(5, list(ex))
    assert ex_want == [True, True, False, True, False, True, False, link_same, not redundant, True] + ex_last

    def shown(kind):
        return "(%s)" % ", ".join(one('"%s"' % word[kind], "a", "b"))
    returns = {
        "none": "Return the list of results, one per operation, in order.",
        "groups": "Return the list of results, one per operation, in order, followed by ONE more element: the number of "
                  "groups that exist after the last operation (an integer; a person who is alone is a group).",
        "bans": "Return the list of results, one per operation, in order, followed by ONE more element: the number of "
                "bans that were recorded (an integer: the number of ban operations whose result is `True`).",
    }[final]
    if redundant:
        ban_rule = ("Otherwise, if the two groups are banned from each other already - some recorded ban `(x, y)` has `x` "
                    "in one of them and `y` in the other - the new ban is redundant: nothing is recorded and the result "
                    "is `False`. Otherwise the ban `(a, b)` is recorded and the result is `True`.")
    else:
        ban_rule = ("Otherwise the ban `(a, b)` is recorded and the result is `True` (also if the two groups were banned "
                    "from each other before).")
    if link_same:
        link_rule = "if `a` and `b` are already in the same group nothing changes and the result is `True`."
    else:
        link_rule = ("if `a` and `b` are already in the same group nothing changes and the result is `False`: a link "
                     "results in `True` only when it merges two groups.")
    # The performance paragraph named "all bans of a group for a single operation" among what is too slow
    # until 2026-12-09. The reference answer does that on a merge, for the group with the smaller set, and
    # is near-linear in total (audit of the pilot). The paragraph now says "on every operation" and that
    # the total is what is required. Rules, hidden cases and reference answer are as before.
    prompt = (
        "Write a Python function `%s(n, ops)` that maintains groups of people under merge requests "
        "and bans.\n\n"
        "There are `n` people numbered `%s`; initially everyone is alone in their own group. `ops` "
        "is a list of `%s` tuples processed in order: `a` and `b` are people, possibly the same "
        "person, and `kind` is one of the strings `\"%s\"`, `\"%s\"` and `\"%s\"`. Each operation produces a boolean:\n"
        "- `%s` (a question): `True` if `a` and `b` are currently in the same group, `False` otherwise.\n"
        "- `%s` (a ban): if `a` and `b` are already in the same group, the ban is void: nothing is "
        "recorded and the result is `False`. %s\n"
        "- `%s` (a link): %s Otherwise "
        "the two groups are merged into one - unless the link is BLOCKED, in which case nothing changes "
        "and the result is `False`. A link is blocked if some recorded ban `(x, y)` has `x` in one of the "
        "two groups and `y` in the other. A successful merge results in `True`.\n\n"
        "Note what this implies: a ban is inherited. Once `(x, y)` is recorded, the group containing `x` "
        "and the group containing `y` can never be merged, however much each of them grows.\n\n"
        "%s\n\n"
        "Example: `%s(5, %r)` returns `%r`.\n\n"
        "Performance: `n` can be 300,000 with 400,000 operations, including one group that is banned "
        "against tens of thousands of others while tens of thousands of people join it. The total running "
        "time must be near-linear (O((n + m) log n) or similar): examining all recorded bans, all members "
        "of a group, or all bans of a group on every operation is too slow. What is required is that the "
        "work of all operations together is near-linear; a single operation may take longer than the "
        "others. This is tested.\n\n"
        % (name, "1 .. n" if base else "0 .. n-1", tuple_shown, same_w, ban_w, link_w,
           shown("same"), shown("ban"), ban_rule, shown("link"), link_rule, returns, name, ex, ex_want)
    ) + H.footer_python("`%s`" % name)

    asserts = H.py_prelude() + H.cases_block(name, cases) + scale
    wrong = [
        {"label": "ban_not_inherited", "why": "a ban is checked for the two named people only, not for their groups",
         "text": program(W_PAIR_ONLY)},
        {"label": "stale_foe_sets", "why": "foe sets united on merge but other groups keep pointing at the old representative",
         "text": program(W_STALE)},
        {"label": "link_same_group_%s" % str(not link_same).lower(),
         "why": "link of two people already in one group reported as %s" % (not link_same),
         "text": program(REF, link_same_=not link_same)},
        {"label": "void_ban_true", "why": "a ban inside one group reported as recorded", "text": program(REF, void="True")},
        {"label": "repeated_ban_%s" % str(redundant).lower(),
         "why": ("a ban between two groups that are banned from each other already is reported as recorded" if redundant
                 else "a ban between two groups that are banned from each other already is reported as False"),
         "text": program(REF, redundant_=not redundant)},
        {"label": "scan_all_bans", "why": "correct but scans every recorded ban (and relabels the group) per link",
         "text": naive, "expect": "TimeLimit"},
        {"label": "fixed_merge_direction", "why": "correct but always moves the second group's foe set: quadratic on the scale case",
         "text": program(REF, smaller=""), "expect": "TimeLimit"},
    ]
    if base:
        wrong.insert(5, {"label": "people_numbered_from_zero", "why": "tables sized for people 0 .. n-1: person n does not fit",
                         "text": program(REF, size="")})
    if final != "none":
        wrong.insert(5, {"label": "last_element_missing", "why": "returns the results only, without the count that has to follow them",
                         "text": program(REF, final_="none")})
    if final == "bans":
        wrong.insert(5, {"label": "counts_every_ban", "why": "the last element counts every ban operation, void and redundant ones included",
                         "text": program(REF, final_="every ban")})
    for w in wrong:                 # the two slow answers are CORRECT on every small case: only the time limit stops them
        caught = H.failed_cases(w["text"], name, cases)
        assert w["text"] != ref and bool(caught) == (w.get("expect") != "TimeLimit"), (w["label"], caught)
    alt = program(ALT_LAZY_MEMBERS)
    assert not H.failed_cases(alt, name, cases) and H.exec_source(alt)[name](ns["_T_n"], ns["_T_ops"]) == big
    return {"title": "Groups with inherited bans (union-find with foe sets)", "group": "algorithmic",
            "category": "data-structure", "difficulty": 5,
            "measures": "union-find extended with per-group constraint sets, keeping reciprocal references current, small-to-large merging, the stated result of every operation, near-linear total time",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_rules": {"tuple": layout, "first_number": base, "link_inside_group": link_same, "repeated_ban_redundant": redundant, "last_element": final},
            "accept": [
                {"label": "lazy_member_sets", "why": "foe sets of people resolved through find() when two groups are checked, smaller set scanned, sets united small-to-large",
                 "text": alt},
            ]}
