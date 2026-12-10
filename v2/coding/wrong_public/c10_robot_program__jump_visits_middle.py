import sys

sys.setrecursionlimit(100000)
FACINGS = "NESW"
STEP = {"N": (-1, 0), "E": (0, 1), "S": (1, 0), "W": (0, -1)}
START_FACING = "S"
FORWARD, JUMP, LEFT, RIGHT = "F", "H", "L", "R"
OPEN, CLOSE = "{", "}"
OBSTACLE, START = "*", "@"
JUMP_LENGTH = 3


def parse(prog, i=0):
    """Items of one sequence: (count, command letter or nested list); returns (items, next index)."""
    items = []
    while i < len(prog) and prog[i] != CLOSE:
        if prog[i] == OPEN:
            what, i = parse(prog, i + 1)
        else:
            what = prog[i]
        i = j = i + 1                      # past the command letter or the closing bracket
        while j < len(prog) and prog[j].isdigit():
            j += 1
        count = int(prog[i:j]) if j > i else 1
        items.append((count, what))
        i = j
    return items, i


def main():
    lines = sys.stdin.read().split("\n")
    rows, cols = map(int, lines[0].split())
    grid = [lines[1 + r].strip() for r in range(rows)]
    prog = "".join("".join(lines[1 + rows:]).split())
    r, c = next((r, row.index(START)) for r, row in enumerate(grid) if START in row)
    state = {"r": r, "c": c, "f": START_FACING, "bumps": 0}
    seen = {(r, c)}

    def free(rr, cc):
        return grid[rr % rows][cc % cols] != OBSTACLE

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
                    rr, cc = (state["r"] + dist * dr) % rows, (state["c"] + dist * dc) % cols
                    if free(rr, cc):
                        seen.add((rr, cc))
                        for k in range(1, dist):
                            seen.add(((state["r"] + k * dr) % rows, (state["c"] + k * dc) % cols))
                        state["r"], state["c"] = rr, cc
                    else:
                        state["bumps"] += 1

    run(parse(prog)[0])
    print(state["r"] + 1, state["c"] + 1, state["f"], len(seen), state["bumps"])


main()
