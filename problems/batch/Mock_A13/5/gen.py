# Writes tests/NN.in for this problem. Samples first (01..04, 05 is a hidden ordinary test), then hidden tests.
import os, random

random.seed(17505)
rnd = random.random
NMAX, V = 200000, 10 ** 9
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def add(d, h):
    n = len(h)
    assert 1 <= n <= NMAX and 1 <= d <= V and all(1 <= x <= V for x in h)
    tests.append(f"{n} {d}\n" + " ".join(map(str, h)) + "\n")


def clamp(x):
    return max(1, min(V, x))


def rise(n, lo, hi, noise=0):
    """slowly rising heights from lo to hi (each person a little taller), with optional dips"""
    step = (hi - lo) / max(1, n - 1)
    return [clamp(int(lo + i * step) - (ri(0, noise) if noise else 0)) for i in range(n)]


def fall(n, lo, hi, noise=0):
    return rise(n, lo, hi, noise)[::-1]


def uniform(n, lo, hi):
    return [ri(lo, hi) for _ in range(n)]


def waves(n, length, lo, hi, noise=0):
    """rising runs of the given length, each run starts low again"""
    out = []
    while len(out) < n:
        k = min(length, n - len(out))
        out += rise(k, lo + ri(0, (hi - lo) // 10), hi - ri(0, (hi - lo) // 10), noise)
    return out


# ---- samples
add(8, [154, 169, 172, 169, 180, 170, 161, 180])
add(4, [168, 162, 170, 180, 180, 184, 155])
add(12, [170, 158, 159, 150, 162, 178])
add(1, [165, 172, 158, 158, 181, 166, 177, 166, 190])
# ---- hidden, ordinary
add(5, [171, 160, 166, 175, 168, 181, 159, 170, 177, 163])

# ---- small hidden tests (checked by brute force)
add(1, [V])
add(1, [170, 170])
add(V, [V] * 3 + [1] * 3)
add(3, [5] * 50 + [8] + [5] * 50)
add(ri(1, 20), uniform(300, 150, 190))
add(ri(10, 40), uniform(2000, 140, 200))
add(ri(10 ** 6, 10 ** 8), uniform(2000, 1, V))
add(400, rise(2000, 1, 10 ** 5, 50))
add(5000, fall(1500, 1, 10 ** 6, 3000) + [10 ** 6 + 4000])
add(250, waves(3000, 300, 1, 10 ** 4, 30))

# ---- big hidden tests
N = NMAX
add(V // 2, rise(N, 1, V))                                   # everyone rises a little: far answers
add(V // 5, rise(N, 1, V, 3000))
add(2 * 10 ** 8, waves(N, 80000, 1, V, 20000))
add(3 * 10 ** 8, waves(N, 70000, 1, V))
add(ri(10 ** 6, 10 ** 7), fall(N - 1, 1, V - 10 ** 7, 10 ** 4) + [V])   # nobody tall enough until the last person
add(1, [V] * N)                                              # all equal: nobody is tall enough
add(V, uniform(N, 1, V))
add(10 ** 8, uniform(N, 1, V))
add(ri(1, 30), uniform(N, 140, 200))                         # real heights in centimetres
add(10 ** 4, fall(N // 2, 1, 5 * 10 ** 8, 10 ** 4) + rise(N // 2, 1, 5 * 10 ** 8, 2000))
add(2 * 10 ** 8, rise(N // 2, 10 ** 8, 6 * 10 ** 8, 10 ** 5) + fall(N // 2, 1, 10 ** 8))
add(5 * 10 ** 7, [x + (ri(0, 6 * 10 ** 7) if rnd() < 0.05 else 0) for x in rise(N, 1, 9 * 10 ** 8)])
add(1, rise(N, 1, V // 1000))                                # plateaus of equal heights
add(V // 3, waves(N, 100000, 1, V, 1000))
add(4 * 10 ** 8, [clamp(x + ri(-10 ** 8, 10 ** 8)) for x in rise(N, 1, V)])
add(ri(10 ** 5, 10 ** 6), fall(N, 1, V, 10 ** 6))
add(7 * 10 ** 8, uniform(N, 1, V))
add(3 * 10 ** 8, rise(N, 1, V, 10 ** 4))

os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
