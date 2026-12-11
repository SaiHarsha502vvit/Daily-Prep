"""Reproduces every number in the worked solutions of Sheet 3 (exercises/SHEET3_Sorting.md).

Run:  python sheet3_check.py      (Python 3.10+, nothing to install)
Prints one line per exercise and ends with 'all sheet 3 answers reproduced' (exit 0), or fails an assert.
"""
import math
from fractions import Fraction as F

cnt = 0


def lt(a, b):
    """a < b, counting the comparison."""
    global cnt
    cnt += 1
    return a < b


def insertion(a):
    global cnt
    cnt = 0
    a = a[:]
    for i in range(1, len(a)):
        k, j = a[i], i - 1
        while j >= 0 and lt(k, a[j]):
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = k
    return cnt


def selection(a):
    global cnt
    cnt = 0
    a = a[:]
    for i in range(len(a) - 1):
        m = i
        for j in range(i + 1, len(a)):
            if lt(a[j], a[m]):
                m = j
        a[i], a[m] = a[m], a[i]
    return cnt


def bubble(a):
    global cnt
    cnt = 0
    a = a[:]
    for p in range(len(a) - 1):
        swapped = False
        for j in range(len(a) - 1 - p):
            if lt(a[j + 1], a[j]):
                a[j], a[j + 1] = a[j + 1], a[j]
                swapped = True
        if not swapped:
            break
    return cnt


def merge_runs(left, right):
    i = j = c = 0
    out = []
    while i < len(left) and j < len(right):
        c += 1
        if right[j] < left[i]:
            out.append(right[j]); j += 1
        else:
            out.append(left[i]); i += 1
    return c, out + left[i:] + right[j:]


def merge_sort_log(a, lo, hi, log):
    if hi - lo < 2:
        return
    mid = lo + (hi - lo) // 2
    merge_sort_log(a, lo, mid, log)
    merge_sort_log(a, mid, hi, log)
    c, merged = merge_runs(a[lo:mid], a[mid:hi])
    a[lo:hi] = merged
    log.append((lo, hi, c))


def W(n):
    return 0 if n < 2 else W(n // 2) + W(n - n // 2) + n - 1


def lg_fact_ceil(n):
    return math.ceil(math.lgamma(n + 1) / math.log(2) - 1e-9)


def part3(a, lo, hi, p):
    """Three-way partition of a[lo..hi] around the value p; one comparison per element."""
    a = a[:]
    lt_, i, gt, c = lo, lo, hi, 0
    while i <= gt:
        c += 1
        if a[i] < p:
            a[lt_], a[i] = a[i], a[lt_]; lt_ += 1; i += 1
        elif a[i] > p:
            a[i], a[gt] = a[gt], a[i]; gt -= 1
        else:
            i += 1
    return a, lt_, gt, c


def heap_sort_count(a):
    a = a[:]
    c = [0]

    def sift(i, n):
        while 2 * i + 1 < n:
            ch = 2 * i + 1
            if ch + 1 < n:
                c[0] += 1
                if a[ch + 1] > a[ch]:
                    ch += 1
            c[0] += 1
            if a[ch] <= a[i]:
                return
            a[i], a[ch] = a[ch], a[i]
            i = ch

    n = len(a)
    for i in range(n // 2 - 1, -1, -1):
        sift(i, n)
    built, built_cmp = a[:], c[0]
    steps = []
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        before = c[0]
        sift(0, end)
        steps.append((a[:], c[0] - before))
    return built, built_cmp, steps, c[0]


def heap_sort_records(a):
    """Max-heap sort of (key, label) records, comparing keys only."""
    a = a[:]

    def sift(i, n):
        while 2 * i + 1 < n:
            ch = 2 * i + 1
            if ch + 1 < n and a[ch + 1][0] > a[ch][0]:
                ch += 1
            if a[ch][0] <= a[i][0]:
                return
            a[i], a[ch] = a[ch], a[i]
            i = ch

    for i in range(len(a) // 2 - 1, -1, -1):
        sift(i, len(a))
    for end in range(len(a) - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        sift(0, end)
    return a


def main():
    # Exercise 1
    A = [5, 2, 4, 6, 1, 3]
    assert (insertion(A), selection(A), bubble(A)) == (12, 15, 15)
    assert (insertion([1, 2, 3, 4, 5, 6]), selection([1, 2, 3, 4, 5, 6]), bubble([1, 2, 3, 4, 5, 6])) == (5, 15, 5)
    inv = sum(1 for i in range(6) for j in range(i + 1, 6) if A[i] > A[j])
    assert inv == 9
    print("Ex 1: insertion 12, selection 15, bubble 15; sorted 1..6: 5, 15, 5; inversions of 5 2 4 6 1 3 = 9")

    # Exercise 2
    assert merge_runs([2, 7, 9, 14], [1, 8, 10, 11, 15]) == (8, [1, 2, 7, 8, 9, 10, 11, 14, 15])
    assert merge_runs([1, 2, 3, 4], [5, 6, 7, 8, 9])[0] == 4
    a, log = [6, 2, 9, 4, 1, 8, 3, 5], []
    merge_sort_log(a, 0, 8, log)
    assert log == [(0, 2, 1), (2, 4, 1), (0, 4, 3), (4, 6, 1), (6, 8, 1), (4, 8, 3), (0, 8, 7)] and sum(c for _, _, c in log) == 17
    b, log2 = [1, 2, 3, 4, 5, 6, 7, 8], []
    merge_sort_log(b, 0, 8, log2)
    assert sum(c for _, _, c in log2) == 12
    print("Ex 2: merge 4+5 runs = 8 comparisons; best case 4; merge sort of 6 2 9 4 1 8 3 5 = 17; sorted 8 = 12")

    # Exercise 3: stability counterexamples
    def selection_rec(r):
        r = r[:]
        for i in range(len(r) - 1):
            m = i
            for j in range(i + 1, len(r)):
                if r[j][0] < r[m][0]:
                    m = j
            r[i], r[m] = r[m], r[i]
        return r

    assert selection_rec([(2, 'a'), (2, 'b'), (1, 'c')]) == [(1, 'c'), (2, 'b'), (2, 'a')]

    def lomuto_rec(a, lo, hi):
        if lo >= hi:
            return
        p, i = a[hi], lo - 1
        for j in range(lo, hi):
            if a[j][0] < p[0]:
                i += 1
                a[i], a[j] = a[j], a[i]
        a[i + 1], a[hi] = a[hi], a[i + 1]
        lomuto_rec(a, lo, i)
        lomuto_rec(a, i + 2, hi)

    r = [(1, 'a'), (1, 'b')]
    lomuto_rec(r, 0, 1)
    assert r == [(1, 'b'), (1, 'a')]
    assert all(selection_rec([(x, 'a'), (y, 'b')]) == sorted([(x, 'a'), (y, 'b')], key=lambda t: t[0]) for x in (1, 2) for y in (1, 2))   # two records are too few for selection sort
    assert heap_sort_records([(2, 'a'), (2, 'b')]) == [(2, 'b'), (2, 'a')]
    print("Ex 3: selection turns 2a 2b 1c into 1c 2b 2a; Lomuto turns 1a 1b into 1b 1a; heap sort turns 2a 2b into 2b 2a")

    # Exercise 4
    assert round(1 / math.log2(1.5), 4) == 1.7095 and round(1 / math.log2(10 / 9), 3) == 6.579
    print("Ex 4: 1/lg(3/2) = 1.7095, 1/lg(10/9) = 6.579")

    # Exercise 5
    assert [lg_fact_ceil(n) for n in (4, 5, 7, 8, 10, 1000)] == [5, 7, 13, 16, 22, 8530]
    assert [W(n) for n in (7, 8, 10, 1000)] == [14, 17, 25, 8977]
    assert 2 ** 12 == 4096 < math.factorial(7) == 5040 <= 2 ** 13
    print("Ex 5: ceil(lg n!) for n = 4,5,7,8,10,1000 is 5,7,13,16,22,8530; merge sort worst for 7,8,10,1000 is 14,17,25,8977")

    # Exercise 6
    C = [F(0), F(0)]
    for n in range(2, 6):
        C.append(n - 1 + F(2, n) * sum(C[:n]))
    assert C[5] == F(37, 5)
    assert sum(F(2, j - i + 1) for i in range(1, 6) for j in range(i + 1, 6)) == F(37, 5)
    assert 2 * 6 * sum(F(1, k) for k in range(1, 6)) - 20 == F(37, 5)
    print("Ex 6: expected comparisons for n = 5 is 37/5 = 7.4 (three ways)")

    # Exercise 8
    arr = [7, 2, 9, 4, 4, 1, 8, 4]
    b1, l1, g1, c1 = part3(arr, 0, 7, 4)
    assert (b1, l1, g1, c1) == ([2, 1, 4, 4, 4, 8, 9, 7], 2, 4, 8)
    b2, l2, g2, c2 = part3(b1, 5, 7, 9)
    assert (b2, l2, g2, c2) == ([2, 1, 4, 4, 4, 8, 7, 9], 7, 7, 3)
    b3, l3, g3, c3 = part3(b2, 5, 6, 8)
    assert (b3, l3, g3, c3) == ([2, 1, 4, 4, 4, 7, 8, 9], 6, 6, 2) and b3[5] == sorted(arr)[5] == 7 and c1 + c2 + c3 == 13
    print("Ex 8: quickselect trace with pivots 4, 9, 8 returns 7 after 8 + 3 + 2 = 13 comparisons")

    # Exercise 9
    built, built_cmp, steps, total = heap_sort_count([4, 10, 3, 5, 1])
    assert built == [10, 5, 3, 4, 1] and built_cmp == 6 and total == 12
    assert steps == [([5, 4, 3, 1, 10], 3), ([4, 1, 3, 5, 10], 2), ([3, 1, 4, 5, 10], 1), ([1, 3, 4, 5, 10], 0)]
    print("Ex 9: heap sort of 4 10 3 5 1: build 6 comparisons, then 3, 2, 1, 0; total 12")

    # Exercise 10
    keys = [4, 2, 2, 8, 3, 3, 1]
    count = [0] * 10
    for x in keys:
        count[x + 1] += 1
    for v in range(9):
        count[v + 1] += count[v]
    assert count[:9] == [0, 0, 1, 3, 5, 6, 6, 6, 6]
    out = [None] * len(keys)
    for x in keys:
        out[count[x]] = x
        count[x] += 1
    assert out == [1, 2, 2, 3, 3, 4, 8]
    cost = lambda n, b, r: (math.ceil(b / r), math.ceil(b / r) * (3 * n + 2 ** r))
    n = 2 ** 20
    assert [cost(n, 64, r) for r in (8, 11, 16, 22)] == [(8, 25167872), (6, 18886656), (4, 12845056), (3, 22020096)]
    assert 3 * n + 2 ** 20 == 4194304
    assert sorted([21, 11, 22, 12], key=lambda x: x % 10) == [21, 11, 22, 12]
    assert sorted(sorted([21, 11, 22, 12], key=lambda x: x % 10), key=lambda x: x // 10) == [11, 12, 21, 22]
    print("Ex 10: first-slot table 0 0 1 3 5 6 6 6 6; radix costs for 64-bit keys, n = 2^20: 25,167,872 / 18,886,656 / 12,845,056 / 22,020,096")
    print("all sheet 3 answers reproduced")


if __name__ == "__main__":
    main()
