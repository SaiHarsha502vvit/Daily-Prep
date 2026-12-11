#!/usr/bin/env python3
"""Grader for Lab 4.  Usage: python check_lab4.py [file.py]   (default: lab4_student.py)"""
import itertools as it
import math
import os
import random
import sys
from fractions import Fraction

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from grading import Grader, first, same                                # noqa: E402

g = Grader("Lab 4", "lab4_student.py")
s = g.s


def t_choose():
    return first(same(s.choose(n, k), math.comb(n, k) if 0 <= k <= n else 0, "choose(%d, %d)" % (n, k)) for n in range(0, 25) for k in range(-2, n + 3)) \
        or same(s.choose(100, 50), math.comb(100, 50), "choose(100, 50) must be exact")


def t_choices():
    kinds = {(True, False): it.permutations, (True, True): lambda x, k: it.product(x, repeat=k),
             (False, False): it.combinations, (False, True): it.combinations_with_replacement}
    return first(same(s.count_choices(n, k, o, r), sum(1 for _ in f(range(n), k)), "n=%d, k=%d, order=%s, repetition=%s" % (n, k, o, r))
                 for n in range(0, 5) for k in range(0, 6) for (o, r), f in kinds.items())


def measures(c):
    m = sum(c)
    return max(c), m - sum(x > 0 for x in c), sum(x for x in c if x > 1)


def distributions(m, k):
    if k == 1:
        yield (m,)
    else:
        for x in range(m + 1):
            for rest in distributions(m - x, k - 1):
                yield (x,) + rest


def t_minima():
    for m in range(0, 10):
        for k in range(1, 6):
            all_ = [measures(c) for c in distributions(m, k)]
            p = same(s.collision_minima(m, k), tuple(min(x[i] for x in all_) for i in range(3)), "collision_minima(%d, %d), compared with every distribution" % (m, k))
            if p:
                return p
    return same(s.collision_minima(300, 256), (2, 44, 45), "300 devices, 256 addresses")


def t_construction():
    for m, k in [(m, k) for m in range(0, 14) for k in range(1, 7)] + [(300, 256), (300, 254), (1000, 3)]:
        low = (math.ceil(m / k), max(0, m - k), m - k + 1 if m > k else 0)
        for w in range(3):
            c = s.construction(m, k, w)
            if len(c) != k or sum(c) != m or min(c) < 0:
                return "construction(%d, %d, %d) is not a distribution of %d devices on %d addresses" % (m, k, w, m, k)
            if measures(c)[w] != low[w]:
                return "construction(%d, %d, %d) reaches %d, the minimum is %d" % (m, k, w, measures(c)[w], low[w])


def t_birthday():
    for days in range(1, 6):
        for n in range(0, 7):
            share = sum(len(set(x)) < n for x in it.product(range(days), repeat=n))
            p = same(s.shared_birthday(n, days), Fraction(share, days ** n), "shared_birthday(%d, %d)" % (n, days))
            if p:
                return p
    p22, p23 = s.shared_birthday(22, 365), s.shared_birthday(23, 365)
    return None if p22 < Fraction(1, 2) < p23 else "22 people: %.4f, 23 people: %.4f" % (p22, p23)


def t_monotone():
    def one(seq):
        arg, n = list(seq), math.isqrt(len(seq) - 1)
        r = s.monotone(arg)
        i = iter(seq)
        if not all(x in i for x in r):
            return "%r is not a subsequence of %r" % (r, list(seq))
        if not (all(x < y for x, y in zip(r, r[1:])) or all(x > y for x, y in zip(r, r[1:]))):
            return "%r is neither increasing nor decreasing" % r
        return None if len(r) >= n + 1 else "%r from %r has %d members, the theorem promises %d" % (r, list(seq), len(r), n + 1)
    rnd = random.Random(101)
    p = first(one(q) for k in (2, 5) for q in it.permutations(range(k)))
    return p or first(one(rnd.sample(range(1000), k)) for k in (10, 17, 26, 101) for _ in range(40)) or one([3 * a + b for a in range(3) for b in (2, 1, 0)] + [99])


def t_levels():
    def want(a, b, d, n):
        out, calls = [], 1
        while n > 1:
            out, calls, n = out + [calls * n ** d], calls * a, n // b
        return out + [calls]
    for a, b, d, n in [(1, 2, 1, 8), (2, 2, 1, 8), (4, 2, 1, 8), (3, 3, 0, 81), (7, 2, 2, 64), (2, 4, 1, 256), (4, 2, 2, 1), (5, 10, 3, 1000)]:
        p = same(s.level_work(a, b, d, n), want(a, b, d, n), "level_work(%d, %d, %d, %d)" % (a, b, d, n))
        if p:
            return p


def t_h():
    known = {0: (1, 1), 1: (1, 1)}

    def h(n):
        if n not in known:
            (c1, v1), (c2, v2) = h(n // 2), h(n // 4)
            known[n] = 1 + c1 + c2, v1 + v2 + n
        return known[n]
    p = first(same(s.running_time_and_value(n), h(n), "n = %d: (calls, value)" % n) for n in range(0, 600))
    if p:
        return p
    return first(same(s.running_time_and_value(n), h(n), "n = %d: (calls, value)" % n) for n in (2 ** 20, 10 ** 9 + 7, 10 ** 18))


g.check("choose: n = 0..24, k outside the range, large values exact", t_choose)
g.check("count_choices: compared with complete lists, n up to 4, k up to 5", t_choices)
g.check("collision_minima: compared with every distribution, m up to 9, k up to 5", t_minima)
g.check("construction: reaches each minimum", t_construction)
g.check("shared_birthday: compared with complete lists; 23 is the first above one half", t_birthday)
g.check("monotone: all orders of 2 and 5 numbers, random longer ones", t_monotone)
g.check("level_work: shrinking, equal and growing levels", t_levels)
g.check("running_time_and_value: two different numbers, also for 10**18", t_h)
g.done()
