# Writes tests/NN.in for this problem. Samples first (01..04, 05 is a hidden ordinary test), then hidden tests.
# Only random.random() is used (through ri), so every Python version writes the same bytes.
import os, random

random.seed(80618)
rnd = random.random
MAXN, MAXM, MAXW = 200000, 200000, 10 ** 9
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def shuffled(xs):
    xs = list(xs)
    for i in range(len(xs) - 1, 0, -1):
        j = ri(0, i)
        xs[i], xs[j] = xs[j], xs[i]
    return xs


def connected(n, edges):
    par = list(range(n))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    comps = n
    for a, b, _ in edges:
        a, b = find(a), find(b)
        if a != b:
            par[a] = b
            comps -= 1
    return comps == 1


def add(n, edges, relabel=True, shuffle=True):
    """n tents 0..n-1, paths (a, b, w) 0-based; tents are renumbered, paths shuffled and turned at random"""
    m = len(edges)
    assert 2 <= n <= MAXN and n - 1 <= m <= MAXM
    assert all(0 <= a < n and 0 <= b < n and a != b and 1 <= w <= MAXW for a, b, w in edges)
    assert connected(n, edges)
    perm = shuffled(range(n)) if relabel else list(range(n))
    if shuffle:
        edges = shuffled(edges)
    lines = [f"{n} {m}\n"]
    for a, b, w in edges:
        if relabel and rnd() < 0.5:
            a, b = b, a
        lines.append(f"{perm[a] + 1} {perm[b] + 1} {w}\n")
    tests.append("".join(lines))


def raw(n, edges):
    add(n, edges, relabel=False, shuffle=False)


def rand_tree(n):
    """random recursive tree: vertex i hangs below a random earlier vertex"""
    return [(i, ri(0, i - 1)) for i in range(1, n)]


def deep_tree(n, back):
    """long thin tree: vertex i hangs below one of the `back` vertices just before it"""
    return [(i, max(0, i - ri(1, back))) for i in range(1, n)]


def extra(n, k, local=0):
    out = []
    while len(out) < k:
        a = ri(0, n - 1)
        b = ri(0, n - 1) if not local else min(n - 1, max(0, a + ri(-local, local)))
        if a != b:
            out.append((a, b))
    return out


def weigh(pairs, lo, hi):
    return [(a, b, ri(lo, hi)) for a, b in pairs]


def tree_plus(n, m, lo, hi, tree=None):
    pairs = (tree or rand_tree(n)) + extra(n, m - (n - 1))
    return weigh(pairs, lo, hi)


def clusters(n, size, m):
    """tents in groups of `size` joined by weight-1 paths; between groups only weight-2 paths, which form long
    cycles over the groups (rings), so equal-weight swaps go around many groups"""
    edges = []
    g = n // size
    for c in range(g):
        base = c * size
        for i in range(1, size):
            edges.append((base + i, base + ri(0, i - 1), 1))
    ring = shuffled(range(g))
    for i in range(g):
        x, y = ring[i], ring[(i + 1) % g]
        edges.append((x * size + ri(0, size - 1), y * size + ri(0, size - 1), 2))
    while len(edges) < m:
        x, y = ri(0, g - 1), ri(0, g - 1)
        if x != y:
            edges.append((x * size + ri(0, size - 1), y * size + ri(0, size - 1), ri(2, 3)))
    return edges


def path_max_test(n, m, lo, hi):
    """random tree with weights in [lo, hi]; every extra path joins u, v with the largest weight on the tree path
    between them, or that weight + 1 (an exact tie or just too heavy)"""
    par = [-1] + [ri(0, i - 1) for i in range(1, n)]
    pw = [0] + [ri(lo, hi) for _ in range(1, n)]
    dep = [0] * n
    for i in range(1, n):
        dep[i] = dep[par[i]] + 1
    edges = [(i, par[i], pw[i]) for i in range(1, n)]
    while len(edges) < m:
        a, b = ri(0, n - 1), ri(0, n - 1)
        if a == b:
            continue
        x, y, mx = a, b, 0
        while x != y:
            if dep[x] < dep[y]:
                x, y = y, x
            mx = max(mx, pw[x])
            x = par[x]
        edges.append((a, b, min(MAXW, mx + (1 if rnd() < 0.4 else 0))))
    return edges


# ---- samples
raw(4, [(0, 1, 2), (0, 2, 4), (2, 3, 7), (1, 2, 2), (2, 3, 5), (1, 3, 6)])
raw(5, [(0, 1, 5), (1, 2, 5), (0, 2, 6), (2, 3, 1), (3, 0, 7), (3, 4, 10 ** 9), (1, 3, 8)])
raw(6, [(0, 1, 3), (2, 3, 1), (1, 2, 3), (3, 4, 2), (0, 2, 3), (4, 5, 2), (3, 5, 3), (1, 4, 4)])   # weight-3 triangle: each road in some plan, none in every plan
raw(7, [(2, 3, 5), (5, 6, 6), (4, 3, 9), (6, 4, 11), (3, 5, 12), (0, 3, 8), (3, 5, 12), (4, 6, 4), (1, 5, 12)])
# ---- hidden, ordinary
add(10, tree_plus(10, 18, 1, 4))

# ---- small hidden tests (checked by brute force)
raw(2, [(0, 1, 1)])
raw(2, [(0, 1, 3), (1, 0, 3), (0, 1, 5), (1, 0, 3), (0, 1, 7)])
raw(3, [(0, 1, MAXW), (1, 2, MAXW), (2, 0, MAXW)])
add(6, [(a, b, 7) for a in range(6) for b in range(a + 1, 6)])
add(50, tree_plus(50, 120, 1, 3))
e = tree_plus(200, 500, 1, 5)
add(200, e + e[:100])                                                       # 100 paths appear twice
add(1000, tree_plus(1000, 3000, 1, 10))
add(2000, tree_plus(2000, 5000, 1, MAXW))
add(1500, clusters(1500, 5, 3500))
add(3000, [(a, b, ri(MAXW - 1, MAXW)) for a, b in deep_tree(3000, 3) + extra(3000, 3000, 20)])
add(4000, path_max_test(4000, 8000, 1, 6))
add(5000, [(0, i, 5) for i in range(1, 5000)] + [(a, b, ri(5, 6)) for a, b in extra(5000, 5000) if a and b])

# ---- medium hidden test
add(3000, tree_plus(3000, 6000, 1, 1))                                      # every path weighs the same


def rising(n, m, band, local):
    """a long path whose weights rise slowly (equal within a band), plus extra paths that weigh as much as the
    heaviest path step they jump over, or 1 more (ties, but never a lighter shortcut)"""
    edges = [(i, i + 1, i // band + 1) for i in range(n - 1)]
    for a, b in extra(n, m - (n - 1), local):
        edges.append((a, b, max(a, b) // band + 1 + ri(0, 1)))
    return edges


# ---- big hidden tests (M = 200 000)
M = MAXM
add(MAXN, rising(MAXN, M, 1, 0), relabel=False)                              # one long path (+1 path)
add(9999, tree_plus(9999, M, 1, 3))
add(9999, tree_plus(9999, M, 1, 2))
add(9999, tree_plus(9999, M, 1, 10))
add(9999, [(a, b, w) for (a, b), w in zip(rand_tree(9999) + extra(9999, M - 9998), shuffled(range(1, M + 1)))])
t = deep_tree(99999, 5)
add(99999, [(a, b, w) for a, b in t for w in [a // 30 + ri(1, 3)] for _ in range(2)] + weigh(extra(99999, 2), 1, 9))
add(5000, tree_plus(5000, M, 1, 50))
add(9996, clusters(9996, 4, M))
side = 300
grid = [(r * side + c, r * side + c + 1) for r in range(side) for c in range(side - 1)] + \
       [(r * side + c, (r + 1) * side + c) for r in range(side - 1) for c in range(side)]
add(side * side, weigh(grid + extra(side * side, M - len(grid)), 1, 3))
add(100000, rising(100000, M, 4, 30))
add(30000, tree_plus(30000, M, 1, 3, deep_tree(30000, 50)))
e = tree_plus(9999, M, 1, 4, deep_tree(9999, 1000))
e.sort(key=lambda x: -x[2])
add(9999, e, shuffle=False)                                                 # heaviest paths first
add(20000, path_max_test(20000, M, 1, 50))
add(50000, weigh(deep_tree(50000, 30) + extra(50000, M - 49999, 40), 1, 2))

os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
