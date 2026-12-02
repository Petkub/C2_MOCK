# Writes tests/NN.in for this problem. Samples first (01..04, 05 is a hidden ordinary test), then hidden tests.
import os, random

random.seed(17506)
rnd = random.random
NMAX, CMAX = 100000, 10 ** 9
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def shuffle(a):
    for i in range(len(a) - 1, 0, -1):
        j = int(rnd() * (i + 1))
        a[i], a[j] = a[j], a[i]
    return a


def add(n, cost, edges):
    assert 1 <= n <= NMAX and len(cost) == n and len(edges) == n - 1
    assert all(1 <= x <= CMAX for x in cost)
    par = list(range(n + 1))                 # DSU: the edges must form a tree

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for u, v in edges:
        assert 1 <= u <= n and 1 <= v <= n and u != v
        a, b = find(u), find(v)
        assert a != b
        par[a] = b
    s = [f"{n}\n", " ".join(map(str, cost)) + "\n"]
    s += [f"{u} {v}\n" for u, v in edges]
    tests.append("".join(s))


def case(n, edges, cost, root=None):
    """random labels (spot `root` of the build becomes spot 1 if given), random edge order and direction"""
    perm = shuffle(list(range(1, n + 1)))
    if root is not None:
        k = perm.index(1)
        perm[k], perm[root - 1] = perm[root - 1], perm[k]
    new_cost = [0] * n
    for v in range(1, n + 1):
        new_cost[perm[v - 1] - 1] = cost[v - 1]
    es = [(perm[u - 1], perm[v - 1]) if rnd() < 0.5 else (perm[v - 1], perm[u - 1]) for u, v in edges]
    add(n, new_cost, shuffle(es))


# ---- tree shapes (vertex 1 .. n, edges (parent, child))
def rand_tree(n, spread=None):
    """parent of v is a random earlier vertex (spread: only among the last `spread` ones -> deep tree)"""
    return [(ri(1 if spread is None else max(1, v - spread), v - 1), v) for v in range(2, n + 1)]


def path(n):
    return [(v - 1, v) for v in range(2, n + 1)]


def star(n):
    return [(1, v) for v in range(2, n + 1)]


def spider(n, hub_deg):
    """hub 1 with hub_deg children; the other vertices hang under random children (legs of length 2-3)"""
    e = [(1, v) for v in range(2, hub_deg + 2)]
    for v in range(hub_deg + 2, n + 1):
        e.append((ri(2, v - 1) if rnd() < 0.3 else ri(2, hub_deg + 1), v))
    return e


def broom(n, handle):
    """a path of `handle` vertices, all other vertices are leaves of its last vertex"""
    return path(handle) + [(handle, v) for v in range(handle + 1, n + 1)]


def two_hubs(n, gap):
    """hubs 1 and 2 joined by a path of `gap` vertices, the rest split between the two hubs as leaves"""
    e, prev = [], 1
    for v in range(3, gap + 3):
        e.append((prev, v))
        prev = v
    e.append((prev, 2))
    rest = list(range(gap + 3, n + 1))
    for i, v in enumerate(rest):
        e.append((1 if i % 2 == 0 else 2, v))
    return e


def hub_and_tree(n, hub_deg):
    """a random tree on the first n - hub_deg vertices, then hub_deg leaves on one random vertex of it"""
    m = n - hub_deg
    e = rand_tree(m)
    h = ri(1, m)
    return e + [(h, v) for v in range(m + 1, n + 1)]


def caterpillar(n):
    """a spine of n / 2 vertices, each with one leaf"""
    k = n // 2
    return path(k) + [(v - k, v) for v in range(k + 1, n + 1)]


def costs(n, lo, hi):
    return [ri(lo, hi) for _ in range(n)]


def hub_costs(n, hub_list, lo, hi, hub_lo, hub_hi):
    c = costs(n, lo, hi)
    for h in hub_list:
        c[h - 1] = ri(hub_lo, hub_hi)
    return c


# ---- samples
add(10, [3, 6, 1, 6, 1, 6, 7, 5, 9, 4],
    [(1, 2), (2, 3), (3, 4), (2, 5), (1, 6), (3, 7), (3, 8), (3, 9), (5, 10)])
add(8, [5, 4, 2, 3, 2, 3, 7, 6], [(1, 2), (1, 3), (3, 4), (2, 5), (3, 6), (3, 7), (3, 8)])
add(5, [9, 2, 1, 9, 6], [(1, 2), (1, 3), (2, 4), (3, 5)])
add(7, [6, 1, 4, 7, 3, 5, 5], [(1, 2), (1, 3), (2, 4), (2, 5), (2, 6), (3, 7)])
# ---- hidden, ordinary
case(12, rand_tree(12, 3), costs(12, 1, 20))

# ---- small hidden tests (checked by brute force)
add(1, [ri(1, CMAX)], [])
add(2, [7, 3], [(2, 1)])
# spot 1 is a leaf, its neighbour is expensive: the cheapest staff spot is two paths away from spot 1
case(5, [(1, 2), (2, 3), (3, 4), (4, 5)], [9, 9, 1, 9, 9], root=1)
case(16, rand_tree(16, 2), costs(16, 1, 10))
case(300, rand_tree(300), costs(300, 1, 100))
case(2000, rand_tree(2000, 4), costs(2000, 1, 1000))
case(3000, spider(3000, 600), hub_costs(3000, [1], 1, 50, 100, 2000))
case(5000, caterpillar(5000), costs(5000, 1, 20))

# ---- middle-sized hidden tests (no big hub)
M = 30000
case(M, caterpillar(M), costs(M, 1, CMAX))
case(M, rand_tree(M), costs(M, 1, CMAX))
case(M, rand_tree(M, 2), [ri(1, 3) * 10 ** 8 for _ in range(M)])
case(M, path(M), [CMAX] * M)

# ---- big hidden tests (spot 1 is random unless stated)
N = NMAX
BIG = (10 ** 9 - 10 ** 6, 10 ** 9)
# big hubs: a vertex of degree 50 000 or more in each
case(N, star(N), hub_costs(N, [1], 1, CMAX, 1, CMAX))
case(N, star(N), hub_costs(N, [1], *BIG, CMAX, CMAX))                   # a leaf is cheaper than the centre
case(N, star(N), costs(N, 1, 1000), root=2)                              # spot 1 is a leaf of the star
case(N, spider(N, 60000), hub_costs(N, [1], *BIG, *BIG))
case(N, spider(N, 70000), hub_costs(N, [1], 1, CMAX, CMAX, CMAX))
case(N, spider(N, 65000), costs(N, 1, 10))
case(N, spider(N, 80000), costs(N, *BIG), root=ri(2, 80001))           # spot 1 is a leg next to the hub
case(N, broom(N, 30000), costs(N, *BIG))
case(N, broom(N, 5), hub_costs(N, [5], 1, 1000, CMAX, CMAX))
case(N, two_hubs(N, 3), hub_costs(N, [1, 2], *BIG, CMAX, CMAX))
case(N, two_hubs(N, 1), costs(N, 1, 1000))
case(N, hub_and_tree(N, 65000), costs(N, *BIG))
case(N, hub_and_tree(N, 70000), costs(N, 1, 1000))
case(N, hub_and_tree(N, 60000), costs(N, 1, 100), root=1)
# no big hub
case(N, rand_tree(N), costs(N, *BIG))
case(N, path(N), costs(N, *BIG))
# spot 1 is a leaf whose neighbour is expensive (the cheapest choice covers spot 1 from two paths away)
e = rand_tree(N - 2, 4)
e = [(u + 2, v + 2) for u, v in e] + [(1, 2), (2, 3)]
c = costs(N, *BIG)
c[0], c[1], c[2] = CMAX, CMAX, 1
case(N, e, c, root=1)

os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
