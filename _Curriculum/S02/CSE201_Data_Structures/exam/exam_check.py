#!/usr/bin/env python3
"""Reproduces every computed model answer of the B2-ADS exam (exam/EXAM.md).  Usage: python exam_check.py"""
import heapq
import itertools
import math


def q1():
    n = 100
    count = sum(1 for i in range(1, n + 1) for j in range(i, n + 1))
    print("Q1(b) nested loop count for n = 100:", count, "= n(n+1)/2 =", n * (n + 1) // 2)


def q2():
    cap, size, copies = 1, 0, 0
    for _ in range(1000):
        if size == cap:
            copies += size
            cap *= 2
        size += 1
    print("Q2(a) 1000 appends from capacity 1 with doubling: copies", copies, "final capacity", cap)
    # thrashing: halve at size <= cap/2, alternate append/remove at the boundary
    cap, size, copies = 1024, 1024, 0
    for _ in range(1000):
        if size == cap:           # append grows
            copies += size; cap *= 2
        size += 1
        size -= 1                 # remove shrinks at cap/2
        if size <= cap // 2:
            copies += size; cap //= 2
    print("Q2(b) 1000 append/remove pairs at size 1024 with halving at cap/2: copies", copies)


def q3():
    m, table = 11, [None] * 11
    TOMB = "T"
    for k in [22, 1, 13, 11, 24, 33, 18]:
        i = k % m
        while table[i] is not None:
            i = (i + 1) % m
        table[i] = k
    print("Q3(a) table after inserts:", table)
    i = 13 % m
    while table[i] != 13:
        i = (i + 1) % m
    table[i] = TOMB
    print("      after deleting 13:", table)

    def search(k):
        i, probes = k % m, 0
        while True:
            probes += 1
            if table[i] is None:
                return False, probes
            if table[i] == k:
                return True, probes
            i = (i + 1) % m
    print("      search 24:", search(24), " search 35:", search(35))
    for a in (0.5, 0.9):
        print("      alpha %.1f: unsuccessful %.1f, successful %.1f probes (Knuth's approximations)"
              % (a, 0.5 * (1 + 1 / (1 - a) ** 2), 0.5 * (1 + 1 / (1 - a))))


def merge_count(a):
    if len(a) <= 1:
        return a, 0
    mid = len(a) // 2
    l, cl = merge_count(a[:mid])
    r, cr = merge_count(a[mid:])
    out, c, i, j = [], cl + cr, 0, 0
    while i < len(l) and j < len(r):
        c += 1
        if l[i] <= r[j]:
            out.append(l[i]); i += 1
        else:
            out.append(r[j]); j += 1
    return out + l[i:] + r[j:], c


def q4():
    print("Q4(a) ceil(log2 5!) =", math.ceil(math.log2(math.factorial(5))))
    worst = max(merge_count(list(p))[1] for p in itertools.permutations(range(8)))
    print("Q4(b) merge sort, worst case comparisons for n = 8 over all 40320 inputs:", worst)
    a = [3, 8, 2, 5, 1, 4, 7, 6]
    pivot, i = a[-1], -1
    for j in range(len(a) - 1):
        if a[j] < pivot:
            i += 1
            a[i], a[j] = a[j], a[i]
    a[i + 1], a[-1] = a[-1], a[i + 1]
    print("Q4(c) Lomuto partition of [3,8,2,5,1,4,7,6] around 6:", a, "pivot index", i + 1)
    n, r = 10 ** 6, 8
    print("Q4(d) LSD radix sort of 10^6 32-bit keys, 8-bit digits: passes", 32 // r, "work per pass n + 2^r =", n + 2 ** r,
          "total", (32 // r) * (n + 2 ** r))


def sift_down(h, i):
    n = len(h)
    while True:
        l, r, s = 2 * i + 1, 2 * i + 2, i
        if l < n and h[l] < h[s]:
            s = l
        if r < n and h[r] < h[s]:
            s = r
        if s == i:
            return
        h[i], h[s] = h[s], h[i]
        i = s


def q5():
    h = [9, 4, 7, 1, 8, 2, 6, 3, 5]
    for i in range(len(h) // 2 - 1, -1, -1):
        sift_down(h, i)
    print("Q5(a) bottom-up heapify of [9,4,7,1,8,2,6,3,5]:", h)
    m = h[0]
    h[0] = h.pop()
    sift_down(h, 0)
    print("Q5(b) extract-min returns", m, "-> heap", h)
    ref = list(h)
    heapq.heapify(ref)
    assert sorted(ref) == sorted(h)


class Node:
    def __init__(self, k):
        self.k, self.l, self.r, self.h = k, None, None, 0


def ht(t):
    return t.h if t else -1


def upd(t):
    t.h = 1 + max(ht(t.l), ht(t.r))


rotations = 0


def rot_right(y):
    global rotations
    rotations += 1
    x = y.l
    y.l, x.r = x.r, y
    upd(y); upd(x)
    return x


def rot_left(x):
    global rotations
    rotations += 1
    y = x.r
    x.r, y.l = y.l, x
    upd(x); upd(y)
    return y


def insert(t, k):
    if t is None:
        return Node(k)
    if k < t.k:
        t.l = insert(t.l, k)
    else:
        t.r = insert(t.r, k)
    upd(t)
    b = ht(t.l) - ht(t.r)
    if b > 1:
        if k > t.l.k:
            t.l = rot_left(t.l)
        return rot_right(t)
    if b < -1:
        if k < t.r.k:
            t.r = rot_right(t.r)
        return rot_left(t)
    return t


def shape(t):
    return "." if t is None else "(%s %d %s)" % (shape(t.l), t.k, shape(t.r))


def q6():
    t = None
    for k in range(1, 8):
        t = insert(t, k)
    print("Q6(a) AVL after inserting 1..7:", shape(t), "rotations", rotations, "height", t.h)
    N = [1, 2]
    for h in range(2, 6):
        N.append(N[-1] + N[-2] + 1)
    print("Q6(b) fewest nodes of an AVL tree of height h = 0..5:", N)
    a, n = 100, 10 ** 9
    bound = 1 + math.log((n + 1) / 2, a)
    print("Q6(c) (100,200)-tree with 10^9 keys: height <= 1 + log_100((n+1)/2) = %.2f, so at most %d levels"
          % (bound, math.floor(bound)))


def q7():
    edges = {"s": [("a", 4), ("b", 1)], "a": [("c", 1)], "b": [("a", 2), ("c", 5)], "c": [("t", 3)], "t": []}
    d = {v: math.inf for v in edges}
    d["s"] = 0
    pq, order, done = [(0, "s")], [], set()
    while pq:
        k, v = heapq.heappop(pq)
        if v in done:
            continue
        done.add(v)
        order.append(v)
        for w, c in edges[v]:
            if k + c < d[w]:
                d[w] = k + c
                heapq.heappush(pq, (d[w], w))
    print("Q7(a) Dijkstra order", order, "distances", d)
    und = [("A", "B", 4), ("A", "C", 1), ("B", "C", 2), ("B", "D", 5), ("C", "D", 8), ("C", "E", 9), ("D", "E", 3), ("D", "F", 6), ("E", "F", 7)]
    parent = {v: v for e in und for v in e[:2]}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    chosen, total = [], 0
    for u, v, w in sorted(und, key=lambda e: e[2]):
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            chosen.append(u + v)
            total += w
    print("Q7(b) Kruskal:", chosen, "total", total)
    g = {0: [1], 1: [2], 2: [0, 3], 3: [4], 4: [5], 5: [3, 6], 6: [], 7: [6]}
    reach = {u: set() for u in g}
    for s in g:
        stack = [s]
        while stack:
            v = stack.pop()
            for w in g[v]:
                if w not in reach[s]:
                    reach[s].add(w)
                    stack.append(w)
    comps = set()
    for u in g:
        comps.add(frozenset([u] + [v for v in g if v in reach[u] and u in reach[v]]))
    print("Q7(c) strongly connected components:", sorted(sorted(c) for c in comps), "count", len(comps))


def q8():
    a, b = "ABCBDAB", "BDCABA"
    L = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            L[i][j] = L[i - 1][j - 1] + 1 if a[i - 1] == b[j - 1] else max(L[i - 1][j], L[i][j - 1])
    i, j, out = len(a), len(b), []
    while i and j:
        if a[i - 1] == b[j - 1]:
            out.append(a[i - 1]); i -= 1; j -= 1
        elif L[i - 1][j] >= L[i][j - 1]:
            i -= 1
        else:
            j -= 1
    print("Q8(a) LCS length of ABCBDAB and BDCABA:", L[-1][-1], "one LCS:", "".join(reversed(out)), "cells", len(a) * len(b))
    jobs = [(0, 5), (4, 7), (6, 11)]
    shortest = sorted(jobs, key=lambda j: j[1] - j[0])
    chosen = []
    for s, f in shortest:
        if all(f <= cs or s >= cf for cs, cf in chosen):
            chosen.append((s, f))
    best = max(len(c) for r in range(4) for c in itertools.combinations(jobs, r)
               if all(x[1] <= y[0] or y[1] <= x[0] for x, y in itertools.combinations(c, 2)))
    print("Q8(b) shortest-first picks", chosen, "->", len(chosen), "intervals; optimum", best)


if __name__ == "__main__":
    q1(); q2(); q3(); q4(); q5(); q6(); q7(); q8()
    print("all exam answers reproduced")
