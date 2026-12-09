"""Reproduces every number in the worked solutions of Sheet 7 (exercises/SHEET7_Greedy_And_Dynamic_Programming.md).

Run:  python sheet7_check.py      (Python 3.10+, nothing to install)
Prints the computed answers of each exercise and ends with 'all sheet 7 answers reproduced' (exit 0),
or stops with a failed assert. Every optimum is cross-checked by brute force.
"""
import heapq
import itertools
from fractions import Fraction


# ---------------------------------------------------------------- shared helpers
def min_coins(den, top):
    inf = 10 ** 9
    opt = [0] + [inf] * top
    for a in range(1, top + 1):
        opt[a] = 1 + min(opt[a - c] for c in den if c <= a)
    return opt


def greedy_coins(den, a):
    n = 0
    for c in sorted(den, reverse=True):
        n += a // c
        a %= c
    return n


def compatible(x, y):  # half-open [s, f)
    return x[1] <= y[0] or y[1] <= x[0]


def brute_best_set(iv, weight=lambda x: 1):
    best, bs = -1, None
    for mask in range(1 << len(iv)):
        s = [iv[i] for i in range(len(iv)) if mask >> i & 1]
        if all(compatible(a, b) for a, b in itertools.combinations(s, 2)):
            w = sum(weight(x) for x in s)
            if w > best:
                best, bs = w, s
    return best, bs


def greedy_scan(iv, key):
    kept = []
    for x in sorted(iv, key=key):
        if all(compatible(k, x) for k in kept):
            kept.append(x)
    return kept


def knap_table(items, W):
    n = len(items)
    t = [[0] * (W + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w, v = items[i - 1]
        for c in range(W + 1):
            t[i][c] = t[i - 1][c]
            if c >= w:
                t[i][c] = max(t[i][c], t[i - 1][c - w] + v)
    return t


def knap_pick(items, t, W):
    picked, c = [], W
    for i in range(len(items), 0, -1):
        if t[i][c] != t[i - 1][c]:
            picked.append(i)
            c -= items[i - 1][0]
    return picked[::-1]


def knap_brute(items, W):
    best = 0
    for mask in range(1 << len(items)):
        s = [items[i] for i in range(len(items)) if mask >> i & 1]
        if sum(w for w, _ in s) <= W:
            best = max(best, sum(v for _, v in s))
    return best


# ---------------------------------------------------------------- Exercise 1
def ex1():
    den = [1, 6, 10]
    opt = min_coins(den, 100)
    bad = [a for a in range(1, 101) if greedy_coins(den, a) != opt[a]]
    print("E1  denominations 1,6,10: first amount where greedy is not optimal:", bad[0],
          "- greedy", greedy_coins(den, bad[0]), "optimum", opt[bad[0]])
    print("E1  opt(0..12):", opt[:13])
    print("E1  failing amounts 1..100:", len(bad), "first ten:", bad[:10])
    assert bad[0] == 12 and greedy_coins(den, 12) == 3 and opt[12] == 2
    assert opt[:13] == [0, 1, 2, 3, 4, 5, 1, 2, 3, 4, 1, 2, 2]
    assert len(bad) == 54 and bad[:10] == [12, 13, 14, 15, 18, 19, 22, 23, 24, 25]
    big = min_coins([1, 2, 5, 10, 20, 50], 1000)
    assert all(greedy_coins([1, 2, 5, 10, 20, 50], a) == big[a] for a in range(1, 1001))
    print("E1  denominations 1,2,5,10,20,50: greedy optimal for every amount 1..1000 (evidence, not a proof)")


# ---------------------------------------------------------------- Exercise 2
IV2 = [(0, 2), (1, 7), (2, 8), (3, 5), (3, 9), (5, 8), (7, 9), (8, 10)]


def ex2():
    fin = greedy_scan(IV2, key=lambda x: (x[1], x[0]))
    sta = greedy_scan(IV2, key=lambda x: (x[0], x[1]))
    sho = greedy_scan(IV2, key=lambda x: (x[1] - x[0], x[0]))
    best, _ = brute_best_set(IV2)
    print("E2  earliest finish:", fin, "size", len(fin))
    print("E2  earliest start :", sta, "size", len(sta))
    print("E2  shortest first :", sho, "size", len(sho))
    print("E2  optimum size (brute force over", 2 ** len(IV2), "subsets):", best)
    assert len(fin) == best == 4 and len(sta) == 3 and len(sho) == 3


# ---------------------------------------------------------------- Exercise 3
def completion_sum(order, weights=None):
    t = total = 0
    for j in order:
        t += j[0]
        total += t * (j[1] if weights else 1)
    return total


def ex3():
    p = [4, 2, 7, 1, 3]
    jobs = [(x, 1) for x in p]
    spt = sorted(jobs)
    lpt = sorted(jobs, reverse=True)
    brute = min(completion_sum(o) for o in itertools.permutations(jobs))
    print("E3  p =", p, "SPT order", [j[0] for j in spt], "sum of completion times", completion_sum(spt),
          "| longest first", completion_sum(lpt), "| brute force over 120 orders", brute)
    assert completion_sum(spt) == brute == 37 and completion_sum(lpt) == 65
    wj = [(3, 1), (2, 4), (4, 2), (1, 1)]  # (processing time, weight)
    spt_w = sorted(wj)
    smith = sorted(wj, key=lambda j: Fraction(j[0], j[1]))
    brute_w = min(completion_sum(o, True) for o in itertools.permutations(wj))
    print("E3  weighted jobs (p,w) =", wj)
    print("E3  shortest first:", spt_w, "cost", completion_sum(spt_w, True))
    print("E3  by ratio p/w  :", smith, "cost", completion_sum(smith, True), "| brute force", brute_w)
    assert completion_sum(spt_w, True) == 39 and completion_sum(smith, True) == brute_w == 35
    assert smith == [(2, 4), (1, 1), (4, 2), (3, 1)]
    two = [(1, 1), (2, 10)]
    print("E3  two jobs (1,1),(2,10): shortest first", completion_sum(sorted(two), True), "other order", completion_sum(two[::-1], True))
    assert completion_sum(sorted(two), True) == 31 and completion_sum(two[::-1], True) == 23


# ---------------------------------------------------------------- Exercise 4
def huffman_lengths(freqs):
    heap = [(f, i, (i,)) for i, f in enumerate(freqs)]
    heapq.heapify(heap)
    length = [0] * len(freqs)
    nid = len(freqs)
    merges = []
    while len(heap) > 1:
        a = heapq.heappop(heap)
        b = heapq.heappop(heap)
        merges.append((a[0], b[0], a[0] + b[0]))
        for s in a[2] + b[2]:
            length[s] += 1
        heapq.heappush(heap, (a[0] + b[0], nid, a[2] + b[2]))
        nid += 1
    return length, merges


def all_full_tree_length_vectors(n):
    out = []
    for lens in itertools.product(range(1, n), repeat=n):
        if sum(Fraction(1, 2 ** l) for l in lens) == 1:
            out.append(lens)
    return out


def ex4():
    freqs = [30, 25, 20, 10, 8, 7]
    length, merges = huffman_lengths(freqs)
    cost = sum(f * l for f, l in zip(freqs, length))
    print("E4  frequencies", freqs, "merges (x, y -> x+y):", merges)
    print("E4  code lengths", length, "cost", cost, "bits per 100 symbols; fixed length 3 bits: 300")
    best = min(sum(f * l for f, l in zip(freqs, v)) for v in all_full_tree_length_vectors(6))
    print("E4  best over all full binary trees with 6 leaves:", best)
    assert merges == [(7, 8, 15), (10, 15, 25), (20, 25, 45), (25, 30, 55), (45, 55, 100)]
    assert cost == best == 240 and length == [2, 2, 2, 3, 4, 4]
    t = [1, 1, 2, 2]
    c1 = sum(f * l for f, l in zip(t, [2, 2, 2, 2]))
    c2 = sum(f * l for f, l in zip(t, [3, 3, 2, 1]))
    print("E4  frequencies 1,1,2,2: lengths 2,2,2,2 cost", c1, "; lengths 3,3,2,1 cost", c2)
    assert c1 == c2 == 12


# ---------------------------------------------------------------- Exercise 5
def edit_table(a, b):
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
    return d


def edit_script(a, b, d):
    i, j, ops = len(a), len(b), []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            ops.append(("keep " if a[i - 1] == b[j - 1] else "replace ") + a[i - 1] + (" by " + b[j - 1] if a[i - 1] != b[j - 1] else ""))
            i -= 1
            j -= 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            ops.append("delete " + a[i - 1])
            i -= 1
        else:
            ops.append("insert " + b[j - 1])
            j -= 1
    return ops[::-1]


def edit_brute(a, b):  # plain recursion, independent of the table
    from functools import lru_cache

    @lru_cache(None)
    def f(i, j):
        if i == 0:
            return j
        if j == 0:
            return i
        return min(f(i - 1, j) + 1, f(i, j - 1) + 1, f(i - 1, j - 1) + (a[i - 1] != b[j - 1]))

    return f(len(a), len(b))


def ex5():
    a, b = "GARDEN", "HARVEST"
    d = edit_table(a, b)
    print("E5  edit distance", a, "->", b, "=", d[len(a)][len(b)], "; cells (n+1)(m+1) =", (len(a) + 1) * (len(b) + 1))
    for row in d:
        print("E5   ", " ".join("%2d" % x for x in row))
    ops = edit_script(a, b, d)
    print("E5  one optimal script:", "; ".join(ops))
    cost = sum(1 for o in ops if not o.startswith("keep"))
    assert d[6][7] == edit_brute(a, b) == cost == 4
    assert d[0] == list(range(8)) and [r[0] for r in d] == list(range(7))
    assert d[6] == [6, 6, 5, 4, 4, 3, 3, 4] and d[3] == [3, 3, 2, 1, 2, 3, 4, 5]
    assert ops == ['replace G by H', 'keep A', 'keep R', 'replace D by V', 'keep E', 'insert S', 'replace N by T']


# ---------------------------------------------------------------- Exercise 6
def ex6():
    items = [(5, 10), (4, 40), (6, 30), (3, 50)]
    W = 10
    t = knap_table(items, W)
    picked = knap_pick(items, t, W)
    print("E6  items (w,v)", items, "W =", W, "optimum", t[4][W], "items picked", picked, "brute force", knap_brute(items, W))
    for i in range(5):
        print("E6   row", i, t[i])
    assert t[4][W] == knap_brute(items, W) == 90 and picked == [2, 4]
    n, Wbig = 50, 10 ** 9
    print("E6  n=50, W=10^9: cells", n * (Wbig + 1), "; one row of ints", 4 * (Wbig + 1), "bytes; W=2^64: cells per item", 2 ** 64 + 1)
    assert n * (Wbig + 1) == 50000000050 and 4 * (Wbig + 1) == 4000000004
    print("E6  bits of W=10^9:", Wbig.bit_length(), " bits of 2W:", (2 * Wbig).bit_length())
    assert Wbig.bit_length() == 30 and (2 * Wbig).bit_length() == 31
    n2 = 20
    print("E6  W <= n^2 with n=20 gives at most", n2 * (n2 ** 2 + 1), "cells")
    assert n2 * (n2 ** 2 + 1) == 8020


# ---------------------------------------------------------------- Exercise 7
JOBS7 = [(0, 4, 5), (1, 3, 3), (2, 6, 12), (4, 7, 4), (5, 9, 6), (6, 10, 8), (8, 11, 3), (9, 12, 7)]  # (start, finish, weight)


def wis(jobs):
    s = sorted(jobs, key=lambda x: (x[1], x[0]))
    n = len(s)
    p = [0] * (n + 1)
    for j in range(1, n + 1):
        p[j] = max([i for i in range(1, j) if s[i - 1][1] <= s[j - 1][0]], default=0)
    opt = [0] * (n + 1)
    for j in range(1, n + 1):
        opt[j] = max(opt[j - 1], s[j - 1][2] + opt[p[j]])
    chosen, j = [], n
    while j > 0:
        if opt[j] == opt[j - 1]:
            j -= 1
        else:
            chosen.append(s[j - 1])
            j = p[j]
    return s, p, opt, chosen[::-1]


def ex7():
    s, p, opt, chosen = wis(JOBS7)
    best, _ = brute_best_set([x for x in JOBS7], weight=lambda x: x[2])
    g = greedy_scan(JOBS7, key=lambda x: (x[1], x[0]))
    gw = sum(x[2] for x in g)
    print("E7  jobs sorted by finish:", s)
    print("E7  p(1..8):", p[1:])
    print("E7  OPT(0..8):", opt)
    print("E7  chosen:", chosen, "weight", sum(x[2] for x in chosen), "| brute force", best)
    print("E7  earliest finish first:", g, "weight", gw)
    assert opt[-1] == best and sum(x[2] for x in chosen) == best


# ---------------------------------------------------------------- Exercise 8
def ex8():
    items = [(5, 14), (4, 10), (3, 8), (6, 15)]
    W = 10
    order = sorted(items, key=lambda x: Fraction(x[1], x[0]), reverse=True)
    g, cap = 0, W
    for w, v in order:
        if w <= cap:
            cap -= w
            g += v
    frac, cap = Fraction(0), W
    for w, v in order:
        if w <= cap:
            cap -= w
            frac += v
        else:
            frac += Fraction(v * cap, w)
            break
    t = knap_table(items, W)
    picked = knap_pick(items, t, W)
    print("E8  ratio order", order, "ratio greedy (whole items)", g, "fractional value", frac, "0/1 optimum", t[4][W], "picked", picked)
    for i in range(5):
        print("E8   row", i, t[i])
    assert g == 22 and frac == 27 and t[4][W] == knap_brute(items, W) == 25 and picked == [2, 4]
    n, Wb = 100, 10 ** 6
    print("E8  n=100, W=10^6: cells", n * (Wb + 1), "; one row of ints", 4 * (Wb + 1), "bytes; full table of ints", 4 * (n + 1) * (Wb + 1), "bytes")
    assert n * (Wb + 1) == 100000100 and 4 * (Wb + 1) == 4000004 and 4 * (n + 1) * (Wb + 1) == 404000404


if __name__ == "__main__":
    for f in (ex1, ex2, ex3, ex4, ex5, ex6, ex7, ex8):
        f()
        print()
    print("all sheet 7 answers reproduced")
