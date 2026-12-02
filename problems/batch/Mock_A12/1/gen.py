# Writes tests/NN.in for this problem. Samples first (01..04), then hidden tests (05 is an ordinary one).
# A test is N, M, K and the roads (u, v, w). Big tests have M = 100 000 (about 2 MB each).
# In most big tests the tree roads get more expensive in the order their villages join, so one group grows village
# by village (a connectivity check by DFS, or a DSU without path compression and union by size, walks it often).
# Traps in the hidden tests: totals far above 2^31; villages that cannot all be connected while the number of groups
# is at most K + 1 (a Kruskal that stops after N - 1 - K roads misses it), also with K >= N - 1; the most expensive
# listed roads parallel to cheap ones (freeing them first is useless); a long chain that makes a DSU without path
# compression and without union by size walk the whole chain on every road (both orientations of the roads).
import os, random

random.seed(4812)
rnd = random.random
MAXN, MAXM, MAXW = 100000, 100000, 10 ** 9
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def add(n, k, edges, shuffle=True):
    m = len(edges)
    assert 1 <= n <= MAXN and 0 <= m <= MAXM and 0 <= k <= n
    if shuffle:
        edges = edges[:]
        for i in range(m - 1, 0, -1):
            j = int(rnd() * (i + 1))
            edges[i], edges[j] = edges[j], edges[i]
    out = [f"{n} {m} {k}\n"]
    for u, v, w in edges:
        assert 1 <= u <= n and 1 <= v <= n and u != v and 1 <= w <= MAXW
        out.append(f"{u} {v} {w}\n")
    tests.append("".join(out))


def wrand(lo=1, hi=MAXW):
    return lambda: ri(lo, hi)


def tree_edges(verts, w, deep=False, grow=True):
    """a random spanning tree over the list verts (deep: each vertex hangs on one of the few previous ones);
    grow: the tree roads get cheaper the earlier their vertex joins, so one group grows village by village"""
    es = []
    ws = [w() for _ in range(len(verts) - 1)]
    if grow:
        ws.sort()
    for i in range(1, len(verts)):
        p = i - 1 - int(rnd() * min(i, 3)) if deep else int(rnd() * i)
        a, b, c = verts[i], verts[p], ws[i - 1]
        es.append((a, b, c) if rnd() < 0.5 else (b, a, c))
    return es


def extra_edges(verts, cnt, w):
    es = []
    L = len(verts)
    for _ in range(cnt):
        a = verts[int(rnd() * L)]
        b = verts[int(rnd() * L)]
        while b == a:
            b = verts[int(rnd() * L)]
        es.append((a, b, w()))
    return es


def perm(n):
    p = list(range(1, n + 1))
    random.shuffle(p)
    return p


def connected(n, m, w, deep=False, grow=True):
    vs = perm(n)
    es = tree_edges(vs, w, deep, grow)
    return es + extra_edges(vs, m - len(es), w)


def groups(n, m, c, w):
    """c groups (each connected), no road between groups; group sizes random"""
    vs = perm(n)
    cuts = sorted(set(ri(1, n - 1) for _ in range(c - 1)))
    while len(cuts) < c - 1:
        cuts = sorted(set(cuts + [ri(1, n - 1)]))
    parts, prev = [], 0
    for x in cuts + [n]:
        parts.append(vs[prev:x])
        prev = x
    es = []
    for p in parts:
        es += tree_edges(p, w)
    big = [p for p in parts if len(p) >= 2]
    tot = sum(len(p) for p in big)
    left = m - len(es)
    for i, p in enumerate(big):
        cnt = left if i == len(big) - 1 else left * len(p) // tot
        es += extra_edges(p, cnt, w)
        left -= cnt
        tot -= len(p)
    return es


def useless_heavy(n, m, k, w):
    """a connected network whose k most expensive roads are parallel copies of cheap tree roads"""
    vs = perm(n)
    es = tree_edges(vs, w)
    es += extra_edges(vs, m - len(es) - k, w)
    for i in range(k):
        a, b, _ = es[int(rnd() * (n - 1))]
        es.append((b, a, MAXW - i))
    return es


def chain(n, m, flip):
    """roads v1-v2, v2-v3, ... (cheapest first) over n - 1 villages, then many roads between the first two
    villages of the chain, then the last village joins with the most expensive road"""
    vs = perm(n)
    es = []
    for i in range(n - 2):
        a, b = vs[i], vs[i + 1]
        es.append((b, a, i + 1) if flip else (a, b, i + 1))
    base = n
    for i in range(m - (n - 2) - 1):
        a, b = vs[ri(0, 2)], vs[ri(3, 5)]
        es.append((b, a, base + i) if flip else (a, b, base + i))
    es.append((vs[n - 1], vs[ri(0, n - 2)], MAXW))
    return es


# samples
add(5, 1, [(1, 2, 10), (1, 3, 20), (2, 3, 19), (2, 4, 12), (2, 5, 6), (3, 5, 17), (4, 5, 15)], False)
add(6, 2, [(1, 3, 5), (1, 6, 28), (2, 4, 11), (2, 6, 9), (3, 5, 27), (4, 5, 20), (4, 6, 14), (5, 6, 21)], False)
add(6, 1, [(1, 3, 27), (2, 3, 4), (2, 5, 9), (3, 5, 7)], False)
add(7, 3, [(1, 2, 35), (1, 5, 27), (1, 7, 4), (2, 5, 40), (2, 6, 8), (2, 7, 22), (3, 5, 9), (4, 5, 17),
           (4, 6, 50), (6, 7, 31)], False)
# hidden: small (brute force over every set of roads)
add(8, 2, connected(8, 12, wrand(1, 60), grow=False))
add(1, 1, [])
add(2, 2, [])
add(8, 0, connected(8, 14, wrand(1, 100), grow=False))
add(7, 6, connected(7, 12, wrand(1, 100)))
add(8, 1, groups(8, 10, 2, wrand(1, 100)))
add(7, 2, useless_heavy(7, 14, 2, wrand(1, 50)))
add(9, 3, connected(9, 16, wrand(1, 5), grow=False))
# hidden: medium (brute force by Prim)
add(2000, 37, connected(2000, 6000, wrand(), grow=False))
add(3000, 5, groups(3000, 3000, 3, wrand()))
add(5000, 5000, connected(5000, 10000, wrand()))
# hidden: big
add(MAXN, 0, connected(MAXN, MAXM, wrand()))
add(MAXN, 1, connected(MAXN, MAXM, wrand(), deep=True))
add(50000, 1000, connected(50000, MAXM, wrand(), grow=False))
add(20000, 20000 - 2, connected(20000, MAXM, wrand()))
add(MAXN, 50000, connected(MAXN, MAXM, wrand(MAXW // 2, MAXW), deep=True))
add(MAXN, 1, groups(MAXN, MAXM, 2, wrand()))
add(MAXN, 0, connected(MAXN - 1, MAXM, wrand()))                    # the last village has no road
add(MAXN, MAXN, groups(MAXN, MAXM, 2, wrand()))
add(50000, 777, chain(50000, MAXM, False))
add(50000, 777, chain(50000, MAXM, True))
add(MAXN, 3, connected(MAXN, MAXM, lambda: MAXW))
add(50000, 10, connected(50000, MAXM, wrand(1, 3)))
add(50000, 1000, useless_heavy(50000, MAXM, 1000, wrand(1, 10 ** 6)))
vs = perm(MAXN)
ws = sorted(ri(1, MAXW) for _ in range(MAXN))
add(MAXN, MAXN - 2, [(vs[i], vs[i + 1], ws[i]) for i in range(MAXN - 1)] + [(vs[0], vs[-1], ws[-1])])
add(MAXN, 7, [(vs[0], vs[i], ri(1, MAXW)) for i in range(1, MAXN)] + extra_edges(vs, 1, wrand()))
add(30000, 29000, connected(30000, MAXM, wrand(), deep=True))

for t in tests:
    assert t.endswith("\n") and "  " not in t and " \n" not in t
os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
