# Writes tests/NN.in for this problem. Samples first (01..04), 05 is a hidden ordinary test, then hidden tests.
import os, random

random.seed(70207)
rnd = random.random
MAXCELLS = 10 ** 6
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def add(rows):
    R, C = len(rows), len(rows[0])
    assert 1 <= R and 1 <= C and R * C <= MAXCELLS
    for row in rows:
        assert len(row) == C and set(row) <= set(".#D")
    tests.append(f"{R} {C}\n" + "\n".join(rows) + "\n")


# one long random tape of symbols 0..99; a grid of a given density takes random windows of it and maps
# each symbol to a cell with str.translate (fast, and only rnd() is used, so every Python version agrees)
TAPE_LEN = 1 << 21
TAPE = "".join([chr(48 + int(rnd() * 100)) for _ in range(TAPE_LEN)])


def table(wall, drain):
    """symbol -> cell: about wall % walls, drain % drains (in percent), the rest wet ground"""
    t = {}
    for s in range(100):
        t[48 + s] = "#" if s < wall else ("D" if s < wall + drain else ".")
    return t


def rand_rows(R, C, wall, drain, sparse_drain=0):
    """random grid; sparse_drain > 0 also drops that many single drain cells at random places"""
    t = table(wall, drain)
    rows = []
    for _ in range(R):
        off = ri(0, TAPE_LEN - C)
        rows.append(TAPE[off:off + C].translate(t))
    for _ in range(sparse_drain):
        r, c = ri(0, R - 1), ri(0, C - 1)
        rows[r] = rows[r][:c] + "D" + rows[r][c + 1:]
    return rows


def put(rows, r, c, ch):
    rows[r] = rows[r][:c] + ch + rows[r][c + 1:]


def serpentine(R, C):
    """one long wet path: full wet rows joined at alternating ends"""
    rows = []
    for r in range(R):
        if r % 2 == 0:
            rows.append("." * C)
        elif r % 4 == 1:
            rows.append("#" * (C - 1) + ".")
        else:
            rows.append("." + "#" * (C - 1))
    return rows


def spiral(n):
    """a wet corridor winding inwards (square n x n)"""
    g = [["#"] * n for _ in range(n)]
    r, c, dr, dc = 0, 0, 0, 1
    top, left, bottom, right = 0, 0, n - 1, n - 1
    # walk the boundary of shrinking squares two cells apart
    while top <= bottom and left <= right:
        for c in range(left, right + 1):
            g[top][c] = "."
        for r in range(top, bottom + 1):
            g[r][right] = "."
        if bottom > top:
            for c in range(left, right + 1):
                g[bottom][c] = "."
        if left + 2 <= right:
            for r in range(top + 2, bottom + 1):
                g[r][left] = "."
        top += 2
        left += 2
        bottom -= 2
        right -= 2
        if top <= bottom:
            g[top][left - 1] = "."   # the step into the next ring
    return ["".join(x) for x in g]


def comb(R, C, gap):
    """vertical wet teeth joined along the top row; every gap-th tooth is cut off from the top"""
    rows = ["." * C]
    teeth = "".join("." if c % 2 == 0 else "#" for c in range(C))
    cut = "".join("#" if c % 2 == 1 or (c // 2) % gap == 0 else "." for c in range(C))
    rows.append(cut)
    rows += [teeth] * (R - 2)
    return rows


def rooms(R, C, h, w, p_side, p_corner, p_open):
    """closed rooms h x w with one-cell walls; a drain in a side wall (drains the room), a drain at a corner
    (touches the room only diagonally), and some doors that join neighbouring rooms"""
    rows = []
    for r in range(R):
        if r % (h + 1) == 0:
            rows.append("#" * C)
        else:
            rows.append("".join("#" if c % (w + 1) == 0 else "." for c in range(C)))
    g = [list(x) for x in rows]
    for r in range(0, R, h + 1):
        for c in range(0, C, w + 1):
            x = rnd()
            if x < p_corner:
                g[r][c] = "D"
            if r + 1 < R and c + 1 < C:
                y = rnd()
                if y < p_side:                                # drain in the top wall of the room
                    cc = min(C - 1, c + ri(1, w))
                    if g[r][cc] == "#":
                        g[r][cc] = "D"
                elif y < p_side + p_open:                     # a door in the left wall
                    rr = min(R - 1, r + ri(1, h))
                    if c > 0 and g[rr][c] == "#":
                        g[rr][c] = "."
    return ["".join(x) for x in g]


def transpose(rows):
    return ["".join(x) for x in zip(*rows)]


# samples
add(["###########",
     "#..#..D...#",
     "#..#.###..#",
     "####.#.#.##",
     "#....#.#..#",
     "#.####.##.#",
     "###########"])
add(["...D.....",
     ".#####.#.",
     ".#...#...",
     ".#####.##",
     "D....#..#"])
add([".#.#.",
     ".D.D.",
     ".#.#."])
add(["#############",
     "#...#..#....#",
     "#.#.#..D..#.#",
     "#...####..#.#",
     "##.##..######",
     "#..#..##D...#",
     "#############"])
# 05: hidden ordinary
add(["....#...#.....D.",
     ".##.#.#.#.###...",
     ".#..#.#...#.#.#.",
     ".#.##.#####.#.#.",
     "...#....D...#...",
     "####.##.#.###.##",
     "#....#..#.....#.",
     "#.####.##.###...",
     "D......#....#.#."])
# hidden: tiny and small (checked by brute force)
add(["."])
add(rand_rows(1, 60, 25, 5))
add(transpose(rand_rows(1, 70, 20, 3)))
add(rand_rows(40, 60, 30, 1))
add(rand_rows(200, 300, 40, 0, sparse_drain=60))
add(rooms(301, 301, 3, 4, 0.3, 0.4, 0.3))
add(["." * 100] * 100)
add(rand_rows(100, 100, 100, 0, sparse_drain=30))
add(rand_rows(250, 250, 45, 0, sparse_drain=15))
# hidden: big
B = 1000
add(["." * B] * B)
big = ["." * B] * B
put(big, 500, 500, "D")
add(big)
add(serpentine(B, B))
sp = spiral(B)
add(sp)
sp2 = list(sp)
put(sp2, 498, 498, "D")          # near the inner end of the corridor
add(sp2)
add(comb(B, B, 7))
ser = serpentine(999, 1001)
put(ser, 998, 1000, "D")
add(ser)
add(rand_rows(B, B, 20, 0, sparse_drain=3))
add(rand_rows(B, B, 35, 0, sparse_drain=40))
add(rand_rows(B, B, 40, 0, sparse_drain=400))
add(rand_rows(B, B, 30, 1))
add(rand_rows(B, B, 45, 0, sparse_drain=2000))
add(rand_rows(B, B, 25, 3))
add(rand_rows(B, B, 38, 0, sparse_drain=50))
add(rand_rows(500, 2000, 38, 0, sparse_drain=100))
add(transpose(rand_rows(1, MAXCELLS, 4, 0, sparse_drain=5)))
add(rand_rows(1, MAXCELLS, 3, 1))
add(rand_rows(2, MAXCELLS // 2, 2, 0, sparse_drain=20))
add([(".#" * 500), ("#D" * 500)] * 500)
add(rooms(B, B, 3, 3, 0.25, 0.5, 0.35))
add(rooms(B, B, 9, 13, 0.2, 0.6, 0.5))

os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
