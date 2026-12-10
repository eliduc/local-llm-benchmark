DIRS = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}
TURN = {'^': '<', '>': '^', 'v': '>', '<': 'v'}
PRIORITY = "<^v>"          # among walkers that want the same cell, the earliest facing wins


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
                elif g[tr][tc] in DIRS:
                    turns.append((r, c, TURN[ch]))
                else:
                    claims.setdefault((tr, tc), []).append((r, c, ch))
        for r, c, ch in turns:
            g[r][c] = ch
        for (tr, tc), who in claims.items():
            r, c, ch = min(who, key=lambda w: PRIORITY.index(w[2]))
            g[r][c] = "."
            g[tr][tc] = ch
    return ["".join(row) for row in g]
