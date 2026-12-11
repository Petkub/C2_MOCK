# Writes tests/NN.in for this problem. Samples first (01..04, 05 is a hidden ordinary test), then hidden tests.
import os, random

random.seed(18306)
rnd = random.random
NMAX, V = 200000, 10 ** 9
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def add(d, songs):
    n = len(songs)
    assert 1 <= n <= NMAX and 0 <= d <= V
    assert all(1 <= t <= V and 1 <= w <= V for t, w in songs)
    tests.append(f"{n} {d}\n" + "".join(f"{t} {w}\n" for t, w in songs))


def clamp(x):
    return max(1, min(V, x))


def weights(n, lo, hi):
    return [ri(lo, hi) for _ in range(n)]


def uniform(n, tlo, thi, wlo, whi):
    return list(zip([ri(tlo, thi) for _ in range(n)], weights(n, wlo, whi)))


def grid(n, base, d, k, wlo, whi):
    """tempos on the grid base, base + d, ..., base + k d: neighbours differ by exactly d"""
    return list(zip([base + ri(0, k) * d for _ in range(n)], weights(n, wlo, whi)))


def walk(n, start, d, tlo, thi, wlo, whi, exact=0.7, jump=0.0):
    """tempo moves by exactly +-d (probability exact) or by less than d; rarely jumps anywhere"""
    t, out = start, []
    for _ in range(n):
        if rnd() < jump:
            t = ri(tlo, thi)
        elif rnd() < exact:
            t += d if rnd() < 0.5 else -d
        else:
            t += ri(-d, d)
        if t < tlo or t > thi:
            t = ri(tlo, thi)
        out.append(t)
    return list(zip(out, weights(n, wlo, whi)))


def two_tracks(n, a, d, gap, wlo, whi, spread):
    """songs alternate at random between two tempo bands gap > d apart; each band varies by less than d"""
    out = []
    for _ in range(n):
        base = a if rnd() < 0.5 else a + gap
        out.append((base + ri(0, spread), ri(wlo, whi)))
    return out


def sweep(n, tlo, thi, wlo, whi, noise, down=False):
    """tempos rise (or fall) slowly over the show with a little noise"""
    out = []
    for i in range(n):
        x = tlo + (thi - tlo) * i // max(1, n - 1)
        out.append((clamp(x + ri(-noise, noise)), ri(wlo, whi)))
    return out[::-1] if down else out


def traps(n, d, wlo, whi):
    """a steady band of tempos plus rare loud songs far below or exactly d + 1 above"""
    out = []
    for _ in range(n):
        r = rnd()
        if r < 0.03:
            out.append((ri(1, 5000), ri(whi // 2, whi)))
        elif r < 0.06:
            out.append((10000 + d + 1 + ri(0, d), ri(whi // 2, whi)))
        else:
            out.append((10000 + ri(0, d), ri(wlo, whi)))
    return out


# ---- samples
add(10, [(125, 7), (100, 4), (108, 3), (131, 6), (112, 5), (122, 2)])
add(8, [(127, 3), (120, 5), (118, 11), (125, 5), (96, 12), (107, 4), (126, 7)])
add(250000000, [(349939064, 63836777), (211864642, 39049700), (258227948, 149220810), (207371949, 169288977),
                (883212635, 177468203), (123547464, 134384100), (313881584, 651266), (511355337, 75145948),
                (599034904, 7610479), (656413881, 133452705)])
add(4, [(100, 5), (97, 18), (110, 2), (106, 9), (110, 6), (95, 22), (112, 13), (97, 26), (90, 21), (109, 30),
        (95, 21), (97, 23)])
# ---- hidden, ordinary
add(6, [(118, 9), (124, 4), (130, 8), (112, 6), (136, 3), (121, 10), (127, 5), (115, 7)])

# ---- small hidden tests (checked by brute force)
add(0, [(V, V)])
add(0, [(140, 5), (140, 7)])                                   # equal tempos, D = 0
add(V - 1, [(1, V), (V, V), (1, V)])                           # exactly D apart, total over 2^31
add(0, [(V, 3), (1, 5), (V, 4)])
add(5, grid(300, 60, 5, 20, 1, 100))
add(0, uniform(2000, 90, 110, 1, 1000))
add(37, grid(3000, 1000, 37, 40, 1, 10 ** 6))
add(ri(10 ** 6, 10 ** 7), uniform(5000, 1, V, 1, V))
add(8, walk(10000, 120, 8, 40, 240, 1, 10 ** 5))
add(1000, two_tracks(12000, 5000, 1000, 1001, 1, 10 ** 4, 999))

# ---- medium hidden tests
add(3, uniform(50000, 60, 200, 1, 10 ** 6))
add(10 ** 7, walk(50000, V // 2, 10 ** 7, 1, V, 1, V, 0.8, 0.001))

# ---- big hidden tests
N = NMAX
add(10 ** 6, walk(N, V // 2, 10 ** 6, 1, V, 1, V, 0.8, 0.0005))          # long chains of exact-D steps
add(10 ** 7, uniform(N, 1, V, 1, V))
add(V, [(1 if rnd() < 0.5 else V, ri(V // 2, V)) for _ in range(N)])    # everyone fits: total near 2 * 10^14
add(V - 1, [(1 if rnd() < 0.5 else V, ri(1, 10 ** 6)) for _ in range(N)])     # only exact-D jumps between 1 and 10^9
add(4, uniform(N, 60, 200, 1, 10 ** 6))                                   # real tempos in beats per minute
add(7, grid(N, 50, 7, 30, 1, 10 ** 6))
add(0, uniform(N, 100, 400, 1, 10 ** 6))                                  # D = 0: only equal tempos chain
add(3, sweep(N, 1, 2 * 10 ** 5, 1, 10 ** 4, 20))                             # tempos rise through the show
add(3, sweep(N, 1, 2 * 10 ** 5, 1, 10 ** 4, 20, down=True))
add(100, two_tracks(N, 1000, 100, 101, 1, 10 ** 5, 99))
add(500, traps(N, 500, 1, 10 ** 5))
add(25, walk(N, 500, 25, 1, 999, 1, 10 ** 5, 0.6, 0.002))
add(V // 2, uniform(N, 1, V, 1, 100))
add(ri(1, 3) * 10 ** 5, grid(N, ri(1, 99), 10 ** 5, 9999, 1, 10 ** 4))

os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
