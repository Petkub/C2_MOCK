# Writes tests/NN.in for this problem. Samples first (01..04), then hidden tests.
import os, random

random.seed(30403)
rnd = random.random
NMAX, V = 200000, 10 ** 6
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def add(k, h, shuffle=True):
    n = len(h)
    assert 2 <= k <= n <= NMAX and all(1 <= x <= V for x in h)
    h = list(h)
    if shuffle:
        random.shuffle(h)
    tests.append(f"{n} {k}\n" + " ".join(map(str, h)) + "\n")


def uniform(n, lo, hi):
    return [ri(lo, hi) for _ in range(n)]


def trap(n, k, R, top=None, low_outlier=None):
    """Two blocks of k people. Block A: k - 1 people within R // 10 of each other and one person R away (range R,
    small sum). Block B: k people spread evenly over R - 1 (the smallest range, but a much larger sum).
    The other n - 2k people are spread out, at least 1.3 R away from both blocks.
    top: block A holds the k tallest people (the last window is the only best one)."""
    if top is None:
        top = rnd() < 0.5
    if low_outlier is None:
        low_outlier = rnd() < 0.5
    gap = R * 13 // 10 + ri(0, R // 5)
    s = max(1, R // 10)
    A = [ri(0, s) for _ in range(k - 1)]
    A = [x + R for x in A] + [0] if low_outlier else A + [R]
    B = [(R - 1) * i // (k - 1) for i in range(k)]
    first, second = (B, A) if top else ((A, B) if rnd() < 0.5 else (B, A))
    rest = n - 2 * k
    below = rest if top else ri(0, rest)
    above = rest - below
    room = V - 2 * R - 4 * gap - 2                      # length left for the spread-out people
    assert room > 0
    lo_len = room * below // max(1, rest) if rest else 0
    hi_len = room - lo_len
    out = [1 + x for x in sorted(uniform(below, 0, lo_len))]
    base = lo_len + gap + 1
    out += [base + x for x in first]
    base += R + gap
    out += [base + x for x in second]
    base += R + gap
    out += [base + x for x in uniform(above, 0, hi_len)]
    return out


def dense_top(n, lo, hi, p=2.0):
    """heights get closer and closer together towards the tallest: the k tallest are the only best choice"""
    out = [int(hi - (hi - lo) * ((1 - i / n) ** p)) for i in range(n)]
    return [max(1, min(V, x + ri(0, 2))) for x in out]


def bell(n, lo, hi, m=3):
    return [lo + sum(ri(0, (hi - lo) // m) for _ in range(m)) for _ in range(n)]


# ---- samples
add(3, [172, 160, 165, 175, 158], False)
add(4, [150, 162, 155, 162, 170, 161, 175], False)
add(2, [171, 158, 166, 180, 158, 175], False)
add(5, [163, 181, 170, 152, 174, 168, 190, 158, 177, 166], False)

# ---- small hidden tests (checked by brute force)
add(3, [1000000, 1, 500000], False)
add(2, [1, V])
add(2, [7, 7])
add(10, uniform(20, 140, 200))
add(5, [10, 10, 10, 10, 111, 500, 525, 550, 575, 600, 2000, 2100])     # smallest range is not the best
add(4, [3, 50, 90, 120, 145, 165, 180, 190, 196, 199, 200, 201, 202])
add(2, uniform(300, 1, V))
add(500, [123456] * 1000)
add(3000, uniform(3000, 1, V))                     # everyone is chosen
add(12, trap(40, 12, 300, top=True))

# ---- medium hidden tests
add(2500, uniform(5000, 1, V))
add(1000, uniform(5000, 1, 50))
add(2000, trap(5000, 2000, 30000, top=False))
add(1500, dense_top(4000, 1, V))
add(2, uniform(50000, 1, V))
add(3, uniform(100000, 1, V))
add(30000, bell(60000, 1, V))

# ---- max-size hidden tests (N = 200 000, N / 4 <= K <= 3N / 4)
N = NMAX
add(N // 2, uniform(N, 1, V))
add(ri(N // 4, 3 * N // 4), uniform(N, 1, V))
add(N // 3, uniform(N, 1, 1000))                    # many equal heights
add(N // 2, trap(N, N // 2, 100000, top=True))      # n = 2k: block A on top
add(N // 2, trap(N, N // 2, 120000, top=False))
add(N // 4, trap(N, N // 4, 60000, top=True))
add(N // 4, trap(N, N // 4, 60000, top=False))
add(N // 3, trap(N, N // 3, 80000, top=True, low_outlier=True))
add(2 * N // 5, trap(N, 2 * N // 5, 90000, top=False, low_outlier=False))
add(N // 2, dense_top(N, 1, V))
add(3 * N // 4, dense_top(N, 1000, V, 1.5))
add(N // 2, bell(N, 1, V))
add(2 * N // 3, bell(N, 1, V, 2))
add(N // 2, sorted(uniform(N, 1, V)), False)          # given in increasing order
add(N // 2, sorted(uniform(N, 1, V), reverse=True), False)
add(3 * N // 5, [V + 1 - x for x in dense_top(N, 1, V)])   # dense at the bottom: the first window is the best

os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
