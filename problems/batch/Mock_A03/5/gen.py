# Writes tests/NN.in for this problem. Samples first (01..05), then hidden tests.
import os, random

random.seed(30501)
MAXN, MAXM, MAXV = 100000, 100000, 10 ** 9
tests = []
rnd = random.random


def ri(a, b):
    """random integer in [a, b] (only rnd(), so every Python version gives the same tests)"""
    return a + int(rnd() * (b - a + 1))


def add(n, D, c, es):
    m = len(es)
    assert 1 <= n <= MAXN and 0 <= m <= MAXM and len(c) == n
    assert all(0 <= x <= MAXV for x in c) and 0 <= D <= MAXV
    assert all(D <= x for x in c if x > 0)
    seen = set()
    for u, v, w in es:
        assert 1 <= u <= n and 1 <= v <= n and u != v and 1 <= w <= MAXV
        k = (min(u, v), max(u, v))
        assert k not in seen
        seen.add(k)
    tests.append(f"{n} {m} {D}\n" + " ".join(map(str, c)) + "\n" + "".join(f"{u} {v} {w}\n" for u, v, w in es))


def tree_pairs(n, deep=0.0):
    """edges of a random spanning tree on 1..n (deep: chance to hang a node under the previous one)"""
    lab = list(range(1, n + 1))
    random.shuffle(lab)
    out = []
    for i in range(1, n):
        p = i - 1 if rnd() < deep else int(rnd() * i)
        out.append((lab[p], lab[i]))
    return out


def graph_pairs(n, m, connected=True, deep=0.0):
    """m distinct pairs; a spanning tree first when connected (needs m >= n - 1)"""
    out = tree_pairs(n, deep) if connected else []
    seen = set(min(u, v) * (n + 1) + max(u, v) for u, v in out)
    while len(out) < m:
        u, v = ri(1, n), ri(1, n)
        if u == v:
            continue
        k = min(u, v) * (n + 1) + max(u, v)
        if k in seen:
            continue
        seen.add(k)
        out.append((u, v))
    return out


def comps_pairs(n, smax):
    """many small groups 1..n cut into runs of size <= smax, each run a random tree"""
    lab = list(range(1, n + 1))
    random.shuffle(lab)
    out, i = [], 0
    while i < n:
        s = min(n - i, ri(1, smax))
        grp = lab[i:i + s]
        for j in range(1, s):
            out.append((grp[int(rnd() * j)], grp[j]))
        i += s
    return out


def weigh(pairs, lo, hi, flip=True):
    """random weights in [lo, hi]; endpoints in random order"""
    out = []
    for u, v in pairs:
        if flip and rnd() < 0.5:
            u, v = v, u
        out.append((u, v, ri(lo, hi)))
    return out


def prices(n, lo, hi, old):
    """c_i in [lo, hi]; a fraction old of the villages already has a set (c_i = 0)"""
    return [0 if rnd() < old else ri(lo, hi) for _ in range(n)]


def disc(c, mode):
    """D for the prices c: 'min' = the smallest price, 'half', 'zero', 'rand'"""
    pos = [x for x in c if x > 0]
    lo = min(pos) if pos else MAXV
    if mode == "min":
        return lo
    if mode == "half":
        return lo // 2
    if mode == "zero":
        return 0
    return ri(0, lo)


# samples (01..04) and one more ordinary test (05)
add(6, 2, [0, 7, 6, 9, 5, 8], [(1, 2, 3), (2, 3, 8), (3, 4, 2), (4, 5, 6), (5, 6, 4), (3, 5, 7)])
add(4, 3, [10, 4, 9, 6], [(1, 2, 5), (2, 3, 2), (3, 4, 7)])
add(8, 2, [11, 0, 4, 9, 8, 10, 5, 0],
    [(1, 3, 1), (2, 3, 6), (6, 8, 6), (2, 7, 8), (1, 7, 3), (2, 6, 8), (2, 4, 3), (1, 4, 7)])
add(7, 5, [5, 9, 0, 12, 6, 5, 8], [(1, 2, 3), (3, 4, 10), (4, 5, 2), (6, 7, 1)])
add(3, 4, [7, 4, 9], [])

# hidden: small (checked by brute force)
n = 8                                       # old sets are enough and cheaper than buying
c = [0, 25, 0, 28, 30, 22, 27, 24]
add(n, 15, c, weigh(graph_pairs(n, 10), 1, 5))
n = 8                                       # the cheapest tree with c - D buys sets, buying nothing is cheaper
c = [0] + [ri(101, 103) for _ in range(n - 1)]
add(n, 100, c, weigh(graph_pairs(n, 11), 4, 8))
n = 9                                       # the discount turns sets cheaper than lines
c = [ri(50, 100) for _ in range(n)]
add(n, 45, c, weigh(graph_pairs(n, 14), 10, 60))
add(7, 6, [0] * 7, weigh(graph_pairs(7, 9), 1, 9))
add(1, 7, [7], [])
add(1, 0, [0], [])
add(10, 0, [ri(1, 20) for _ in range(10)], weigh(graph_pairs(10, 12), 1, 15))
c = [5, 9, 5, 0, 5, 7, 5, 12, 5, 6]          # several sets cost nothing after the discount
add(10, 5, c, weigh(graph_pairs(10, 9, False), 1, 8))
add(12, 3, prices(12, 3, 9, 0.2), weigh(graph_pairs(12, 9, False), 1, 9))
c = [ri(MAXV - 50, MAXV) for _ in range(12)]  # totals beyond int
add(12, ri(0, 10), c, weigh(graph_pairs(12, 3, False), MAXV - 1000, MAXV))
c = [ri(40, 60) for _ in range(11)]
c[ri(0, 10)] = 0
add(11, 40, c, weigh(graph_pairs(11, 15), 3, 30))

# hidden: big (N = 100 000)
N = MAXN
# general: some old sets, the discount matters
c = prices(N, 100000, 1000000, 0.01)
add(N, 50000, c, weigh(graph_pairs(N, MAXM), 1, 1000000))
# big totals, no old sets
c = prices(N, 10 ** 8, MAXV, 0.0)
add(N, 10 ** 8 - 1, c, weigh(graph_pairs(N, MAXM), 10 ** 8, MAXV))
# old sets everywhere reachable and cheap lines; huge D makes every set nearly free but buying still loses
c = [0 if rnd() < 0.02 else MAXV - 100 + ri(1, 50) for _ in range(N)]
add(N, MAXV - 100, c, weigh(graph_pairs(N, MAXM), 1, 1000))
c = [0 if rnd() < 0.002 else 900000 + ri(1, 1000) for _ in range(N)]
add(N, 900000, c, weigh(graph_pairs(N, 60000), 1, 20))
# old sets exist but buying is still right
c = [0 if rnd() < 0.01 else 1000 + ri(1, 100) for _ in range(N)]
add(N, 1000, c, weigh(graph_pairs(N, MAXM), 1000, 1000000))
# no lines at all
c = prices(N, 1, MAXV, 0.05)
add(N, disc(c, "min"), c, [])
# every village already has a set
add(20000, ri(0, MAXV), [0] * 20000, weigh(graph_pairs(20000, 20000, False), 1, MAXV))   # an edge case, kept small
# a path with rising weights, sets dearer than lines (both endpoint orders)
c = [0] + [MAXV - 2 * N + 2 * i for i in range(1, N)]
add(N, 10 ** 8, c, [(i, i + 1, i) for i in range(1, N)])
c = [MAXV - 2 * N + 2 * i for i in range(1, N)] + [0]
add(N, 10 ** 8, c, [(i + 1, i, i) for i in range(1, N)])
# sets cheaper than lines, prices rising with the village number
c = [1000 + i for i in range(1, N + 1)]
add(N, 1000, c, weigh(graph_pairs(N, MAXM), 5000, 10 ** 6))
c = [1000 + N + 1 - i for i in range(1, N + 1)]
add(N, 1000, c, weigh(graph_pairs(N, 30000, False), 5000, 10 ** 6))
# many small groups
c = prices(N, 1000, 5000, 0.1)
add(N, disc(c, "rand"), c, weigh(comps_pairs(N, 6), 1, 6000))
# lots of ties
c = prices(N, 1, 10, 0.01)
add(N, disc(c, "min"), c, weigh(graph_pairs(N, MAXM), 1, 10))
# deep random tree, no discount
c = prices(N, 1, 10 ** 6, 0.0)
add(N, 0, c, weigh(graph_pairs(N, N - 1, True, 0.9), 1, 10 ** 6))
# a star
c = prices(N, 10 ** 5, 10 ** 6, 0.001)
add(N, disc(c, "half"), c, weigh([(1, i) for i in range(2, N + 1)], 1, 10 ** 6))
# mixed: sets and lines of similar cost
c = prices(N, 5000, 20000, 0.003)
add(N, disc(c, "rand"), c, weigh(graph_pairs(N, 70000, False), 1, 20000))
c = prices(N, 10 ** 8, MAXV, 0.0005)
add(N, disc(c, "min"), c, weigh(graph_pairs(N, MAXM), 1, MAXV))
# a random tree whose lines get dearer in the order the villages hang on, each new village written first:
# Kruskal joins one new village to the big group every time (a relabel-by-scan merge rewrites the big group)
lab = list(range(1, N + 1))
random.shuffle(lab)
es = [(lab[i], lab[int(rnd() * i)], i) for i in range(1, N)]
c = [1000000 + ri(1, 999999) for _ in range(N)]
c[lab[0] - 1] = 0
add(N, 1000000, c, es)

os.makedirs("tests", exist_ok=True)
total = 0
for i, t in enumerate(tests, 1):
    assert len(t) <= 3_300_000
    total += len(t)
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
assert total <= 40_000_000
