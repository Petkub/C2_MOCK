# Writes tests/NN.in for this problem. Samples first (01..05), then hidden tests.
import os, random

random.seed(31403)
MAXN, MAXQ = 100000, 100000
tests = []
rnd = random.random


def ri(a, b):
    """random integer in [a, b] (only rnd(), so every Python version gives the same tests)"""
    return a + int(rnd() * (b - a + 1))


def add(n, edges, qs):
    assert 2 <= n <= MAXN and len(edges) == n - 1 and 1 <= len(qs) <= MAXQ
    p = list(range(n + 1))                     # the paths must join all cottages into one tree

    def find(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x
    for u, v in edges:
        assert 1 <= u <= n and 1 <= v <= n and u != v
        a, b = find(u), find(v)
        assert a != b
        p[a] = b
    es, As, Bs = zip(*qs)
    assert 1 <= min(es) and max(es) <= n - 1
    assert 1 <= min(As) and max(As) <= n and 1 <= min(Bs) and max(Bs) <= n
    tests.append(f"{n} {len(qs)}\n" + "".join(f"{u} {v}\n" for u, v in edges)
                 + "".join(f"{e} {a} {b}\n" for e, a, b in qs))


# trees as parent lists: par[i] < i for i = 2..n (vertex 1 is the top), turned into edges by out()
def t_random(n):
    return [0, 0] + [ri(1, i - 1) for i in range(2, n + 1)]


def t_deep(n, k):
    """mostly a long chain: each vertex hangs under one of the k previous vertices"""
    return [0, 0] + [ri(max(1, i - k), i - 1) for i in range(2, n + 1)]


def t_path(n):
    return [0, 0] + [i - 1 for i in range(2, n + 1)]


def t_star(n):
    return [0, 0] + [1] * (n - 1)


def t_caterpillar(n, spine):
    """a chain 1..spine, the other vertices hang on random chain vertices"""
    return [0, 0] + [i - 1 if i <= spine else ri(1, spine) for i in range(2, n + 1)]


def t_binary(n):
    return [0, 0] + [i // 2 for i in range(2, n + 1)]


def t_broom(n, handle):
    """a chain 1..handle, then every other vertex hangs under the last chain vertex"""
    return [0, 0] + [i - 1 if i <= handle else handle for i in range(2, n + 1)]


def out(par, label="shuffle", order="random", shuffle_edges=True):
    """edges of the tree; label: 'keep' (1 on top, numbers grow downwards), 'shuffle' (random, 1 stays somewhere),
    'reverse' (deeper vertices get smaller numbers); order: 'parent' (parent first), 'child', 'random'"""
    n = len(par) - 1
    if label == "keep":
        lab = list(range(n + 1))
    elif label == "reverse":
        lab = [0] + list(range(n, 0, -1))
    else:
        perm = list(range(1, n + 1))
        random.shuffle(perm)
        lab = [0] + perm
    edges = []
    for i in range(2, n + 1):
        u, v = lab[par[i]], lab[i]
        if order == "child" or (order == "random" and rnd() < 0.5):
            u, v = v, u
        edges.append((u, v))
    if shuffle_edges:
        random.shuffle(edges)
    return edges


def depths(n, edges):
    adj = [[] for _ in range(n + 1)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    dep = [-1] * (n + 1)
    dep[1] = 0
    st = [1]
    while st:
        u = st.pop()
        for v in adj[u]:
            if dep[v] < 0:
                dep[v] = dep[u] + 1
                st.append(v)
    return dep


def queries(n, edges, q, mode="random"):
    """mode 'random'; 'deep' (closed path near the top, a far below: walking up from a is long);
    'near' (a or b next to the closed path); 'same' (a = b)"""
    qs = []
    if mode == "deep":
        dep = depths(n, edges)
        by = sorted(range(1, n + 1), key=lambda x: dep[x])
        top = [i for i, (u, v) in enumerate(edges, 1) if min(dep[u], dep[v]) < 50]
        low = by[-max(1, n // 10):]
        for _ in range(q):
            e = top[int(rnd() * len(top))]
            a = low[int(rnd() * len(low))]
            b = 1 + int(rnd() * n) if rnd() < 0.5 else low[int(rnd() * len(low))]
            qs.append((e, a, b))
        return qs
    for _ in range(q):
        e = 1 + int(rnd() * (n - 1))
        a, b = 1 + int(rnd() * n), 1 + int(rnd() * n)
        if mode == "near":
            u, v = edges[e - 1]
            a = u if rnd() < 0.5 else v
            if rnd() < 0.5:
                b = v if a == u else u
        elif mode == "same":
            b = a
        qs.append((e, a, b))
    return qs


# samples (01..04) and one more ordinary test (05)
add(7, [(1, 2), (1, 3), (2, 4), (2, 5), (3, 6), (6, 7)], [(2, 4, 3), (4, 5, 1), (1, 6, 3)])
add(6, [(1, 2), (1, 3), (1, 4), (4, 5), (4, 6)], [(3, 5, 6), (4, 2, 3), (1, 2, 6)])
add(5, [(1, 2), (2, 3), (2, 4), (4, 5)], [(2, 5, 1), (4, 3, 5), (1, 1, 3)])
add(2, [(1, 2)], [(1, 2, 1), (1, 1, 1)])
add(10, [(1, 2), (2, 3), (2, 4), (1, 5), (5, 6), (6, 7), (6, 8), (8, 9), (8, 10)],
    [(5, 9, 1), (1, 3, 4), (8, 10, 6), (4, 7, 3)])

# hidden: small (checked by brute force)
n = 8
e8 = out(t_random(n))
add(n, e8, [(e, a, b) for e in range(1, n) for a in range(1, n + 1) for b in range(1, n + 1)])
add(2, [(2, 1)], [(1, 1, 2), (1, 2, 2)])
n = 60
e = out(t_path(n), "shuffle", "random")
add(n, e, queries(n, e, 300))
e = out(t_star(n), "shuffle", "random")
add(n, e, queries(n, e, 300, "near"))
n = 2000
e = out(t_random(n), "shuffle", "random")
add(n, e, queries(n, e, 2000))
e = out(t_caterpillar(n, 700), "reverse", "child")
add(n, e, queries(n, e, 2000, "near"))
n = 5000
e = out(t_deep(n, 3), "shuffle", "random")
add(n, e, queries(n, e, 5000, "deep"))
e = out(t_random(n), "keep", "child")
add(n, e, queries(n, e, 5000))

# hidden: big (N = Q = 100 000)
N, Q = MAXN, MAXQ
e = out(t_random(N))
add(N, e, queries(N, e, Q))
e = out(t_path(N))
add(N, e, queries(N, e, Q, "deep"))
e = out(t_path(N), "keep", "child", False)
add(N, e, queries(N, e, Q, "deep"))
e = out(t_path(N), "reverse", "parent", False)
add(N, e, queries(N, e, Q, "deep"))
e = out(t_deep(N, 4))
add(N, e, queries(N, e, Q, "deep"))
e = out(t_caterpillar(N, 50000), "keep", "random")
add(N, e, queries(N, e, Q, "deep"))
e = out(t_broom(N, 60000), "reverse", "random")
add(N, e, queries(N, e, Q, "deep"))
e = out(t_star(N))
add(N, e, queries(N, e, Q, "near"))
e = out(t_binary(N), "reverse", "child")
add(N, e, queries(N, e, Q))
e = out(t_random(N), "keep", "child")
add(N, e, queries(N, e, Q, "near"))
e = out(t_deep(N, 20), "shuffle", "random")
add(N, e, queries(N, e, Q, "same"))
e = out(t_caterpillar(N, 30000), "shuffle", "parent")
add(N, e, queries(N, e, Q, "near"))
e = out(t_deep(N, 2), "reverse", "random")
add(N, e, queries(N, e, Q, "deep"))

os.makedirs("tests", exist_ok=True)
total = 0
for i, t in enumerate(tests, 1):
    assert len(t) <= 3_300_000
    total += len(t)
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
assert total <= 40_000_000
