# Writes tests/NN.in for this problem. Samples first (01..04), then hidden tests (05 is an ordinary one).
# A test is N, M, S and the bridges in the order they are cut (bridge j on day j).
# Big tests have M = 200 000 (about 2.5 MB each).
# Traps in the hidden tests: bridges inside one group (cycles and parallel bridges: a group that is joined with
# itself counts its villages twice); many merges of groups that are already big; S = 2 and S = N; groups of about S
# villages; a long chain that makes a DSU without path compression and without union by size walk the whole chain
# on every bridge (both orientations of the bridges).
import os, random

random.seed(4913)
rnd = random.random
MAXN, MAXM = 200000, 200000
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def shuffle(a):
    for i in range(len(a) - 1, 0, -1):
        j = int(rnd() * (i + 1))
        a[i], a[j] = a[j], a[i]


def add(n, s, br, mix=True):
    """br: the bridges; mix: shuffle the order they are cut and flip their ends at random"""
    m = len(br)
    assert 2 <= s <= n <= MAXN and 1 <= m <= MAXM
    br = br[:]
    if mix:
        shuffle(br)
        br = [(b, a) if rnd() < 0.5 else (a, b) for a, b in br]
    out = [f"{n} {m} {s}\n"]
    for u, v in br:
        assert 1 <= u <= n and 1 <= v <= n and u != v
        out.append(f"{u} {v}\n")
    tests.append("".join(out))


def perm(n):
    p = list(range(1, n + 1))
    shuffle(p)
    return p


def rand_pairs(verts, cnt):
    L, es = len(verts), []
    for _ in range(cnt):
        a = verts[int(rnd() * L)]
        b = verts[int(rnd() * L)]
        while b == a:
            b = verts[int(rnd() * L)]
        es.append((a, b))
    return es


def tree(verts):
    return [(verts[i], verts[int(rnd() * i)]) for i in range(1, len(verts))]


def random_graph(n, m):
    return rand_pairs(list(range(1, n + 1)), m)


def tree_plus(n, m):
    vs = perm(n)
    es = tree(vs)
    return es + rand_pairs(vs, m - len(es))


def clusters(n, m, lo, hi):
    """groups of lo..hi villages (each a random tree plus extra bridges inside), no bridge between groups"""
    vs = perm(n)
    parts, i = [], 0
    while i < n:
        k = min(n - i, ri(lo, hi))
        parts.append(vs[i:i + k])
        i += k
    es = []
    for p in parts:
        es += tree(p)
    big = [p for p in parts if len(p) >= 2]
    while len(es) < m:
        es += rand_pairs(big[int(rnd() * len(big))], 1)
    return es


def doubled(n, m):
    """every bridge comes with a parallel copy (a random forest of pairs, each pair twice)"""
    vs = perm(n)
    es = []
    for a, b in tree(vs)[:m // 2]:
        es += [(a, b), (b, a)]
    return es


def chain(n, m, flip):
    """cut first: bridges between the first villages of a chain; cut last, in reverse: the chain v1-v2, v2-v3, ..."""
    vs = perm(n)
    ch = [(vs[i], vs[i + 1]) for i in range(n - 1)]
    ch.reverse()
    early = [(vs[ri(0, 2)], vs[ri(3, 5)]) for _ in range(m - len(ch))]
    br = early + ch
    if flip:
        br = [(b, a) for a, b in br]
    return br


# samples
add(7, 3, [(2, 6), (3, 6), (1, 6), (4, 5), (5, 6), (2, 3), (3, 5)], False)
add(8, 3, [(2, 4), (1, 3), (7, 8), (2, 6), (2, 3), (1, 8), (2, 8), (1, 2), (1, 7)], False)
add(5, 3, [(1, 5), (1, 4), (3, 5), (1, 4), (1, 3)], False)
add(6, 2, [(4, 6), (2, 4), (3, 6), (2, 5), (3, 4), (2, 3)], False)
# hidden: small (brute force rebuilds the groups every day)
add(9, 3, random_graph(9, 11))
add(2, 2, [(1, 2)])
add(5, 5, random_graph(5, 6))
add(12, 3, doubled(12, 20))
add(30, 4, random_graph(30, 40))
add(200, 10, tree_plus(200, 300))
add(50, 7, random_graph(50, 500))
add(300, 3, tree(perm(300))[:250])
add(300, 2, random_graph(300, 400))
# hidden: medium
add(3000, 50, random_graph(3000, 5000))
add(2000, 2000, tree_plus(2000, 4000))
# hidden: big
add(MAXN, 2, random_graph(MAXN, MAXM))
add(MAXN, 3, random_graph(MAXN, MAXM))
add(MAXN, 10, tree_plus(MAXN, MAXM))
add(100000, 100, random_graph(100000, MAXM))
add(100000, 50000, random_graph(100000, MAXM))
add(MAXN, MAXN, tree_plus(MAXN, MAXM))
add(MAXN, 1000, tree_plus(MAXN, MAXM))
vs = perm(MAXN)
add(MAXN, 5, [(vs[i], vs[i + 1]) for i in range(MAXN - 1)])                 # a path, cut in random order
add(MAXN, 7, [(vs[i], vs[i + 1]) for i in range(MAXN - 1)], False)          # a path, cut from one end
add(MAXN, 2, [(vs[0], vs[i]) for i in range(1, MAXN)] + rand_pairs(vs, 1))  # a star
add(100000, 3, chain(100000, MAXM, False), False)
add(100000, 3, chain(100000, MAXM, True), False)
add(100000, 4, doubled(100000, MAXM))
add(MAXN, 20, clusters(MAXN, MAXM, 15, 25))
add(100000, 2, random_graph(100000, MAXM))

for t in tests:
    assert t.endswith("\n") and "  " not in t and " \n" not in t
os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
