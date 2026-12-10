"""c10 - stdio: a nested-repeat command language driving a robot on a grid.

What the seed decides (all of it is stated in the prompt):
  the notation      the letters of the forward and of the jump command, the brackets of a group, the
                    characters of an obstacle and of the start cell;
  the repeat count  written BEFORE the item it repeats, or AFTER it     (changes how a program is read)
  the jump          lands two or three cells ahead                      (changes the run)
  the edges         leaving the grid is a bump, or the grid wraps around   (changes the run)
  the start facing  N, E, S or W                                        (changes the run)
  the output        rows and columns counted from 1 or from 0; one of three orders of the five values.
An answer written for another instance (for example the reference of the public set) cannot read
this instance's programs or prints another line; the last five wrong answers below are the reference
with ONE rule of another instance.
"""
from lib import harness as H

REF = '''\
import sys

sys.setrecursionlimit(100000)
FACINGS = "NESW"
STEP = {"N": (-1, 0), "E": (0, 1), "S": (1, 0), "W": (0, -1)}
START_FACING = "<<FACING>>"
FORWARD, JUMP, LEFT, RIGHT = "<<FWD>>", "<<JMP>>", "L", "R"
OPEN, CLOSE = "<<OPEN>>", "<<CLOSE>>"
OBSTACLE, START = "<<OBST>>", "<<START>>"
JUMP_LENGTH = <<DIST>>


def parse(prog, i=0):
    """Items of one sequence: (count, command letter or nested list); returns (items, next index)."""
    items = []
    while i < len(prog) and prog[i] != CLOSE:
<<PARSE_ITEM>>
    return items, i


def main():
    lines = sys.stdin.read().split("\\n")
    rows, cols = map(int, lines[0].split())
    grid = [lines[1 + r].strip() for r in range(rows)]
    prog = "".join("".join(lines[1 + rows:]).split())
    r, c = next((r, row.index(START)) for r, row in enumerate(grid) if START in row)
    state = {"r": r, "c": c, "f": START_FACING, "bumps": 0}
    seen = <<SEEN>>

    def free(rr, cc):
        return <<FREE>>

    def run(items):
        for count, what in items:
            for _ in range(count):
                if isinstance(what, list):
                    run(what)
                elif what == LEFT:
                    state["f"] = FACINGS[(FACINGS.index(state["f"]) - 1) % 4]
                elif what == RIGHT:
                    state["f"] = FACINGS[(FACINGS.index(state["f"]) + 1) % 4]
                else:
                    dist = 1 if what == FORWARD else JUMP_LENGTH
                    dr, dc = STEP[state["f"]]
                    rr, cc = <<TARGET>>
                    if <<CAN_MOVE>>:
<<MARK>>
                        state["r"], state["c"] = rr, cc
                    <<BUMP_IF>>:
                        state["bumps"] += 1

    run(parse(prog)[0])
    print(<<OUTPUT>>)


main()
'''

# a count stands BEFORE its item: 3F, 12(FR)
ITEM_PREFIX = '''\
        j = i
        while prog[j].isdigit():
            j += 1
        count = <<COUNT>>
        if prog[j] == OPEN:
            what, j = parse(prog, j + 1)
        else:
            what = prog[j]
        items.append((count, what))
        i = j + 1                          # past the command letter or the closing bracket'''
# a count stands AFTER its item: F3, (FR)12
ITEM_POSTFIX = '''\
        if prog[i] == OPEN:
            what, i = parse(prog, i + 1)
        else:
            what = prog[i]
        i = j = i + 1                      # past the command letter or the closing bracket
        while j < len(prog) and prog[j].isdigit():
            j += 1
        count = <<COUNT>>
        items.append((count, what))
        i = j'''
MARK = "                        seen.add((rr, cc))"
MARK_MIDDLE = ("                        seen.add((rr, cc))\n"
               "                        for k in range(1, dist):\n"
               "                            seen.add(((state[\"r\"] + k * dr) % rows, (state[\"c\"] + k * dc) % cols))")
MARK_MOVES = "                        seen.append((rr, cc))"
FREE = {False: "0 <= rr < rows and 0 <= cc < cols and grid[rr][cc] != OBSTACLE",
        True: "grid[rr % rows][cc % cols] != OBSTACLE"}
TARGET = {False: 'state["r"] + dist * dr, state["c"] + dist * dc',
          True: '(state["r"] + dist * dr) % rows, (state["c"] + dist * dc) % cols'}
CLEAR_PATH = 'free(rr, cc) and all(free(state["r"] + k * dr, state["c"] + k * dc) for k in range(1, dist))'
FIELDS = {"row": 'state["r"] + %d', "col": 'state["c"] + %d', "facing": 'state["f"]', "cells": "len(seen)",
          "bumps": 'state["bumps"]'}
LAYOUTS = [("row", "col", "facing", "cells", "bumps"), ("cells", "bumps", "row", "col", "facing"),
           ("facing", "row", "col", "bumps", "cells")]
FACING_WORD = {"N": "N (north)", "E": "E (east)", "S": "S (south)", "W": "W (west)"}
TURN_EAST = {"N": "R", "E": "", "S": "L", "W": "2R"}        # canonical commands that turn the robot east
MAX_COMMANDS = 1000000             # the prompt: a program "executes at most 1,000,000 commands in total"
MAX_COMMANDS_RANDOM = 100000       # the random hidden programs stay well below that (a quick verification run)


def source(P, **mistake):
    """The reference program of the instance `P`; every keyword plants ONE mistake."""
    base = P["base"]
    f = dict(FACING=P["facing"], FWD=P["fwd"], JMP=P["jmp"], OPEN=P["brackets"][0], CLOSE=P["brackets"][1],
             OBST=P["obstacle"], START=P["start"], DIST=P["dist"],
             PARSE_ITEM=ITEM_POSTFIX if P["postfix"] else ITEM_PREFIX, COUNT="int(prog[i:j]) if j > i else 1",
             SEEN="{(r, c)}", FREE=FREE[P["wrap"]], TARGET=TARGET[P["wrap"]], CAN_MOVE="free(rr, cc)",
             MARK=MARK, BUMP_IF="else",
             OUTPUT=", ".join(FIELDS[x] % base if "%d" in FIELDS[x] else FIELDS[x] for x in P["layout"]))
    assert set(mistake) <= set(f), mistake
    f.update(mistake)
    out = H.fill(REF.replace("<<PARSE_ITEM>>", f.pop("PARSE_ITEM")), **f)
    return out


def canon(text):
    """A program in the notation the module is written in - letters F J L R, round brackets, the
    count before its item - as a tree: a list of (count or None, letter or sub-list)."""
    def seq(i):
        items = []
        while i < len(text) and text[i] != ")":
            j = i
            while text[j].isdigit():
                j += 1
            count = int(text[i:j]) if j > i else None
            if text[j] == "(":
                what, j = seq(j + 1)
            else:
                what = text[j]
            items.append((count, what))
            i = j + 1
        return items, i
    return seq(0)[0]


def commands(tree):
    """How many commands a program tree executes (the prompt promises a bound on it)."""
    return sum((count or 1) * (1 if isinstance(what, str) else commands(what)) for count, what in tree)


def emit(P, tree, gap=""):
    """A tree as program text in the notation of the instance `P`; `gap` goes between the items."""
    letter = {"F": P["fwd"], "J": P["jmp"], "L": "L", "R": "R"}
    parts = []
    for count, what in tree:
        body = letter[what] if isinstance(what, str) else P["brackets"][0] + emit(P, what, gap) + P["brackets"][1]
        n = "" if count is None else str(count)
        parts.append(body + n if P["postfix"] else n + body)
    return gap.join(parts)


def simulate(P, stdin):
    """The five output tokens for one input, computed a second time and another way: the program
    is flattened into its list of commands with an explicit stack (no recursion, no tree), then
    replayed with direction vectors. The reference must agree with it on every hidden case."""
    lines = stdin.splitlines()
    rows, cols = map(int, lines[0].split())
    grid = lines[1:1 + rows]
    text = "".join(lines[1 + rows:]).replace(" ", "")
    frames, waiting, pending, i = [[]], [], None, 0     # a frame: the items of one sequence, each a list of commands
    while i < len(text):
        ch = text[i]
        if ch.isdigit():
            j = i
            while j < len(text) and text[j].isdigit():
                j += 1
            if P["postfix"]:
                frames[-1][-1] = frames[-1][-1] * int(text[i:j])
            else:
                pending = int(text[i:j])
            i = j
            continue
        if ch == P["brackets"][0]:
            frames.append([])
            waiting.append(pending)
        elif ch == P["brackets"][1]:
            body = [cmd for item in frames.pop() for cmd in item]
            frames[-1].append(body * (waiting.pop() or 1))
        else:
            frames[-1].append([ch] * (pending or 1))
        pending = None
        i += 1
    row = next(r for r in range(rows) if P["start"] in grid[r])
    col = grid[row].index(P["start"])
    heading, bumps, cells = "NESW".index(P["facing"]), 0, {(row, col)}
    for cmd in (cmd for item in frames[0] for cmd in item):
        if cmd in "LR":
            heading = (heading + (1 if cmd == "R" else 3)) % 4
            continue
        far = 1 if cmd == P["fwd"] else P["dist"]
        r2, c2 = row + far * (-1, 0, 1, 0)[heading], col + far * (0, 1, 0, -1)[heading]
        if P["wrap"]:
            r2, c2 = r2 % rows, c2 % cols
        if 0 <= r2 < rows and 0 <= c2 < cols and grid[r2][c2] != P["obstacle"]:
            row, col = r2, c2
            cells.add((row, col))
        else:
            bumps += 1
    value = {"row": row + P["base"], "col": col + P["base"], "facing": "NESW"[heading], "cells": len(cells), "bumps": bumps}
    return [str(value[x]) for x in P["layout"]]


def build(rng):
    # ---- the seeded rules and notation; every one of them is stated in the prompt -------------
    P = {"facing": rng.choice("NESW"),
         "fwd": rng.choice("FGMA"), "jmp": rng.choice("JHX"),
         "dist": rng.choice([2, 3]),                    # how far a jump goes
         "wrap": rng.random() < 0.5,                    # the grid wraps around / its edge is a wall
         "base": rng.choice([1, 0]),                    # rows and columns counted from 1 / from 0
         "layout": rng.choice(LAYOUTS),                 # the order of the five output values
         "postfix": rng.random() < 0.5,                 # the count after its item / before it
         "brackets": rng.choice(["()", "[]", "{}"]),
         "obstacle": rng.choice("#*"), "start": rng.choice("S@")}
    D = P["dist"]
    ref = source(P)

    def run(src, stdin):
        """Run a program text in-process on one input; returns what it printed."""
        import io
        import sys
        old_in, old_out = sys.stdin, sys.stdout
        sys.stdin, sys.stdout = io.StringIO(stdin), io.StringIO()
        try:
            exec(compile(src, "<robot>", "exec"), {"__name__": "__ref__"})
            return sys.stdout.getvalue()
        finally:
            sys.stdin, sys.stdout = old_in, old_out

    def text_of(grid, prog, gap=""):
        """The input text for a grid drawn with `.`, `#`, `S` and a program in the module's notation."""
        g = [row.replace("#", P["obstacle"]).replace("S", P["start"]) for row in grid]
        tree = canon(prog.replace(" ", "")) if isinstance(prog, str) else prog
        assert 1 <= len(g) <= 50 and 1 <= len(g[0]) <= 50 and commands(tree) <= MAX_COMMANDS      # what the prompt promises
        return "%d %d\n%s\n%s\n" % (len(g), len(g[0]), "\n".join(g), emit(P, tree, gap))

    cases = []

    def add(grid, prog, gap=""):
        stdin = text_of(grid, prog, gap)
        out = run(ref, stdin)
        assert out.split() == simulate(P, stdin), (stdin, out)
        cases.append({"stdin": stdin, "out": out})

    east = TURN_EAST[P["facing"]]
    open7 = ["......."] * 3 + ["...S..."] + ["......."] * 3
    add(open7, "F")
    add(open7, "FRFRFRFR")                                   # a small square: cells revisited
    add(open7, "12F")                                        # multi-digit count; reaches the edge of the grid
    add(open7, "2(FR)3(F L)", " ")                           # groups, spaces
    add(open7, "2(F2(RF)L)J")                                # nesting
    # jumps, laid out for this instance's jump length D and entered facing east whatever the start facing
    wide = 2 * D + 2
    add(["." * wide, "S" + "#" * (D - 1) + "." * (D + 2), "." * wide], east + "JJJF")      # over obstacles, over free cells, past the edge
    add(["." * (D + 3), "S" + "." * (D - 1) + "#..", "." * (D + 3)], east + "J F 2J", " ")   # a landing cell that is an obstacle
    mid = "." * (D - 1) + "#S#" + "." * (D - 1)
    side = 2 * D + 1
    add(["." * side] * (D - 1) + ["." * D + "#" + "." * D, mid, "." * D + "#" + "." * D] + ["." * side] * (D - 1),
        "4(FJR)")                                            # walled in: only jumps get out
    add(["S"], "3(2(FL)J)")                                  # 1x1 grid
    add(["........", "..#.....", "....#...", "S......."], "10(3(F)R2(J)L)")
    add(["......", "......", "..S...", "......"], "100(F R)", " ")
    # larger random cases
    for _ in range(3):
        rows, cols = rng.randint(5, 9), rng.randint(5, 10)
        g = [["#" if rng.random() < 0.18 else "." for _ in range(cols)] for _ in range(rows)]
        g[rng.randrange(rows)][rng.randrange(cols)] = "S"

        def rand_seq(depth):
            items = []
            for _ in range(rng.randint(2, 5)):
                cnt = rng.choice([None, None, 2, 3, 11])
                if depth < 3 and rng.random() < 0.35:
                    items.append((cnt or 2, rand_seq(depth + 1)))
                else:
                    items.append((cnt, rng.choice("FFFLRJ")))
            return items
        tree = rand_seq(0)
        while commands(tree) > MAX_COMMANDS_RANDOM:          # deeply nested counts multiply: draw another program
            tree = rand_seq(0)
        add(["".join(row) for row in g], tree, rng.choice(["", " "]))

    # ---- the prompt ---------------------------------------------------------------------------
    o, c = P["brackets"]
    fwd, jmp, obst, start = P["fwd"], P["jmp"], P["obstacle"], P["start"]
    show = lambda prog: emit(P, canon(prog))
    ex_in = text_of([".....", ".#...", "S....", "....."], "3(F R) 2J L 2(J F)", " ")
    ex_out = run(ref, ex_in)
    assert ex_out.split() == simulate(P, ex_in)
    if P["postfix"]:
        count_text = ("optionally FOLLOWED by a repeat count (a positive decimal integer, possibly with several "
                      "digits); a count always belongs to the item directly before it")
    else:
        count_text = ("optionally preceded by a repeat count (a positive decimal integer, possibly with several "
                      "digits); a count always belongs to the item directly after it")
    if P["wrap"]:
        edges = ("\n\nThe grid wraps around: the cell beyond an edge is the cell at the opposite end of the same row "
                 "or column. The robot therefore never leaves the grid, and distances are counted with this "
                 "wrap-around. A move can even end on the cell it started from (for example a move up or down "
                 "on a grid with a single row); that is an ordinary move, not a bump.")
        blocked = "is an obstacle"
    else:
        edges = ""
        blocked = "is an obstacle or outside the grid"
    between = ("the cell in between whatever it is. The robot does not touch or visit the cell in between" if D == 2 else
               "the two cells in between whatever they are. The robot does not touch or visit the cells in between")
    field_text = {
        "row": "the robot's final row", "col": "the robot's final column",
        "facing": "the robot's final facing (`N`, `E`, `S` or `W`)",
        "cells": "the number of DISTINCT cells the robot has stood on (the start cell included)",
        "bumps": "the number of bumps"}
    order = "; ".join("(%d) %s" % (i + 1, field_text[x]) for i, x in enumerate(P["layout"]))
    b = P["base"]
    prompt = (
        "Write a program that runs a robot program on a grid.\n\n"
        "Input (standard input):\n"
        "- line 1: two integers `R C` (1 <= R, C <= 50);\n"
        "- the next R lines: the grid, C characters each: `.` free cell, `%s` obstacle, `%s` the robot's "
        "start cell (exactly one, a free cell);\n"
        "- the last line: the program. Spaces in the program have no meaning and must be ignored.\n\n"
        "The robot starts on `%s` facing %s. Directions: N is up (towards the first grid line), E is "
        "right, S is down, W is left.%s\n\n"
        "Program syntax: a sequence of items. An item is a command letter or a bracketed sequence "
        "`%s ... %s`, %s. `%s` runs `%s` three times; `%s` runs the sequence `%s` twelve times; groups "
        "nest, e.g. `%s`. The program is always well formed and executes at most 1,000,000 "
        "commands in total.\n\n"
        "Commands:\n"
        "- `L` / `R`: turn 90 degrees left / right on the spot.\n"
        "- `%s`: move one cell forward. If that cell %s, the robot stays "
        "where it is and this counts as one bump.\n"
        "- `%s`: jump to the cell %s cells ahead, flying over %s. If the landing cell %s, the robot stays where "
        "it is and this counts as one bump.\n\n"
        "Output: one line with five values separated by spaces, in this order: %s. Rows and columns are "
        "counted from %d: row %d is the first grid line, column %d the first character of a line.\n\n"
        "Example input:\n```\n%s```\nExample output:\n```\n%s```\n\n"
        % (obst, start, start, FACING_WORD[P["facing"]], edges, o, c, count_text,
           show("3F"), fwd, show("12(FR)"), show("FR"), show("2(F3(RF)L)"),
           fwd, blocked, jmp, {2: "two", 3: "three"}[D], between, blocked, order, b, b, b, ex_in, ex_out)
    ) + H.FOOTER_STDIO

    other_layout = LAYOUTS[(LAYOUTS.index(P["layout"]) + 1) % len(LAYOUTS)]
    wrong = [
        {"label": "last_digit_count", "why": "repeat count read as a single digit (a count of 12 runs twice)",
         "text": source(P, COUNT="int(prog[j - 1]) if j > i else 1")},
        {"label": "jump_needs_clear_path", "why": "a jump is refused when a cell in between is an obstacle",
         "text": source(P, CAN_MOVE=CLEAR_PATH)},
        {"label": "jump_visits_middle", "why": "the cells flown over are counted as visited",
         "text": source(P, MARK=MARK_MIDDLE)},
        {"label": "counts_moves", "why": "counts moves instead of distinct cells",
         "text": source(P, SEEN="[(r, c)]", MARK=MARK_MOVES)},
        {"label": "jump_bump_ignored", "why": "a refused jump is not counted as a bump",
         "text": source(P, BUMP_IF="elif dist == 1")},
        # the reference with ONE rule of another instance of this task
        {"label": "other_index_base", "why": "prints %d-based row and column, this instance counts from %d" % (1 - b, b),
         "text": source(dict(P, base=1 - b))},
        {"label": "other_edge_rule", "why": ("treats the edge of the grid as a wall, this instance wraps around" if P["wrap"]
                                             else "wraps around the edge of the grid, in this instance leaving it is a bump"),
         "text": source(dict(P, wrap=not P["wrap"]))},
        {"label": "other_jump_length", "why": "jumps %d cells, this instance jumps %d" % (5 - D, D),
         "text": source(dict(P, dist=5 - D))},
        {"label": "other_output_order", "why": "the five values in the order of another instance of this task",
         "text": source(dict(P, layout=other_layout))},
        {"label": "other_count_position",
         "why": "expects the repeat count %s its item, this instance writes it %s"
                % (("before", "after") if P["postfix"] else ("after", "before")),
         "text": source(dict(P, postfix=not P["postfix"]))},
    ]

    def caught(src):
        for case in cases:
            try:
                if run(src, case["stdin"]).split() != case["out"].split():
                    return True
            except Exception:
                return True
        return False
    for w in wrong:                           # on every seed: the hidden cases catch each of them
        assert caught(w["text"]), w["label"]
    return {"title": "Robot program with nested repeats (stdin/stdout)", "group": "algorithmic",
            "category": "parsing", "difficulty": 3,
            "measures": "recursive parsing of counted groups, grid simulation with two movement commands, distinct-visit and bump accounting",
            "prompt": prompt, "verify_type": "stdio", "data": {"cases": cases},
            "ref": ref, "wrong": wrong, "_rules": {k: P[k] for k in ("facing", "dist", "wrap", "base", "layout", "postfix")}}
