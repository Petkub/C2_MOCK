# Writes tests/NN.in for this problem. Samples first (01..04, 05 is a hidden ordinary test), then hidden tests.
import os, random

random.seed(17004)
rnd = random.random
NMAX = 100000
ALPHA = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
tests = []


def ri(a, b):
    return a + int(rnd() * (b - a + 1))


def pick(seq):
    return seq[int(rnd() * len(seq))]


def shuffle(a):
    for i in range(len(a) - 1, 0, -1):
        j = int(rnd() * (i + 1))
        a[i], a[j] = a[j], a[i]
    return a


def sample_chars(k):
    """k different characters"""
    return shuffle(list(ALPHA))[:k]


def add(L, codes):
    n = len(codes)
    assert 1 <= n <= NMAX and 2 <= L <= 6
    assert all(len(c) == L and all(ch in ALPHA for ch in c) for c in codes)
    tests.append(f"{n} {L}\n" + "".join(c + "\n" for c in codes))


def per_position(n, L, sizes):
    """position p uses only sizes[p] characters"""
    al = [sample_chars(k) for k in sizes]
    return ["".join(pick(al[p]) for p in range(L)) for _ in range(n)]


def clustered(n, L, centres, change):
    """codes made from a few centres by changing up to `change` random positions"""
    base = ["".join(pick(ALPHA) for _ in range(L)) for _ in range(centres)]
    out = []
    for _ in range(n):
        c = list(pick(base))
        for _ in range(ri(0, change)):
            c[ri(0, L - 1)] = pick(ALPHA)
        out.append("".join(c))
    return out


def random_codes(n, L):
    return ["".join(pick(ALPHA) for _ in range(L)) for _ in range(n)]


# ---- samples (no repeated code)
add(4, ["1234", "1294", "5294", "12AB", "7734"])
add(2, ["A1", "B2", "A2", "C3", "B1"])
add(3, ["XY7", "XZ7", "QZ7", "XY8", "QY9", "AZ8", "XQ8"])
add(6, ["2024M6", "2025M6", "2B24M6", "ROOM61", "2025N7", "RXAM61"])
# ---- hidden, ordinary (codes may repeat)
add(3, ["K9P", "K9P", "K2P", "A2P", "K9Q", "A9Q", "K2Q", "A2P", "Z9P", "K9P"])

# ---- small hidden tests (checked by brute force)
add(2, ["7Q"])
add(6, ["ABCDEF", "ABCDEF"])                              # the same code twice: 0 pairs
add(5, ["00000", "00110"])
add(2, per_position(60, 2, [3, 3]))
add(3, per_position(300, 3, [2, 4, 3]))
add(6, per_position(2000, 6, [2, 3, 1, 2, 3, 2]))
add(4, clustered(3000, 4, 40, 2))
add(5, clustered(3000, 5, 20, 3))
add(6, clustered(2500, 6, 10, 2) + ["ZZZZZZ"] * 30)

# ---- middle-sized hidden tests
add(4, per_position(20000, 4, [5, 4, 6, 3]))
add(6, clustered(20000, 6, 60, 3))

# ---- big hidden tests
N = NMAX
add(2, random_codes(N, 2))                                  # about 4.7 * 10^9 pairs
add(2, per_position(N, 2, [36, 30]))
add(3, per_position(N, 3, [4, 5, 6]))                       # many repeated codes
add(3, random_codes(N, 3))
add(4, per_position(N, 4, [3, 8, 2, 10]))
add(4, clustered(N, 4, 300, 2))
add(5, per_position(N, 5, [6, 6, 1, 6, 6]))                 # one position never changes
add(5, clustered(N, 5, 100, 3))
add(6, per_position(N, 6, [4, 1, 5, 1, 6, 3]))
add(6, per_position(N, 6, [3, 3, 3, 3, 3, 3]))
add(6, clustered(N, 6, 50, 2))
add(6, clustered(N, 6, 1000, 4))
add(6, random_codes(N, 6))
add(6, ["Q7Q7Q7"] * N)                                      # every code the same: 0 pairs
add(6, shuffle(["ABC123"] * (N // 2) + ["ABX193"] * (N // 2)))   # 2.5 * 10^9 pairs
add(5, shuffle(["MOCK8"] * 40000 + ["MOCK9"] * 30000 + ["MOXK9"] * 30000))
add(6, per_position(N, 6, [36, 2, 2, 2, 2, 36]))

os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
