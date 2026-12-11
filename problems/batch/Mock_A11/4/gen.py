# Writes tests/NN.in for this problem. Samples first (01..04), then hidden tests.
# N <= 100 000 (keeps the inputs under 40 MB); every max test opens >= 50 000 jobs in a row,
# so the K-round scan is killed, and most have K below the number of jobs that can be opened.
import os, random

random.seed(4114182)
MAXN, MAXV = 100000, 10**9
tests = []
ri = random.randint


def add(K, S, jobs):
    N = len(jobs)
    assert 1 <= N <= MAXN and 1 <= K <= N and 0 <= S <= MAXV
    assert all(0 <= c <= MAXV and 1 <= p <= MAXV for c, p in jobs)
    tests.append(f"{N} {K} {S}\n" + " ".join(str(c) for c, _ in jobs) + "\n" + " ".join(str(p) for _, p in jobs) + "\n")


def chain(n, S, pmin, pmax, fmin, fmax):
    """n jobs that open one after another: job j needs a share f in [fmin, fmax] of the rewards of the jobs
    planned before it (so all of them can be done when K = n); shuffled"""
    ps = [ri(pmin, pmax) for _ in range(n)]
    jobs, tot = [], 0
    for p in ps:
        jobs.append((min(MAXV, S + int(tot * random.uniform(fmin, fmax))), p))
        tot += p
    random.shuffle(jobs)
    return jobs


def uniform(n, cmax, pmin, pmax):
    return [(ri(0, cmax), ri(pmin, pmax)) for _ in range(n)]


# samples
add(3, 4, [(2, 5), (8, 4), (13, 3), (15, 1), (30, 9)])
add(1, 10, [(0, 7), (10, 5), (11, 100), (12, 2)])
add(4, 5, [(13, 6), (0, 6), (25, 1), (5, 8), (19, 2), (13, 7)])
add(2, 2, [(3, 10), (5, 1), (100, 7)])

# hidden: small (brute tries every set)
add(1, 0, [(0, MAXV)])
add(1, 5, [(6, 3)])
add(3, 0, [(0, 1), (0, 1), (0, 1)])
add(20, 7, [(7, 1)] * 20)                                                  # every threshold equals S
add(5, 0, [(0, 1), (1, 1), (2, 1), (3, 1), (5, 100)])                    # the big reward needs five jobs
for n, k, s, cm, pm in [(10, 4, 3, 30, 8), (15, 6, 0, 50, 10), (20, 7, 2, 80, 12), (20, 20, 1, 150, 15),
                        (18, 3, 5, 40, 20)]:
    add(k, s, chain(n // 2, s, 1, pm, 0.3, 1.2) + uniform(n - n // 2, cm, 1, pm))
j = chain(20, 0, 1, 10**8, 0.4, 1.0)
add(12, 0, j)
add(20, 10**9, [(ri(0, MAXV), ri(MAXV // 2, MAXV)) for _ in range(20)])  # everything open, sum > 2^31

# hidden: medium (brute scans on these)
add(1, 500, uniform(8000, 10**6, 1, 10**6))
add(100, 1000, chain(10000, 1000, 1, 1000, 0.3, 1.0))
add(3000, 0, chain(5000, 0, 1, 10**6, 0.5, 1.0) + uniform(5000, MAXV, 1, MAXV))
add(12000, 50, chain(12000, 50, 1, 5000, 0.2, 1.0))                       # K = N: all jobs open in time
st = chain(9000, 10, 1, 100, 0.5, 1.0)
add(9500, 10, st + [(MAXV, MAXV)] * 500)                                    # stalls before K
add(7000, 10**6, [(ri(0, 2 * 10**6), ri(1, 1000)) for _ in range(6000)] + [(ri(2 * 10**6, MAXV), ri(10**8, MAXV)) for _ in range(4000)])

# hidden: max (N = 100 000)
M = MAXN
add(60000, 10**6, uniform(M, MAXV, 1, MAXV))
add(80000, 0, chain(M, 0, 1, 10**5, 0.3, 1.0))
add(M, 0, chain(M, 0, 1, 10**5, 0.3, 1.0))                                 # K = N
small = [(ri(0, 2 * 10**5), ri(1, 100)) for _ in range(70000)]
big = [(ri(3 * 10**5, MAXV), ri(5 * 10**8, MAXV)) for _ in range(30000)]
j = small + big
random.shuffle(j)
add(50000, 1000, j)                                                         # big rewards behind a threshold
st = chain(70000, 0, 1, 10**4, 0.6, 1.0)
add(M, 0, st + [(MAXV, MAXV)] * 30000)                                     # stalls after 70 000 jobs
add(M, MAXV, [(MAXV, MAXV)] * M)                                           # all equal, the biggest answer
ps = sorted(ri(10**4, 10**6) for _ in range(M))
add(70000, 0, [(4000 * i, p) for i, p in enumerate(ps)])                  # c and p both grow
j = chain(M, 100, 1, 10**5, 0.5, 1.0)
j.sort(reverse=True)
add(90000, 100, j)                                                          # input sorted by threshold, largest first
th = sorted(ri(0, 10**6) for _ in range(10))
th[0] = 0
add(55000, 0, [(random.choice(th), ri(1, 10**5)) for _ in range(M)])      # only ten distinct thresholds
add(75000, 0, chain(M, 0, 1, 3, 0.8, 1.0) + [])                            # rewards 1..3, a long slow climb
add(50000, 10**9, uniform(M, MAXV, 1, MAXV))                               # everything open from the start
add(65000, 3, [(0, 1)] + chain(M - 1, 1, 1, 10**9, 0.9, 1.0))
j = chain(60000, 5, 1, 2000, 0.4, 1.0) + uniform(40000, MAXV, 10**8, MAXV)
random.shuffle(j)
add(70000, 5, j)
add(M - 1, 0, [(ri(0, 10), ri(1, 10)) for _ in range(20)] + chain(M - 20, 10, 1, 10**4, 0.2, 0.9))
j = [(ri(0, 10**4), ri(1, 10)) for _ in range(50000)] + [(ri(10**4, 10**5), ri(10**6, 10**7)) for _ in range(50000)]
random.shuffle(j)
add(85000, 0, j)
j = chain(M, 0, 10**4, 10**5, 0.9, 1.0)
j.sort(key=lambda x: -x[1])
add(52000, 0, j)                                                            # input sorted by reward, largest first

for t in tests:
    assert t.endswith("\n") and "  " not in t and " \n" not in t
os.makedirs("tests", exist_ok=True)
for i, t in enumerate(tests, 1):
    with open(f"tests/{i:02d}.in", "w") as f:
        f.write(t)
