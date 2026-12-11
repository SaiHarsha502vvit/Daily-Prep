#!/usr/bin/env python3
"""Grader for Lab 2.  Usage: python check_lab2.py [file.py]   (default: lab2_student.py)"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from grading import Grader, first, same                                # noqa: E402

g = Grader("Lab 2", "lab2_student.py")
s = g.s


def slow_prime(n):
    return n > 1 and all(n % d for d in range(2, n))


def t_first():
    euler = lambda n: slow_prime(n * n + n + 41)
    return first([same(s.first_counterexample(euler, range(40)), None, "n^2+n+41 prime, n = 0..39"),
                  same(s.first_counterexample(euler, range(100)), 40, "n^2+n+41 prime, n = 0..99"),
                  same(s.first_counterexample(lambda n: n > 0, range(5)), 0, "the counterexample 0 must not be mistaken for 'none'"),
                  same(s.first_counterexample(lambda n: False, []), None, "no numbers, no counterexample")])


def t_verdict():
    cases = [((8, 8, None), "proved"), ((8, 7, None), "evidence only"), ((None, 10 ** 6, None), "evidence only"), ((None, 3, 2), "refuted"),
             ((8, 1, (True, False, True)), "refuted"), ((0, 0, None), "proved"), ((None, 1, 0), "refuted"), ((5, 5, False), "refuted")]
    return first(same(s.verdict(*a), w, "verdict%r" % (a,)) for a, w in cases)


def t_prime():
    p = first(same(s.is_prime(n), slow_prime(n), "is_prime(%d)" % n) for n in range(-5, 1500))
    return p or first(same(s.is_prime(n), w, "is_prime(%d)" % n) for n, w in ((30031, False), (2047, False), (999983, True), (1000003 ** 2, False)))


class Counted(int):
    """An integer that counts the remainders taken of it."""
    count = 0

    def __mod__(self, d):
        Counted.count += 1
        return int(self) % d


def t_prime_cost():
    Counted.count = 0
    s.is_prime(Counted(999983))
    return None if Counted.count <= 1000 else "is_prime(999983) took %d remainders; sqrt(999983) is about 1000" % Counted.count


def t_proved():
    cases = [(({1}, 1, 2, 6), [1, 2, 3, 4, 5, 6]), (({0}, 2, 2, 9), [0, 2, 4, 6, 8]), (({0, 1}, 2, 2, 5), [0, 1, 2, 3, 4, 5]),
             (({1}, 1, 3, 6), [1]), ((set(), 1, 1, 9), []), (({12, 13, 14, 15}, 4, 16, 20), list(range(12, 21))),
             (({12}, 4, 16, 30), [12, 16, 20, 24, 28]), (({5}, 1, 1, 8), [5, 6, 7, 8]), (({3, 40}, 1, 10, 12), [3])]
    return first(same(s.proved_numbers(set(a[0]), *a[1:]), w, "proved_numbers%r" % (a,)) for a, w in cases)


def t_stamps():
    def one(n):
        r, possible = s.stamps(n), any((n - 5 * b) % 4 == 0 for b in range(n // 5 + 1))
        if not possible:
            return same(r, None, "stamps(%d)" % n)
        if not (isinstance(r, tuple) and len(r) == 2 and min(r) >= 0 and 4 * r[0] + 5 * r[1] == n):
            return "stamps(%d) = %r does not pay %d cents" % (n, r, n)
        if n >= 16 and r[0] != s.stamps(n - 4)[0] + 1:
            return "stamps(%d) = %r does not use the solution for %d" % (n, r, n - 4)
    return first(one(n) for n in range(0, 300))


def t_trace():
    def one(a):
        t = s.sum_trace(a)
        return same(t, [(i, sum(a[:i])) for i in range(len(a) + 1)], "sum_trace(%r)" % a)
    return first(one(a) for a in ([4, 1, 7], [], [5], [-1, 1, -1, 1]))


class Looks:
    """An array that counts every look. It has no list methods, so "x in arr" also looks at the elements one by one."""
    n = 0

    def __init__(self, values):
        self.values = values

    def __len__(self):
        return len(self.values)

    def __getitem__(self, i):
        Looks.n += 1
        if not 0 <= i < len(self):
            raise IndexError("index %r outside 0..%d" % (i, len(self) - 1))
        return self.values[i]


def t_search():
    for n in range(0, 40):
        a = [3 * i for i in range(n)]
        for t in range(-2, 3 * n + 2):
            Looks.n, arr = 0, Looks(a)
            r = s.binary_search(arr, t)
            if (t in a and (r == -1 or a[r] != t)) or (t not in a and r != -1):
                return "binary_search on %d multiples of 3, target %d: got %r" % (n, t, r)
            if Looks.n > 2 * n.bit_length():
                return "binary_search looked %d times at an array of %d elements" % (Looks.n, n)
    r = s.binary_search([2, 2, 2, 5], 2)
    return None if r in (0, 1, 2) else "binary_search([2,2,2,5], 2) = %r" % r


g.check("first_counterexample: also when it is 0, also on no numbers", t_first)
g.check("verdict: proved, refuted or evidence only", t_verdict)
g.check("is_prime: compared with a slow test for -5..1499, squares of primes included", t_prime)
g.check("is_prime: stops at the square root", t_prime_cost)
g.check("proved_numbers: bases and step together", t_proved)
g.check("stamps: correct for 0..299, and the answer for n is the one for n - 4 plus one stamp", t_stamps)
g.check("sum_trace: the invariant at every test, also for the empty array", t_trace)
g.check("binary_search: every target in arrays of 0 to 39 elements", t_search)
g.done()
