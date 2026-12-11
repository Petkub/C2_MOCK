# Writes tests/NN.in for this problem. Samples first (01..04, 05 is a hidden ordinary test), then hidden tests.
import os, random

random.seed(17704)
rnd = random.random
NMAX, MMAX, QMAX, KSUM, WMAX = 1000, 100000, 50000, 200000, 10 ** 9
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def shuffle(a):
    for i in range(len(a) - 1, 0, -1):
        j = int(rnd() * (i + 1))
        a[i], a[j] = a[j], a[i]
    return a


def add(n, edges, *group_sets):
    """one test per group set, all on the same cottages and links"""
    m = len(edges)
    assert 2 <= n <= NMAX and 1 <= m <= MMAX
    us, vs, ws = zip(*edges)
    assert 1 <= min(us) and max(us) <= n and 1 <= min(vs) and max(vs) <= n and 1 <= min(ws) and max(ws) <= WMAX
    assert not any(u == v for u, v in zip(us, vs))
    assert len({u * (n + 1) + v if u < v else v * (n + 1) + u for u, v in zip(us, vs)}) == m    # no repeated pair
    links = "".join([f"{u} {v} {w}\n" for u, v, w in edges])
    for groups in group_sets:
        q = len(groups)
        assert 1 <= q <= QMAX
        assert all(2 <= len(g) <= n and len(set(g)) == len(g) and all(1 <= x <= n for x in g) for g in groups)
        assert sum(len(g) for g in groups) <= KSUM
        tests.append(f"{n} {m} {q}\n" + links + "".join([f"{len(g)} " + " ".join(map(str, g)) + "\n" for g in groups]))


def case(n, edges, *group_sets):
    """random names for the cottages, random order and direction of the links"""
    perm = shuffle(list(range(1, n + 1)))
    edges = [(perm[u - 1], perm[v - 1], w) if rnd() < 0.5 else (perm[v - 1], perm[u - 1], w) for u, v, w in edges]
    add(n, shuffle(edges), *[[[perm[x - 1] for x in g] for g in groups] for groups in group_sets])


class Graph:
    """links on cottages 1..n without repeated pairs"""

    def __init__(self, n):
        self.n, self.seen, self.edges = n, set(), []

    def link(self, u, v, w):
        key = u * (self.n + 1) + v if u < v else v * (self.n + 1) + u
        if u == v or key in self.seen:
            return False
        self.seen.add(key)
        self.edges.append((u, v, w))
        return True

    def tree(self, lo, hi, wf, spread=None):
        """a random tree on lo..hi (spread: parent among the last `spread` ones -> deep tree)"""
        for v in range(lo + 1, hi + 1):
            a = lo if spread is None else max(lo, v - spread)
            self.link(ri(a, v - 1), v, ri(*wf))

    def extra(self, lo, hi, cnt, wf):
        """cnt more random links inside lo..hi (the loop of link() written out: it makes most of the links)"""
        n1, seen, edges, r = self.n + 1, self.seen, self.edges, rnd
        size, (wlo, whi) = hi - lo + 1, wf
        wsize = whi - wlo + 1
        goal = len(edges) + cnt
        while len(edges) < goal:
            u, v = lo + int(r() * size), lo + int(r() * size)
            key = u * n1 + v if u < v else v * n1 + u
            if u == v or key in seen:
                continue
            seen.add(key)
            edges.append((u, v, wlo + int(r() * wsize)))

    def across(self, parts, cnt, wf):
        """cnt random links between two different parts (parts: list of (lo, hi))"""
        goal = len(self.edges) + cnt
        while len(self.edges) < goal:
            a, b = ri(0, len(parts) - 1), ri(0, len(parts) - 1)
            if a != b:
                self.link(ri(*parts[a]), ri(*parts[b]), ri(*wf))


def wr(lo, hi):
    """a range of link ranges, drawn with ri()"""
    return (lo, hi)


def parts_of(sizes):
    out, lo = [], 1
    for s in sizes:
        out.append((lo, lo + s - 1))
        lo += s
    return out


def clusters(sizes, m, w_in, w_bridge, w_cross=None, cross=0, joined=True, spread=None):
    """dense parts joined in a chain by one bridge each (heavier than every link inside a part);
    `cross` more links between parts, heavier than the bridges; joined=False leaves the parts apart"""
    n = sum(sizes)
    g = Graph(n)
    parts = parts_of(sizes)
    for lo, hi in parts:
        g.tree(lo, hi, w_in, spread)
    if joined:
        for i in range(len(parts) - 1):
            g.link(ri(*parts[i]), ri(*parts[i + 1]), ri(*w_bridge))
    if cross:
        g.across(parts, cross, w_cross)
    room = m - len(g.edges)
    assert 0 <= room <= sum((hi - lo + 1) * (hi - lo) // 2 - (hi - lo) for lo, hi in parts)
    total = sum((hi - lo + 1) * (hi - lo) // 2 - (hi - lo) for lo, hi in parts)
    for lo, hi in parts:
        s = hi - lo + 1
        g.extra(lo, hi, room * (s * (s - 1) // 2 - (s - 1)) // total, w_in)
    while len(g.edges) < m:                       # rounding leftovers
        lo, hi = parts[ri(0, len(parts) - 1)]
        if hi > lo:
            g.link(ri(lo, hi), ri(lo, hi), ri(*w_in))
    return n, g.edges, parts


def groups(n, q, kmin, kmax, parts=None, spread=0.8, total=100000):
    """q groups of kmin..kmax cottages (members in random order); with parts, most groups take members
    from two parts, both parts getting at least two members when k >= 4"""
    out, left, r = [], total, rnd
    for i in range(q):
        need = kmin * (q - i - 1)
        k = min(ri(kmin, kmax), left - need, n)
        taken, g = set(), []
        if parts is not None and r() < spread:
            a = ri(0, len(parts) - 1)
            b = ri(0, len(parts) - 2)
            b += b >= a
            (alo, ahi), (blo, bhi) = parts[a], parts[b]
            while len(g) < k:
                lo, hi = (alo, ahi) if len(g) % 2 == 0 else (blo, bhi)
                if (len(g) >= 4 and r() < 0.3) or len(g) >= 2 * min(ahi - alo, bhi - blo):
                    lo, hi = 1, n
                x = lo + int(r() * (hi - lo + 1))
                if x not in taken:
                    taken.add(x)
                    g.append(x)
        else:
            lo, hi = (1, n) if parts is None else parts[ri(0, len(parts) - 1)]
            k = min(k, hi - lo + 1)
            if k * 3 >= hi - lo + 1:
                g = shuffle(list(range(lo, hi + 1)))[:k]
            while len(g) < k:
                x = lo + int(r() * (hi - lo + 1))
                if x not in taken:
                    taken.add(x)
                    g.append(x)
        left -= len(g)
        out.append(g)
    return out


# ---- samples (every group can be joined)
add(6, [(1, 2, 3), (3, 4, 8), (1, 3, 4), (4, 5, 2), (5, 6, 6), (4, 6, 7), (2, 5, 9)],
    [[2, 3], [4, 6, 5], [2, 6]])
add(5, [(1, 2, 10), (2, 3, 10), (3, 4, 1), (4, 5, 12), (2, 4, 15)], [[3, 4], [2, 4], [5, 1, 3]])
add(4, [(1, 2, 5), (2, 3, 2), (1, 4, 6), (3, 4, 7)], [[2, 3, 4]])
add(4, [(2, 3, 3), (1, 4, 7), (3, 4, 5)], [[1, 2]])
# ---- hidden, ordinary
add(6, [(6, 5, 19), (2, 1, 6), (2, 3, 8), (4, 6, 15), (4, 1, 10), (2, 4, 7), (2, 6, 3)], [[3, 5, 4], [3, 6, 1]])

# ---- small hidden tests (checked by brute force)
add(2, [(1, 2, WMAX)], [[1, 2], [2, 1]])
add(3, [(2, 3, 5)], [[1, 2], [2, 3], [3, 1, 2], [3, 2]])                        # cottage 1 has no link
n, e, p = clusters([4, 4], 10, wr(1, 9), wr(10, 10), joined=False)            # two parts, no link between
case(n, e, groups(n, 30, 2, 5, p, 0.5))
n, e, p = clusters([15, 15], 120, wr(1, 5), wr(5, 6), wr(5, 9), 10)            # many equal ranges
case(n, e, groups(n, 200, 2, 8, p))
n, e, p = clusters([30, 40, 30], 900, wr(1, 1000), wr(1001, 2000), wr(1500, 3000), 30, spread=3)
case(n, e, groups(n, 300, 2, 12, p))
n, e, p = clusters([50, 50], 1500, wr(1, 10 ** 6), wr(10 ** 6, 10 ** 6), joined=False)
case(n, e, groups(n, 300, 2, 10, p, 0.6))
g = Graph(1000)
g.tree(1, 1000, wr(1, WMAX), 1)                                                # one long path of cottages
case(1000, g.edges, groups(1000, 300, 2, 6))
n, e, p = clusters([20] * 10, 1500, wr(1, 10 ** 8), wr(10 ** 8 + 1, WMAX), wr(1, WMAX), 200)
case(n, e, groups(n, 400, 2, 20, p) + [list(range(1, n + 1))])

# ---- big hidden tests (N = 1000, M = 100 000, Q = 10 000, sum of K <= 180 000)
N, M, Q = NMAX, MMAX, 10000
n, e, p = clusters([500, 500], M, wr(1, 9 * 10 ** 8), wr(9 * 10 ** 8 + 1, WMAX))
case(n, e, groups(n, Q, 2, 18, p),
     groups(n, Q, 2, 2, p, 0.9, total=2 * Q),                                  # pairs only
     groups(n, 100, N, N))                                                     # everybody, 100 times
n, e, p = clusters([250] * 4, M, wr(1, 10 ** 6), wr(10 ** 6, 2 * 10 ** 6), wr(2 * 10 ** 6, 3 * 10 ** 6), 25000)
case(n, e, groups(n, Q, 2, 18, p))
n, e, p = clusters([300, 400, 300], M, wr(1, 5 * 10 ** 8), wr(5 * 10 ** 8, 6 * 10 ** 8), wr(5 * 10 ** 8, WMAX),
                   20000, spread=5)
case(n, e, groups(n, Q, 2, 18, p))
n, e, p = clusters([400, 300, 300], M, wr(1, 10 ** 6), wr(1, 1), joined=False)   # three parts, no link between
case(n, e, groups(n, Q, 2, 18, p, 0.6), groups(n, Q, 2, 18, p, 0.45))
n, e, p = clusters([250] * 4, M, wr(1, 100), wr(100, 100), wr(100, 200), 25000)  # bridges tie with inner links
case(n, e, groups(n, Q, 2, 18, p))
n, e, p = clusters([200] * 5, M, wr(1, 10 ** 6), wr(10 ** 6 + 1, 2 * 10 ** 6), wr(10 ** 6 + 1, WMAX), 10000)
case(n, e, groups(n, Q, 2, 18, p))
n, e, p = clusters([500, 500], M, wr(1, 10 ** 6), wr(10 ** 6, 10 ** 6), wr(10 ** 6, 10 ** 6), 30000, spread=2)
case(n, e, groups(n, Q, 2, 18, p))                                             # deep parts, many equal ranges
n, e, p = clusters([100] * 2 + [800], M, wr(1, 10 ** 6), wr(10 ** 6 + 1, 2 * 10 ** 6))
case(n, e, groups(n, Q, 2, 18, p))
n, e, p = clusters([500, 500], M, wr(1, 10 ** 6), wr(2 * 10 ** 6, 3 * 10 ** 6), wr(10 ** 6, 3 * 10 ** 6), 2000)
case(n, e, groups(n, Q, 4, 16, p, 1.0))
n, e, p = clusters([1000], M, wr(1, WMAX), wr(1, 1))                          # one random part
case(n, e, groups(n, Q, 2, 18), groups(n, Q, 2, 4, total=3 * Q))
g = Graph(N)
g.tree(1, N, wr(1, 10 ** 6), 1)                                                # a path, plus long useless links
g.extra(1, N, M - (N - 1), wr(10 ** 6 + 1, WMAX))
case(N, g.edges, groups(N, Q, 2, 18))
n, e, p = clusters([333, 333, 334], M, wr(1, WMAX // 2), wr(WMAX // 2 + 1, WMAX), joined=True)
case(n, e, groups(n, Q, 2, 18, p, 0.95))

# ---- largest Q (50 000 groups, sum of K = 200 000): every group takes members from two parts and the parts are
# joined only by bridges heavier than every link inside a part, so running Kruskal again per group reads almost all
# M links every time (Q * M = 5e9 steps)
Q5 = QMAX
n, e, p = clusters([500, 500], M, wr(1, 9 * 10 ** 8), wr(9 * 10 ** 8 + 1, WMAX))
case(n, e, groups(n, Q5, 2, 6, p, 1.0, total=KSUM))
n, e, p = clusters([250] * 4, M, wr(1, 10 ** 6), wr(10 ** 6 + 1, 2 * 10 ** 6))
case(n, e, groups(n, Q5, 2, 6, p, 1.0, total=KSUM))
n, e, p = clusters([100] * 10, 45000, wr(1, 5 * 10 ** 8), wr(5 * 10 ** 8 + 1, WMAX), spread=3)
case(n, e, groups(n, Q5, 2, 6, p, 1.0, total=KSUM))
n, e, p = clusters([333, 333, 334], 60000, wr(1, 10 ** 3), wr(10 ** 3, 10 ** 3))   # bridges tie with the heaviest inner links
case(n, e, groups(n, Q5, 2, 2, p, 1.0, total=2 * Q5))

os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
