"""c07 - simulation: walkers on a grid, every decision taken from the state at the START of a step."""
from lib import harness as H

REF = '''\
DIRS = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}
TURN = <<TURN>>
PRIORITY = "<<PRIO>>"          # among walkers that want the same cell, the earliest facing wins


def simulate(grid, steps):
    g = [list(row) for row in grid]
    rows = len(g)
    cols = len(g[0]) if rows else 0
    for _ in range(steps):
        turns, claims = [], {}
        for r in range(rows):
            for c in range(cols):
                ch = g[r][c]
                if ch not in DIRS:
                    continue
                tr, tc = r + DIRS[ch][0], c + DIRS[ch][1]
                if not (0 <= tr < rows and 0 <= tc < cols) or g[tr][tc] == "#":
                    turns.append((r, c, TURN[ch]))
                elif g[tr][tc] == ".":
                    claims.setdefault((tr, tc), []).append((r, c, ch))
        for r, c, ch in turns:
            g[r][c] = ch
        for (tr, tc), who in claims.items():
            r, c, ch = min(who, key=lambda w: PRIORITY.index(w[2]))
            g[r][c] = "."
            g[tr][tc] = ch
    return ["".join(row) for row in g]
'''

# updates the grid in place while scanning: later walkers see earlier moves, moved walkers move again
W_INPLACE = '''\
DIRS = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}
TURN = <<TURN>>


def simulate(grid, steps):
    g = [list(row) for row in grid]
    rows = len(g)
    cols = len(g[0]) if rows else 0
    for _ in range(steps):
        for r in range(rows):
            for c in range(cols):
                ch = g[r][c]
                if ch not in DIRS:
                    continue
                tr, tc = r + DIRS[ch][0], c + DIRS[ch][1]
                if not (0 <= tr < rows and 0 <= tc < cols) or g[tr][tc] == "#":
                    g[r][c] = TURN[ch]
                elif g[tr][tc] == ".":
                    g[r][c] = "."
                    g[tr][tc] = ch
    return ["".join(row) for row in g]
'''

# in place, but each walker acts once per step (still sees the moves of earlier walkers)
W_INPLACE_ONCE = '''\
DIRS = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}
TURN = <<TURN>>


def simulate(grid, steps):
    g = [list(row) for row in grid]
    rows = len(g)
    cols = len(g[0]) if rows else 0
    for _ in range(steps):
        walkers = [(r, c) for r in range(rows) for c in range(cols) if g[r][c] in DIRS]
        for r, c in walkers:
            ch = g[r][c]
            tr, tc = r + DIRS[ch][0], c + DIRS[ch][1]
            if not (0 <= tr < rows and 0 <= tc < cols) or g[tr][tc] == "#":
                g[r][c] = TURN[ch]
            elif g[tr][tc] == ".":
                g[r][c] = "."
                g[tr][tc] = ch
    return ["".join(row) for row in g]
'''


# (label, grid): the six pairs of facings, each as two walkers that claim one free cell in the first step
PAIR_CONFLICTS = (
    ("> against <", [">.<"]),
    ("v against >", [".v", ">."]),
    ("> against ^", [">.", ".^"]),
    ("v against <", ["v.", ".<"]),
    ("< against ^", [".<", "^."]),
    ("v against ^", ["v", ".", "^"]),
)


def swapped(prio, i):
    """The priority order `prio` with the facings at places i and i + 1 exchanged."""
    p = list(prio)
    p[i], p[i + 1] = p[i + 1], p[i]
    return "".join(p)


def build(rng):
    clockwise = rng.random() < 0.5
    order = "^>v<"
    turn = {order[i]: order[(i + (1 if clockwise else -1)) % 4] for i in range(4)}
    prio = "".join(rng.sample(order, 4))
    ref = H.fill(REF, TURN=repr(turn), PRIO=prio)
    fn = H.exec_source(ref)["simulate"]

    cases = []

    def add(label, grid, steps):
        cases.append({"label": label, "args": (grid, steps), "want": fn(list(grid), steps)})

    add("empty grid", [], 3)
    add("zero steps", [">.#", "..v"], 0)
    add("free walk", [">....", ".....", "....<"], 3)
    add("wall ahead: turn, then walk", [">#...", ".....", "....."], 3)
    add("border ahead: turn", ["..^..", ".....", "v...."], 2)
    add("blocked by a waiting walker: no turn", [">>#..", "....."], 1)
    add("blocked by a walker that moves away: still waits this step", [">>...", "....."], 1)
    add("column of followers", [">>>>....."], 3)
    add("two walkers want one cell", [">.<", "..."], 1)
    # One conflict of exactly two walkers for EVERY pair of facings, one step each. The priority order is
    # a seeded rule (24 orders); two orders differ in the relative order of at least one pair, so with all
    # six pairs decided by a fixed case no instance is passed by an answer that has another order. Until
    # 2026-12-09 the fixed cases held `>` against `<` and the two crowds below, and every other pair was
    # left to the random grids: on 45 of 2000 seeds (910000 + 7919*k) an answer with a wrong priority order
    # passed the instance, and on 2 of them the reference answer of the PUBLIC instance did.
    for label, grid in PAIR_CONFLICTS:
        add("two walkers want one cell: %s" % label, grid, 1)
    add("three walkers want one cell", [".v.", ">.<", "..."], 1)
    add("four walkers want one cell", [".v.", ">.<", ".^."], 1)
    add("four walkers, two steps", ["..v..", ".....", ">...<", ".....", "..^.."], 2)
    add("head-on neighbours never swap", ["><", ".."], 2)
    add("moved walker must not move twice in one step", ["v....", ".....", ".....", "....."], 1)
    add("walker moving right must not move twice", [">....."], 1)
    add("walker enters a cell vacated in the same step only next step", [".>>..", "....."], 2)
    add("ring around a block", [">.v", ".#.", "^.<"], 5)
    add("corridor with walls", ["#####", "#>.<#", "#####"], 4)
    # The fixed cases above decide the priority order by themselves, whatever the random grids below hold:
    # every other order has two neighbours of this one the wrong way round, so it is enough that each of
    # the three orders with two neighbours exchanged fails a fixed case. Checked for every instance built.
    for i in range(3):
        other = H.exec_source(H.fill(REF, TURN=repr(turn), PRIO=swapped(prio, i)))["simulate"]
        assert any(other(list(c["args"][0]), c["args"][1]) != c["want"] for c in cases), \
            "c07: no fixed hidden case tells the priority order %s from %s" % (prio, swapped(prio, i))
    for i in range(22):
        rows, cols = rng.randint(2, 8), rng.randint(2, 9)
        grid = ["".join(rng.choice("....." + "#" + "^>v<<>v^"[:rng.choice([4, 8])]) for _ in range(cols)) for _ in range(rows)]
        add("random %d" % (i + 1), grid, rng.randint(1, 12))

    ex = ["..v..", ">.<..", ".#^..", "....."]
    ex1, ex2 = fn(ex, 1), fn(ex, 2)
    prompt = (
        "Write a Python function `simulate(grid, steps)` that advances a crowd of walkers on a "
        "rectangular grid.\n\n"
        "`grid` is a list of equal-length strings (possibly an empty list). Each character is `.` (free "
        "cell), `#` (wall) or a walker facing up `^`, right `>`, down `v` or left `<`. Return the grid, in "
        "the same format, after `steps` steps (`steps >= 0`).\n\n"
        "One step. Every walker decides what to do by looking at the grid AS IT IS AT THE START OF THE "
        "STEP; then all decisions are applied at once. A walker's *target* is the neighbouring cell it "
        "faces.\n"
        "1. If the target is outside the grid or is a wall, the walker stays where it is and turns 90 "
        "degrees %s (%s).\n"
        "2. Otherwise, if the target holds a walker at the start of the step, the walker waits: it does "
        "not move and does not turn - even if that other walker leaves the cell during this step.\n"
        "3. Otherwise the target is free and the walker claims it. If it is the only walker claiming that "
        "cell, it moves there, keeping its facing. If several walkers claim the same cell, exactly one "
        "of them moves: the one whose facing comes first in the order `%s`; the others wait as in rule 2.\n\n"
        "Example with `grid = %r`: after 1 step the result is `%r`, after 2 steps `%r`.\n\n"
        % ("clockwise" if clockwise else "counter-clockwise",
           " -> ".join((order if clockwise else order[::-1] + order[-1])[:4]) + " -> " + (order[0] if clockwise else order[-1]),
           " ".join(prio), ex, ex1, ex2)
    ) + H.footer_python("`simulate`")

    asserts = H.py_prelude() + H.cases_block("simulate", cases)
    other_turn = {k: {v2: k2 for k2, v2 in turn.items()}[k] for k in turn}
    wrong = [
        {"label": "in_place", "why": "grid updated in place while scanning (walkers see earlier moves, move twice)",
         "text": H.fill(W_INPLACE, TURN=repr(turn))},
        {"label": "in_place_once", "why": "walkers processed one after another on the live grid",
         "text": H.fill(W_INPLACE_ONCE, TURN=repr(turn))},
        {"label": "turn_direction", "why": "turns the other way at a wall",
         "text": H.fill(REF, TURN=repr(other_turn), PRIO=prio)},
        {"label": "priority_reversed", "why": "conflict won by the LAST facing in the order",
         "text": H.fill(REF, TURN=repr(turn), PRIO=prio[::-1])},
        {"label": "priority_first_two_swapped", "why": "priority order with its first two facings exchanged",
         "text": H.fill(REF, TURN=repr(turn), PRIO=swapped(prio, 0))},
        {"label": "priority_middle_two_swapped", "why": "priority order with its two middle facings exchanged",
         "text": H.fill(REF, TURN=repr(turn), PRIO=swapped(prio, 1))},
        {"label": "priority_last_two_swapped", "why": "priority order with its last two facings exchanged (the "
         "order of the public instance against that of a scratch season, 2026-12-09)",
         "text": H.fill(REF, TURN=repr(turn), PRIO=swapped(prio, 2))},
        {"label": "turn_when_blocked", "why": "a walker blocked by another walker turns as if at a wall",
         "text": ref.replace('''                elif g[tr][tc] == ".":
                    claims''', '''                elif g[tr][tc] in DIRS:
                    turns.append((r, c, TURN[ch]))
                else:
                    claims''')},
        {"label": "conflict_nobody", "why": "nobody moves when several walkers claim a cell",
         "text": ref.replace('''        for (tr, tc), who in claims.items():
''', '''        for (tr, tc), who in claims.items():
            if len(who) > 1:
                continue
''')},
    ]
    assert all(w["text"] != ref for w in wrong)
    return {"title": "Crowd step: simultaneous moves with claims and priorities", "group": "algorithmic",
            "category": "simulation", "difficulty": 3,
            "measures": "simultaneous-update semantics, three interacting movement rules, seeded conflict priority",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_rules": {"clockwise": clockwise, "priority": prio}}
