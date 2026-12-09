"""Lecture L01: count operations instead of timing them.  Usage: python l01_count_ops.py"""
import random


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


if __name__ == "__main__":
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
