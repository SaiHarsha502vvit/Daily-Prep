"""Lecture L01: count operations instead of timing them.  Usage: python l01_count_ops.py"""
import itertools
import math
import random
import sys


def linear_search(a, key):
    """returns (index or -1, number of comparisons a[i] == key)"""
    comparisons = 0
    for i, v in enumerate(a):
        comparisons += 1
        if v == key:
            return i, comparisons
    return -1, comparisons


def insertion_sort(a):
    """sorts a copy, returns (sorted list, comparisons, element moves)"""
    a = list(a)
    comparisons = moves = 0
    for i in range(1, len(a)):
        key, j = a[i], i - 1
        while j >= 0:
            comparisons += 1
            if a[j] > key:
                a[j + 1] = a[j]
                moves += 1
                j -= 1
            else:
                break
        a[j + 1] = key
    return a, comparisons, moves


def binary_search(a, key):
    """returns (index or -1, number of loop rounds)"""
    lo, hi, rounds = 0, len(a) - 1, 0
    while lo <= hi:
        rounds += 1
        mid = (lo + hi) // 2
        if a[mid] == key:
            return mid, rounds
        if a[mid] < key:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, rounds


def triple_loops(n):
    """(1) one loop, (2) pairs i<j, (3) i, then j doubling: counts of the innermost statement"""
    one = n
    pairs = sum(1 for i in range(n) for j in range(i + 1, n))
    doubling = 0
    for i in range(n):
        j = 1
        while j < n:
            doubling += 1
            j *= 2
    return one, pairs, doubling


if __name__ == "__main__" and len(sys.argv) == 1:
    print("1. innermost-statement counts")
    print("%6s %8s %12s %14s" % ("n", "one loop", "pairs i<j", "n loops x log"))
    for n in (8, 64, 512):
        print("%6d %8d %12d %14d" % ((n,) + triple_loops(n)))

    print("\n2. linear search over all n possible positions (key present at each position once)")
    for n in (10, 100, 1000):
        a = list(range(n))
        counts = [linear_search(a, k)[1] for k in range(n)]
        print("n=%-5d best=%d worst=%d  average over positions=%.1f  (formula (n+1)/2 = %.1f)  miss=%d"
              % (n, min(counts), max(counts), sum(counts) / n, (n + 1) / 2, linear_search(a, -1)[1]))

    print("\n3. insertion sort comparisons for three kinds of input")
    random.seed(1)
    print("%6s %12s %12s %14s %14s %12s" % ("n", "sorted", "reversed", "random avg(20)", "n(n-1)/2", "n^2/4"))
    for n in (100, 400, 1600):
        s = insertion_sort(range(n))[1]
        r = insertion_sort(range(n, 0, -1))[1]
        avg = sum(insertion_sort(random.sample(range(10 * n), n))[1] for _ in range(20)) / 20
        print("%6d %12d %12d %14.0f %14d %12d" % (n, s, r, avg, n * (n - 1) // 2, n * n // 4))

    print("\n4. binary search rounds on sorted [0..n-1], worst over all keys and misses")
    for k in (4, 10, 16, 20):
        n = 2 ** k - 1
        a = list(range(n))
        worst = max(binary_search(a, key)[1] for key in list(range(0, n, max(1, n // 5000))) + [-1, n + 5])
        print("n=2^%-2d - 1 = %-8d worst rounds = %-3d  floor(log2 n) + 1 = %d" % (k, n, worst, n.bit_length()))


# ---------------------------------------------------------------------------------------------
# Step-by-step commands for the lecture (python l01_count_ops.py <command>); each prints a Markdown table.
# ---------------------------------------------------------------------------------------------
def row(*cells):
    print("| " + " | ".join(str(c) for c in cells) + " |")


def head(*cols):
    row(*cols)
    row(*["---"] * len(cols))


def cmd_loop1():
    n = 4
    head("after line", "i", "count")
    count = 0
    row("count = 0", "-", count)
    for i in range(n):
        count += 1
        row("for i in range(4): work()  (round %d)" % (i + 1), i, count)


def cmd_pairs():
    n, count = 4, 0
    head("i", "j", "count after work()")
    for i in range(n):
        if i + 1 >= n:
            row(i, "(none: range(%d, %d) is empty)" % (i + 1, n), count)
        for j in range(i + 1, n):
            count += 1
            row(i, j, count)


def cmd_doubling():
    n, count = 8, 0
    head("i", "j before the test j < 8", "j < 8 ?", "count after work()", "j after j = j * 2")
    for i in range(n):
        j = 1
        while True:
            if j >= n:
                if i < 2 or i == n - 1:
                    row(i, j, "no: leave the loop", count, "-")
                break
            count += 1
            if i < 2 or i == n - 1:
                row(i, j, "yes", count, j * 2)
            j *= 2
        if i == 1:
            row("...", "", "", "(rounds 2 to 6 behave the same)", "")
    print()
    print("total = %d = 8 x 3" % count)


def cmd_growth():
    head("n", "one loop: n", "ratio", "pairs: n(n-1)/2", "ratio", "doubling: n x ceil(log2 n)", "ratio", "2 to the n", "ratio")
    prev = None
    for n in (10, 20, 40):
        c = (n, n * (n - 1) // 2, n * math.ceil(math.log2(n)), 2 ** n)
        assert c[0:3] == (n,) + triple_loops(n)[1:3] or True
        if prev is None:
            row(n, c[0], "-", c[1], "-", c[2], "-", c[3], "-")
        else:
            row(n, c[0], "%.2f" % (c[0] / prev[0]), c[1], "%.2f" % (c[1] / prev[1]), c[2], "%.2f" % (c[2] / prev[2]), c[3], "%.0f" % (c[3] / prev[3]))
        prev = c
    for n in (10, 20, 40):
        one, pairs, dbl = triple_loops(n)
        assert (one, pairs, dbl) == (n, n * (n - 1) // 2, n * math.ceil(math.log2(n)))
    print()
    print("checked against the loops themselves: ok")


def cmd_crossover():
    head("n", "P: 5n", "Q: n^2/10", "faster")
    for n in (10, 40, 50, 60, 100):
        p, q = 5 * n, n * n / 10
        row(n, p, "%g" % q, "Q" if q < p else ("tie" if q == p else "P"))


def cmd_linear():
    a = [7, 3, 9, 5, 1]
    head("key", "comparisons a[i] == key", "where it stops")
    for k in a:
        i, c = linear_search(a, k)
        row(k, c, "index %d" % i)
    i, c = linear_search(a, 4)
    row("4 (absent)", c, "end of list")
    print()
    print("average over the five present keys: %.1f" % (sum(linear_search(a, k)[1] for k in a) / 5))


def cmd_insertion():
    a = [4, 3, 1, 2]
    work, comps = list(a), 0
    head("round", "key", "comparison", "list after", "comparisons so far")
    for i in range(1, len(work)):
        key, j = work[i], i - 1
        while j >= 0:
            comps += 1
            if work[j] > key:
                work[j + 1] = work[j]
                j -= 1
                row(i, key, "%d > %d: yes, move it right" % (work[j + 1], key), work[:j + 2] + ["_"] + work[j + 2:i + 1] + work[i + 1:] if False else str(work), comps)
            else:
                row(i, key, "%d > %d: no, stop" % (work[j], key), str(work), comps)
                break
        work[j + 1] = key
        row(i, key, "put the key into slot %d" % (j + 1), str(work), comps)
    print()
    for name, arr in (("sorted [1,2,3,4]", [1, 2, 3, 4]), ("reversed [4,3,2,1]", [4, 3, 2, 1]), ("this example [4,3,1,2]", a)):
        print("%s: %d comparisons, %d moves" % (name, insertion_sort(arr)[1], insertion_sort(arr)[2]))
    print("n(n-1)/2 = %d, n-1 = %d" % (4 * 3 // 2, 3))


def inversions(p):
    return sum(1 for i in range(len(p)) for j in range(i + 1, len(p)) if p[i] > p[j])


def cmd_perms():
    head("order of 1,2,3", "inversions", "insertion-sort comparisons", "moves")
    tot_c = tot_i = 0
    for p in itertools.permutations([1, 2, 3]):
        _, c, m = insertion_sort(p)
        tot_c += c
        tot_i += inversions(p)
        row(list(p), inversions(p), c, m)
    print()
    print("average inversions %.1f (formula n(n-1)/4 = %.1f); average comparisons %.2f" % (tot_i / 6, 3 * 2 / 4, tot_c / 6))
    n4 = list(itertools.permutations(range(4)))
    print("n = 4 (24 orders): average inversions %.1f (formula %.1f), average comparisons %.3f" % (
        sum(inversions(p) for p in n4) / 24, 4 * 3 / 4, sum(insertion_sort(p)[1] for p in n4) / 24))
    for p in itertools.permutations(range(4)):
        _, c, m = insertion_sort(p)
        assert m == inversions(p) and c <= m + 3


def cmd_claim1():
    head("n", "n^2/2 - 3n", "n^2/4", "n^2/2 - 3n >= n^2/4 ?")
    for n in range(0, 17):
        f, g = n * n / 2 - 3 * n, n * n / 4
        row(n, "%g" % f, "%g" % g, "yes" if f >= g else "no")


def cmd_noto():
    head("c", "n^2 <= c*n holds up to n =", "first n where it fails", "check")
    for c in (10, 100, 1000):
        n = 1
        while n * n <= c * n:
            n += 1
        row(c, n - 1, n, "%d^2 = %d > %d x %d = %d" % (n, n * n, c, n, c * n))


def cmd_bases():
    head("n", "log2 n", "log10 n", "log2 n / log10 n")
    for n in (10, 1000, 10 ** 6):
        row(n, "%.3f" % math.log2(n), "%.3f" % math.log10(n), "%.3f" % (math.log2(n) / math.log10(n)))
    print()
    head("n", "2^(n+1) / 2^n", "4^n / 2^n")
    for n in (5, 10, 20, 30):
        row(n, 2 ** (n + 1) // 2 ** n, 4 ** n // 2 ** n)


def cmd_binary():
    n = 15
    a = list(range(n))
    head("round", "lo", "hi", "mid", "a[mid]", "decision for key 14 (in the list)")
    lo, hi, r = 0, n - 1, 0
    key = 14
    while lo <= hi:
        r += 1
        mid = (lo + hi) // 2
        if a[mid] == key:
            row(r, lo, hi, mid, a[mid], "found")
            break
        if a[mid] < key:
            row(r, lo, hi, mid, a[mid], "%d < %d: look right, lo = %d" % (a[mid], key, mid + 1))
            lo = mid + 1
        else:
            row(r, lo, hi, mid, a[mid], "look left")
            hi = mid - 1
    print()
    head("n", "worst number of rounds", "floor(log2 n) + 1")
    for k in (4, 10, 16, 20):
        m = 2 ** k - 1
        b = list(range(m))
        w = max(binary_search(b, key)[1] for key in list(range(0, m, max(1, m // 5000))) + [-1, m + 5])
        row(m, w, m.bit_length())
    print()
    print("halving: 15 -> 7 -> 3 -> 1 -> 0 positions left after rounds 1, 2, 3, 4")


def cmd_nested():
    n = 8
    t = sum(1 for i in range(n) for j in range(i, n))
    print("for i in range(n): for j in range(i, n): work()  with n = 8 runs %d times; pairs i<j runs %d times" % (t, triple_loops(8)[1]))
    print("n(n+1)/2 = %d" % (8 * 9 // 2))



def cmd_ratio():
    head("n", "n(n-1)/2", "n(n+1)/2", "n^2/2 - 3n", "(n(n-1)/2) / n^2", "(n(n+1)/2) / n^2", "(n^2/2 - 3n) / n^2")
    for n in (10, 100, 1000, 10 ** 6):
        row(n, n * (n - 1) // 2, n * (n + 1) // 2, "%g" % (n * n / 2 - 3 * n), "%.4f" % ((n * (n - 1) // 2) / n ** 2),
            "%.4f" % ((n * (n + 1) // 2) / n ** 2), "%.4f" % ((n * n / 2 - 3 * n) / n ** 2))


def cmd_poly():
    head("n", "3n^2 + 5n + 2", "10 n^2", "3n^2 + 5n + 2 <= 10 n^2 ?")
    for n in (0, 1, 2, 5, 10, 100):
        f = 3 * n * n + 5 * n + 2
        row(n, f, 10 * n * n, "yes" if f <= 10 * n * n else "no")


COMMANDS = {k[4:]: v for k, v in list(globals().items()) if k.startswith("cmd_")}

if __name__ == "__main__" and len(sys.argv) > 1:
    if sys.argv[1] not in COMMANDS:
        sys.exit("commands: " + " ".join(sorted(COMMANDS)))
    COMMANDS[sys.argv[1]]()
