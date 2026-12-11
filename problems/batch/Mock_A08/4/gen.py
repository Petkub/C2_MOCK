# Writes tests/NN.in for this problem. Samples first (01..04), then hidden tests.
# Count triples i < j < k with a_i < a_j < a_k (strict; equal views never count).
# Hidden tests: tiny edge cases and small/medium ones for brute.cpp, then max tests (N = 200 000): distinct values,
# sorted / reverse / all equal, many duplicates (values 1..2 up to 1..1000, sorted runs, pairs), shapes.
# Most max tests have an answer above 2^31 and some j with L_j * R_j above 2^31.
import os, random

random.seed(80421)
MAXN, MAXV = 200000, 10 ** 9
tests = []


def ri(a, b):
    return random.randint(a, b)


def add(a):
    n = len(a)
    assert 1 <= n <= MAXN and all(1 <= x <= MAXV for x in a)
    tests.append(f"{n}\n" + " ".join(map(str, a)) + "\n")


def rand(n, hi):
    return [ri(1, hi) for _ in range(n)]


def spread(a):
    """map the values to random larger ones keeping order and equality (looks like real view counts)"""
    vals = sorted(set(a))
    big = sorted(random.sample(range(1, MAXV + 1), len(vals)))
    m = dict(zip(vals, big))
    return [m[x] for x in a]


# samples
add([300, 100, 400, 200, 500, 250])
add([600, 300, 400, 800, 900, 100, 500, 300])
add([2380, 4096, 120, 512, 1024, 350, 780, 1500, 2380, 120])
add([15, 42, 87, 130, 264, 509, 1024, 2048, 9999])

# hidden: tiny and small (brute checks these)
add([7])
add([1000000000, 1])
add([5, 5, 5])
add([1, 2, 3])
add([1, 1000000000, 1000000000])
add(rand(15, 3))
add(rand(50, 5))
add(spread(rand(300, 20)))
add(rand(800, MAXV))
add(rand(1500, 50))
add([i // 2 + 1 for i in range(2000)])                        # 1 1 2 2 3 3 ...
add([MAXV] * 2000)

# max tests
N = MAXN
add(rand(N, MAXV))                                            # (almost) distinct values
p = list(range(1, N + 1))
random.shuffle(p)
add(p)                                                        # a permutation
add(sorted(random.sample(range(1, MAXV + 1), N)))             # strictly increasing: the answer is N(N-1)(N-2)/6
add(sorted(random.sample(range(1, MAXV + 1), N), reverse=True))   # strictly decreasing: 0
add([MAXV] * N)                                               # all equal: 0
add(rand(N, 2))
add(rand(N, 3))
add(spread(rand(N, 10)))
add(rand(N, 100))
add(spread(rand(N, 1000)))
add(sorted(rand(N, 1000)))                                    # non-decreasing with long runs of equal values
add([i // 2 + 1 for i in range(N)])                           # every value twice, increasing
a = []
v = 0
while len(a) < N:                                             # increasing runs of 1..5 equal values, big values
    v += ri(1, 9000)
    a += [v] * ri(1, 5)
add(a[:N])
a = list(range(1, N + 1))
for _ in range(N // 20):                                      # nearly increasing, with ties
    i = ri(0, N - 1)
    a[i] = max(1, a[i] + ri(-50, 50))
add(a)
a = []
for b in range(400):                                          # 400 blocks of 500: within a block falling, blocks rise
    a += sorted([b * 1000 + ri(1, 600) for _ in range(500)], reverse=True)
add(a)
h = N // 2                                                    # rise then fall
add(sorted(rand(h, 10 ** 6)) + sorted(rand(N - h, 10 ** 6), reverse=True))
add(sorted(rand(h, 10 ** 6), reverse=True) + sorted(rand(N - h, 10 ** 6)))   # fall then rise
add([random.choice((1, 500000000, MAXV)) for _ in range(N)])  # only three values
a = [0] * N
for i in range(N // 2):                                       # two interleaved rising sequences that meet in ties
    a[2 * i] = i + 1
    a[2 * i + 1] = i // 2 + 1
add(a)
add(rand(N, N // 2))                                          # each value about twice

assert 30 <= len(tests) <= 40
for t in tests:
    assert t.endswith("\n") and "  " not in t and " \n" not in t
assert sum(len(t) for t in tests) <= 40 * 10 ** 6
os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
