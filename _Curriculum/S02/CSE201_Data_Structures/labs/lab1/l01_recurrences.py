"""Lecture L01: evaluate recurrences exactly and compare with the master theorem.  Usage: python l01_recurrences.py"""
import math
from functools import lru_cache


def make(a, b, f):
    """T(n) = a*T(n/b) + f(n) with T(1) = 1, for n a power of b"""
    @lru_cache(maxsize=None)
    def T(n):
        return 1 if n == 1 else a * T(n // b) + f(n)
    return T


CASES = [
    ("T(n) = 2T(n/2) + n      ", 2, 2, lambda n: n,      "all levels equal: n log n", lambda n: n * math.log2(n)),
    ("T(n) = 2T(n/2) + 1      ", 2, 2, lambda n: 1,      "leaves dominate: n",       lambda n: n),
    ("T(n) = 4T(n/2) + n      ", 4, 2, lambda n: n,      "leaves dominate: n^2",     lambda n: n ** 2),
    ("T(n) = 3T(n/2) + n      ", 3, 2, lambda n: n,      "leaves dominate: n^1.585", lambda n: n ** math.log2(3)),
    ("T(n) = 2T(n/2) + n^2    ", 2, 2, lambda n: n * n,  "root dominates: n^2",     lambda n: n ** 2),
    ("T(n) = T(n/2) + 1       ", 1, 2, lambda n: 1,      "all levels equal: log n",   lambda n: math.log2(n)),
]

if __name__ == "__main__":
    print("T(n)/g(n) for n = 2^k; a ratio that settles on a constant confirms Theta(g)")
    print("%-26s %-28s %9s %9s %9s %9s" % ("recurrence", "master theorem says", "n=2^4", "n=2^8", "n=2^12", "n=2^16"))
    for name, a, b, f, verdict, g in CASES:
        T = make(a, b, f)
        ratios = ["%9.3f" % (T(2 ** k) / g(2 ** k)) for k in (4, 8, 12, 16)]
        print("%-26s %-28s %s" % (name, verdict, " ".join(ratios)))

    print("\nrecursion tree of T(n) = 2T(n/2) + n for n = 16 (work per level = nodes x f(size); leaves cost 1 each)")
    n = 16
    size, nodes, level, total = n, 1, 0, 0
    while size >= 1:
        work = nodes * (size if size > 1 else 1)
        total += work
        print("  level %d: %2d subproblems of size %2d, work %d" % (level, nodes, size, work))
        size //= 2
        nodes *= 2
        level += 1
    print("  total = %d   T(16) = %d" % (total, make(2, 2, lambda m: m)(16)))

    print("\nrecursion tree of T(n) = 3T(n/2) + n for n = 16: work grows by 3/2 per level, the leaves dominate")
    size, nodes, level, total = n, 1, 0, 0
    while size >= 1:
        work = nodes * (size if size > 1 else 1)
        total += work
        print("  level %d: %3d subproblems of size %2d, work %d" % (level, nodes, size, work))
        size //= 2
        nodes *= 3
        level += 1
    print("  total = %d   T(16) = %d   (closed form 3n^1.585 - 2n = %.0f)" % (total, make(3, 2, lambda m: m)(16), 3 * 16 ** math.log2(3) - 2 * 16))

    print("\nsubtractive recurrences (not covered by the master theorem)")
    hanoi = {0: 0}
    tri = {0: 0}
    for m in range(1, 21):
        hanoi[m] = 2 * hanoi[m - 1] + 1      # T(n) = 2T(n-1) + 1
        tri[m] = tri[m - 1] + m              # T(n) = T(n-1) + n
    print("  T(n) = 2T(n-1) + 1, T(0) = 0:  T(10) = %d, T(20) = %d   (2^n - 1 = %d, %d)" % (hanoi[10], hanoi[20], 2 ** 10 - 1, 2 ** 20 - 1))
    print("  T(n) = T(n-1) + n,  T(0) = 0:  T(10) = %d, T(20) = %d   (n(n+1)/2 = %d, %d)" % (tri[10], tri[20], 10 * 11 // 2, 20 * 21 // 2))

    print("\nsaving one recursive call (4 calls -> 3 calls on halves, linear combine), n = 2^16:")
    T4, T3 = make(4, 2, lambda m: m), make(3, 2, lambda m: m)
    n = 2 ** 16
    print("  T4(n) = %d   T3(n) = %d   ratio %.1f" % (T4(n), T3(n), T4(n) / T3(n)))

    print("\nT(n) = 2T(n/2) + n log2 n (not of the form n^d): T(n)/(n log2(n)^2)")
    T = make(2, 2, lambda m: m * int(math.log2(m)))
    print("  " + "  ".join("2^%d: %.3f" % (k, T(2 ** k) / (2 ** k * k * k)) for k in (4, 8, 12, 16, 20)))

    print("\n7 calls vs 4 calls with the same n^2 combine cost, n = 2^10")
    T7, T4b = make(7, 2, lambda m: m * m), make(4, 2, lambda m: m * m)
    print("  T7(1024) = %d   T4(1024) = %d   ratio %.1f" % (T7(1024), T4b(1024), T7(1024) / T4b(1024)))
