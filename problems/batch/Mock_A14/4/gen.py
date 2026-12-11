# Writes tests/NN.in for this problem. Samples 01..04 first (05 is a hidden ordinary test), then hidden tests.
# MOCK_A_FIX (2026-12): R, C <= 1000, d <= 2000 and at most 10 000 sprinklers, so a 1D difference array per row passes.
import os, random

random.seed(1203061)
MAXRC, MAXM, MAXD, MAXS = 1000, 10, 2000, 10000   # MOCK_A_FIX: at most 10 000 sprinklers (per-row differences pass)
LET = "ABCDEFGHIJ"
tests = []
rnd = random.random


def ri(a, b):
    """random integer in [a, b] (faster than randint, still deterministic)"""
    return a + int(rnd() * (b - a + 1))


def add(R, C, T, d, rows):
    M = len(d)
    assert 1 <= R <= MAXRC and 1 <= C <= MAXRC and 1 <= M <= MAXM and 1 <= T <= R * C
    assert all(0 <= x <= MAXD for x in d) and len(rows) == R
    ok = ("." + LET[:M]).encode()
    for s in rows:
        assert len(s) == C and s.encode().translate(None, ok) == b""
    assert sum(len(s) - s.count(".") for s in rows) <= MAXS
    tests.append(f"{R} {C} {M} {T}\n" + " ".join(map(str, d)) + "\n" + "\n".join(rows) + "\n")


def table(p, w):
    """byte -> character: '.' with probability about 1 - p, otherwise a model with weights w"""
    k = round(256 * p)
    tot = sum(w)
    out, acc = [], 0.0
    for j, x in enumerate(w):
        nxt = acc + k * x / tot
        out += [LET[j]] * (round(nxt) - round(acc))
        acc = nxt
    out = out[:k] + ["."] * (256 - len(out[:k]))
    return bytes("".join(out), "ascii")


def rand_rows(R, C, p, w):
    """each cell a sprinkler with probability p (model j with weight w[j]); fast: one big random number a row"""
    tb = table(p, w)
    return [random.getrandbits(8 * C).to_bytes(C, "little").translate(tb).decode() for _ in range(R)]


def area(R, C, r, c, d):
    """number of field cells within distance d of (r, c)"""
    s = 0
    for x in range(max(1, r - d), min(R, r + d) + 1):
        w = d - abs(x - r)
        s += min(C, c + w) - max(1, c - w) + 1
    return s


def pick_t(R, C, d, rows, f):
    """T near f times the average number of sprinklers on a cell (estimated from a sample of cells)"""
    cnt, tot, n = 0, 0, 0
    while n < 400 and cnt < 20000:
        cnt += 1
        r, c = ri(1, R), ri(1, C)
        ch = rows[r - 1][c - 1]
        if ch != ".":
            tot += area(R, C, r, c, d[ord(ch) - 65])
            n += 1
    if n == 0:
        return 1
    k = sum(len(s) - s.count(".") for s in rows)
    mean = tot / n * k / (R * C)
    return max(1, min(R * C, int(mean * f) + 1))


def place(R, C, S, w):
    """exactly S sprinklers on distinct random cells, model j with weight w[j]"""
    rows = [bytearray(b"." * C) for _ in range(R)]
    for cell in random.sample(range(R * C), S):
        rows[cell // C][cell % C] = ord(random.choices(LET[:len(w)], weights=w)[0])
    return [r.decode() for r in rows]


# samples
add(5, 6, 2, [1, 2, 0], ["......", ".A....", "...B..", "......", ".....C"])
add(3, 3, 1, [0, 1], ["A..", "...", "..B"])
add(4, 4, 3, [3, 1, 2], ["...C", ".A..", "..B.", "B..."])
add(1, 7, 2, [2, 10, 1], ["B..A..C"])
# 05: hidden ordinary test (meta.json "samples": 4, so only 01-04 are shown)
add(6, 5, 3, [2, 1, 6, 0], ["....C", ".....", "..A..", ".BA..", ".....", "D...."])

# hidden: small (brute checks these)
add(1, 1, 1, [5], ["."])
add(1, 1, 1, [0], ["A"])
for R, C, M, p, dmax, f in [(8, 8, 3, 0.3, 4, 1.0), (30, 20, 5, 0.2, 10, 1.0), (50, 70, MAXM, 0.1, 30, 0.7),
                            (1, 200, 4, 0.4, 50, 1.2), (200, 1, 4, 0.5, 60, 0.9), (100, 100, 8, 0.05, 120, 1.0),
                            (120, 150, MAXM, 0.5, MAXD, 1.0)]:
    d = [ri(0, dmax) for _ in range(M)]
    rows = rand_rows(R, C, p, [1] * M)
    add(R, C, pick_t(R, C, d, rows, f), d, rows)
add(40, 40, 2, [0], rand_rows(40, 40, 0.5, [1]))                                   # radius 0 only
add(60, 60, 1, [MAXD, 0], ["A" + "." * 59] + ["." * 60] * 58 + ["." * 59 + "B"])
add(30, 40, 1, [7, 9], ["." * 40] * 30)                                            # no sprinkler at all


# hidden: big (1000 x 1000; most with close to 10 000 sprinklers)
def big(seed, R, C, S, d, w, f):
    random.seed(seed)
    rows = place(R, C, S, w)
    T = f if isinstance(f, int) else pick_t(R, C, d, rows, f)
    add(R, C, T, d, rows)


M = MAXRC
big(1206001, M, M, MAXS, [ri(300, 1000) for _ in range(MAXM)], [1] * MAXM, 1.0)
big(1206002, M, M, MAXS, [ri(500, 800) for _ in range(5)], [1] * 5, 0.8)
big(1206003, M, M, 9800, [ri(700, MAXD) for _ in range(10)], [1] * 10, 0.9)
big(1206004, M, M, MAXS, [ri(0, MAXD) for _ in range(MAXM)], [1] * MAXM, 1.0)
big(1206005, M, M, 9500, [400, 500, 600], [3, 2, 1], 1.3)
big(1206006, M, M, 9000, [ri(600, 1000) for _ in range(9)], [1] * 9, 0.6)
big(1206007, M, M, MAXS, [MAXD], [1], MAXS)                                         # every sprinkler covers every cell
big(1206008, M, M, MAXS, [0, 1, 2, 3, 1500], [5, 5, 5, 5, 1], 1.0)
big(1206009, M, M, MAXS, [ri(400, 700) for _ in range(MAXM)], list(range(1, MAXM + 1)), 1.15)
big(1206010, M, M, MAXS, [ri(0, 30) for _ in range(MAXM)], [1] * MAXM, 1.0)             # small radii
big(1206011, M, M, 9900, [999, 500, 250], [1, 1, 1], 1)
big(1206012, M, M, MAXS, [ri(400, 900) for _ in range(8)], [1] * 8, 0.9)
big(1206013, M, M, MAXS, [ri(400, 900) for _ in range(8)], [1] * 8, 1.2)
big(1206014, M, M, 3000, [ri(700, 1500) for _ in range(MAXM)], [1] * MAXM, 0.95)
big(1206015, M, M, MAXS, [1990, 1000, 0], [1, 1, 1], 1.05)
random.seed(1206016)                                                                # sprinklers only near the border
rows = place(M, M, MAXS, [1] * 6)
rows = [s if r < 100 or r >= M - 100 else s[:100] + "." * (M - 200) + s[-100:] for r, s in enumerate(rows)]
d = [ri(1000, MAXD) for _ in range(6)]
add(M, M, pick_t(M, M, d, rows, 1.0), d, rows)
random.seed(1206017)                                                                # dense bands of rows
rows = ["." * M] * M
band = [r for r in range(M) if (r // 50) % 2 == 0]
for r in random.sample(band, 10):
    rows[r] = "".join(random.choice("ABCD") for _ in range(M))
d = [ri(400, 800) for _ in range(4)]
add(M, M, pick_t(M, M, d, rows, 1.1), d, rows)
big(1206018, M, M, 40, [ri(0, MAXD) for _ in range(MAXM)], [1] * MAXM, 1.0)          # few sprinklers
big(1206019, 1, M, M, [ri(0, MAXD) for _ in range(MAXM)], [1] * MAXM, 1.0)            # one row, every cell a sprinkler
big(1206020, M, 10, MAXS, [ri(0, 40) for _ in range(MAXM)], [1] * MAXM, 1.0)          # a narrow field full of sprinklers

for t in tests:
    assert t.endswith("\n") and "  " not in t and " \n" not in t
os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
