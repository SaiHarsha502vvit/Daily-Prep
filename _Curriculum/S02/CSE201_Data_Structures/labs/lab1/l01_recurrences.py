"""Lecture L01: evaluate recurrences exactly and compare with the master theorem.  Usage: python l01_recurrences.py"""
import math
import sys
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

if __name__ == "__main__" and len(sys.argv) == 1:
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


# ---------------------------------------------------------------------------------------------
# Step-by-step commands for the lecture (python l01_recurrences.py <command>); each prints a Markdown table.
# ---------------------------------------------------------------------------------------------
def row(*cells):
    print("| " + " | ".join(str(c) for c in cells) + " |")


def head(*cols):
    row(*cols)
    row(*["---"] * len(cols))


def cmd_unroll():
    head("n", "T(n) = T(n-1) + n", "how it was computed", "T(n) = 2T(n-1) + 1", "how it was computed", "2^n - 1")
    t, h = 0, 0
    row(0, 0, "given", 0, "given", 0)
    for n in range(1, 8):
        row(n, t + n, "%d + %d" % (t, n), 2 * h + 1, "2 x %d + 1" % h, 2 ** n - 1)
        t, h = t + n, 2 * h + 1
    print()
    head("n", "T(n) = n(n+1)/2")
    for n in range(0, 8):
        row(n, n * (n + 1) // 2)


def tree(a, f, n, b=2):
    size, nodes, level, total, prev = n, 1, 0, 0, None
    head("level", "subproblems", "size of each", "work of each", "work of the level", "level / previous level")
    while size >= 1:
        w = f(size) if size > 1 else 1
        lw = nodes * w
        total += lw
        row(level, nodes, size, w, lw, "-" if prev is None else "%.3f" % (lw / prev))
        prev = lw
        size //= b
        nodes *= a
        level += 1
    print()
    print("total = %d" % total)
    return total


def cmd_tree8():
    print("T(n) = 2T(n/2) + n, n = 8")
    t = tree(2, lambda m: m, 8)
    assert t == make(2, 2, lambda m: m)(8)
    print()
    print("T(n) = 2T(n/2) + n, n = 16")
    t = tree(2, lambda m: m, 16)
    assert t == make(2, 2, lambda m: m)(16)


def cmd_levels():
    for title, a, f in (("T(n) = 2T(n/2) + n   (a = 2, b^d = 2, r = 1)", 2, lambda m: m),
                        ("T(n) = 3T(n/2) + n   (a = 3, b^d = 2, r = 3/2)", 3, lambda m: m),
                        ("T(n) = 2T(n/2) + n^2 (a = 2, b^d = 4, r = 1/2)", 2, lambda m: m * m)):
        print(title + ", n = 16")
        tree(a, f, 16)
        print()


def cmd_induct():
    T = make(2, 2, lambda m: m)
    head("n", "T(n) computed from the recurrence", "n log2 n + n", "equal?")
    for k in range(0, 9):
        n = 2 ** k
        row(n, T(n), n * k + n, "yes" if T(n) == n * k + n else "NO")


def cmd_saving():
    T4, T3 = make(4, 2, lambda m: m), make(3, 2, lambda m: m)
    head("n", "T4(n) = 4T(n/2) + n", "T3(n) = 3T(n/2) + n", "T4 / T3")
    for k in (4, 8, 12, 16):
        n = 2 ** k
        row(n, T4(n), T3(n), "%.1f" % (T4(n) / T3(n)))


def cmd_compare7():
    T7, T4 = make(7, 2, lambda m: m * m), make(4, 2, lambda m: m * m)
    head("n", "T7 = 7T(n/2) + n^2", "T4 = 4T(n/2) + n^2", "T7 / T4")
    for k in (4, 8, 10):
        n = 2 ** k
        row(n, T7(n), T4(n), "%.1f" % (T7(n) / T4(n)))
    print()
    print("n^2.807 at 1024 = %.0f; n^2 log2 n at 1024 = %.0f" % (1024 ** math.log2(7), 1024 ** 2 * 10))


def cmd_nlogn():
    f = lambda m: m * int(math.log2(m))
    T = make(2, 2, f)
    print("T(n) = 2T(n/2) + n log2 n, level i has 2^i nodes of size n/2^i, work n x log2(n/2^i); n = 16")
    head("level", "nodes", "size", "work of the level")
    n, tot = 16, 0
    for i in range(0, 5):
        size = n // 2 ** i
        w = 2 ** i * (f(size) if size > 1 else 1)
        tot += w
        row(i, 2 ** i, size, w)
    print()
    print("total = %d, T(16) = %d" % (tot, T(16)))


COMMANDS = {k[4:]: v for k, v in list(globals().items()) if k.startswith("cmd_")}

if __name__ == "__main__" and len(sys.argv) > 1:
    if sys.argv[1] not in COMMANDS:
        sys.exit("commands: " + " ".join(sorted(COMMANDS)))
    COMMANDS[sys.argv[1]]()
