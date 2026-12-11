# Writes tests/NN.in for this problem. Samples first (01..04, 05 is a hidden ordinary test), then hidden tests.
import os, random

random.seed(17303)
rnd = random.random
NMAX, MMAX, QMAX, DMAX = 100000, 150000, 100000, 10 ** 9
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def shuffle(a):
    for i in range(len(a) - 1, 0, -1):
        j = int(rnd() * (i + 1))
        a[i], a[j] = a[j], a[i]
    return a


def relabel(n, edges, meet):
    """random names for the spots and random order of the paths"""
    perm = shuffle(list(range(1, n + 1)))
    edges = [(perm[u - 1], perm[v - 1]) if rnd() < 0.5 else (perm[v - 1], perm[u - 1]) for u, v in edges]
    return shuffle(edges), shuffle([perm[p - 1] for p in meet])


def add(n, edges, meet, qs):
    m, k, q = len(edges), len(meet), len(qs)
    assert 1 <= n <= NMAX and 0 <= m <= MMAX and 1 <= k <= n and 1 <= q <= QMAX
    assert len(set(meet)) == k and all(1 <= p <= n for p in meet)
    assert all(1 <= u <= n and 1 <= v <= n and u != v for u, v in edges)
    assert len({u * (n + 1) + v if u < v else v * (n + 1) + u for u, v in edges}) == m      # no repeated pair
    assert all(0 <= d <= DMAX for d in qs)
    s = [f"{n} {m} {k} {q}\n", " ".join(map(str, meet)) + "\n"]
    s += [f"{u} {v}\n" for u, v in edges]
    s.append(" ".join(map(str, qs)) + "\n")
    tests.append("".join(s))


def queries(q, top, big=0.05):
    """d mostly in [0, top], some up to 10^9"""
    out = []
    for _ in range(q):
        x = rnd()
        if x < big:
            out.append(ri(top + 1, DMAX) if rnd() < 0.5 else DMAX)
        else:
            out.append(ri(0, top))
    return out


def rand_graph(n, m, extra=()):
    """m distinct random pairs (plus the given ones)"""
    seen = set()
    edges = []
    for u, v in extra:
        key = u * (n + 1) + v if u < v else v * (n + 1) + u
        if u != v and key not in seen:
            seen.add(key)
            edges.append((u, v))
    while len(edges) < m:
        u, v = 1 + int(rnd() * n), 1 + int(rnd() * n)
        key = u * (n + 1) + v if u < v else v * (n + 1) + u
        if u == v or key in seen:
            continue
        seen.add(key)
        edges.append((u, v))
    return edges


def rand_tree(n, spread=None):
    """parent of v is a random earlier vertex (spread: only among the last `spread` ones -> deep tree)"""
    edges = []
    for v in range(2, n + 1):
        lo = 1 if spread is None else max(1, v - spread)
        edges.append((ri(lo, v - 1), v))
    return edges


def pick_meet(n, k, pool=None):
    pool = list(range(1, n + 1)) if pool is None else list(pool)
    if k * 3 >= len(pool):
        return shuffle(pool)[:k]
    s = set()
    while len(s) < k:
        s.add(pool[int(rnd() * len(pool))])
    return sorted(s)


def case(n, edges, meet, q, top, big=0.05, keep=False):
    if not keep:
        edges, meet = relabel(n, edges, meet)
    add(n, edges, meet, queries(q, top, big))


# ---- samples (every spot reaches a meeting point)
add(6, [(1, 2), (2, 3), (3, 4), (2, 5), (5, 6), (4, 6)], [1, 4], [1, 0, 2])
add(5, [(1, 2), (2, 3), (3, 4), (4, 5)], [3], [1, 2, 0, 4])
add(5, [(1, 2), (2, 3), (3, 4), (4, 1), (4, 5)], [5], [1, 0, 3, 2])
add(4, [(1, 2), (2, 3), (2, 4)], [3, 4], [1, 2, 0])
# ---- hidden, ordinary
add(12, [(1, 2), (2, 3), (3, 4), (4, 1), (4, 5), (5, 6), (6, 7), (7, 8), (8, 9), (9, 10), (10, 11),
         (11, 12), (12, 6), (3, 9)], [2, 11], [0, 1, 2, 3, 4, 2])

# ---- small hidden tests (checked by brute force): some spots cannot reach any meeting point
add(1, [], [1], [0, 1, 7, DMAX])
add(2, [], [2], [0, 1, DMAX])
add(5, [(1, 2), (2, 3)], [5], [0, 1, 2, 3, 4, 5, 6, DMAX])
for n, m, k, q in ((10, 8, 2, 20), (30, 25, 3, 40), (60, 50, 1, 60), (200, 150, 5, 200),
                   (1000, 900, 20, 1000), (2000, 2600, 3, 2000), (2000, 1200, 100, 2000)):
    case(n, rand_graph(n, m), pick_meet(n, k), q, 12, 0.1)
case(1500, rand_tree(1500, 3), pick_meet(1500, 2), 1500, 900, 0.1)
# two parts: the second one has no meeting point
case(3000, rand_tree(1500, 5) + [(u + 1500, v + 1500) for u, v in rand_tree(1500, 5)], pick_meet(1500, 4),
     3000, 400, 0.1)


# ---- big hidden tests
def zoo_grid(r, c, keep):
    """grid of spots, each grid path kept with probability `keep`"""
    edges = []
    for i in range(r):
        for j in range(c):
            v = i * c + j + 1
            if j + 1 < c and rnd() < keep:
                edges.append((v, v + 1))
            if i + 1 < r and rnd() < keep:
                edges.append((v, v + c))
    return edges


N, Q = NMAX, QMAX
case(N, rand_graph(N, MMAX), pick_meet(N, 20000), Q, 12)                  # random, some isolated spots
case(N, rand_graph(N, 120000), pick_meet(N, 50000), Q, 6)
case(N, rand_tree(N), pick_meet(N, 10000), Q, 15)
case(N, rand_tree(N, 4), pick_meet(N, 5000), Q, 120)                     # deep tree
case(N, zoo_grid(250, 400, 0.75), pick_meet(N, 10000), Q, 40)
case(N, zoo_grid(100, 1000, 0.7), pick_meet(N, 8000, range(1, 50001)), Q, 600)   # meeting points in the top half
# paths of 100 spots: odd paths have meeting points, even paths have none
edges = [(b * 100 + i + 1, b * 100 + i + 2) for b in range(1000) for i in range(99)]
meet = [b * 100 + ri(1, 100) for b in range(0, 1000, 2) for _ in range(30)]
case(N, edges, sorted(set(meet)), Q, 99)
# one long path, meeting points listed from the far end towards spot 1
meet = list(range(N, 0, -10))
add(N, [(i, i + 1) for i in range(1, N)], meet, queries(Q, 6))
case(N, [(i, i + 1) for i in range(1, N)], [1], Q, N, 0.02)              # one meeting point at the end
case(N, [(1, v) for v in range(2, N + 1)], list(range(2, N + 1, 2)), Q, 2)   # star, meeting points on leaves
case(N, rand_graph(N, 75000), pick_meet(N, 30000), Q, 5)                 # many isolated spots
case(N, rand_graph(N, MMAX), list(range(1, N + 1)), Q, 3)                # every spot is a meeting point
# dense club of 300 spots + a long tail
club = [(i, j) for i in range(1, 301) for j in range(i + 1, 301)]
tail = [(300 + i, 301 + i) for i in range(N - 300)]
tail[0] = (ri(1, 300), 301)
case(N, club + tail, list(range(1, 301)) + list(range(320, N + 1, 20)), Q, 25)
# a big part with meeting points and a big part without
case(N, rand_graph(60000, 90000) + [(u + 60000, v + 60000) for u, v in rand_graph(40000, 55000)],
     pick_meet(60000, 15000), Q, 8, 0.2)
# one big connected part, a few thousand meeting points: a BFS from every meeting point walks the whole part each time
case(N, rand_graph(N, MMAX), pick_meet(N, 5000), Q, 10)
case(N, zoo_grid(200, 500, 0.72), pick_meet(N, 4000), Q, 60)

os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
