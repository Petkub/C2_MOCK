// Accepted: binary search on P; check(P) sweeps the starts and ends of [x - P*s, x + P*s] clipped to [A, B].
// The endpoints are sorted by a radix sort (two 16-bit passes over their offset from A) and the input is read through
// a buffer: with std::sort and cin this sample needed 0.33 s of CPU on its biggest test on Linux and more on a slow CI
// machine, too close to the 1 s limit for a program the regression tests need accepted every time (2026-12-13).
#include <bits/stdc++.h>
using namespace std;
using ll = long long;

static char ibuf[1 << 16];
static size_t ilen = 0, ipos = 0;

static int get() {
    if (ipos == ilen) {
        ilen = fread(ibuf, 1, sizeof ibuf, stdin), ipos = 0;
        if (ilen == 0) return -1;
    }
    return ibuf[ipos++];
}

static ll read_int() {
    int c = get();
    while (c != -1 && c != '-' && (c < '0' || c > '9')) c = get();
    if (c == -1) return 0;                     // end of input: like cin, 0
    bool neg = c == '-';
    if (neg) c = get();
    ll v = 0;
    for (; c >= '0' && c <= '9'; c = get()) v = v * 10 + (c - '0');
    return neg ? -v : v;
}

int n, k;
ll A, B;
vector<ll> x, s;
vector<uint32_t> L, R, tmp;

static void radix_sort(vector<uint32_t>& a) {
    static unsigned cnt[(1 << 16) + 1];
    tmp.resize(a.size());
    for (int shift = 0; shift < 32; shift += 16) {
        memset(cnt, 0, sizeof cnt);
        for (uint32_t v : a) cnt[((v >> shift) & 0xFFFF) + 1]++;
        for (int i = 0; i < (1 << 16); i++) cnt[i + 1] += cnt[i];
        for (uint32_t v : a) tmp[cnt[(v >> shift) & 0xFFFF]++] = v;
        a.swap(tmp);
    }
}

bool check(ll P) {
    L.clear(), R.clear();
    for (int i = 0; i < n; i++) {
        ll l = max(A, x[i] - P * s[i]), r = min(B, x[i] + P * s[i]);
        if (l <= r) L.push_back(uint32_t(l - A)), R.push_back(uint32_t(r + 1 - A));   // offsets < 2^32
    }
    if ((int)L.size() < k) return false;
    radix_sort(L), radix_sort(R);
    const ll INF = LLONG_MAX;
    ll prev = A;
    int cur = 0;
    size_t i = 0, j = 0;
    while (i < L.size() || j < R.size()) {
        ll pos = min(i < L.size() ? A + L[i] : INF, j < R.size() ? A + R[j] : INF);
        if (prev <= min(pos - 1, B) && cur < k) return false;     // points prev .. pos-1 have cur towers
        while (i < L.size() && A + L[i] == pos) cur++, i++;
        while (j < R.size() && A + R[j] == pos) cur--, j++;
        prev = pos;
    }
    return !(prev <= B && cur < k);
}

int32_t main() {
    n = read_int(), k = read_int(), A = read_int(), B = read_int();
    x.resize(n), s.resize(n);
    for (int i = 0; i < n; i++) x[i] = read_int(), s[i] = read_int();
    ll lo = 0, hi = 2000000000LL;
    while (lo < hi) {
        ll mid = (lo + hi) / 2;
        if (check(mid)) hi = mid;
        else lo = mid + 1;
    }
    printf("%lld\n", lo);
    return 0;
}
