DIRS = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}
TURN = {'^': '<', '>': '^', 'v': '>', '<': 'v'}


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
