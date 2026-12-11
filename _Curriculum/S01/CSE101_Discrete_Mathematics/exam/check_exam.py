#!/usr/bin/env python3
"""Recomputes the numbers and the finite claims in the model answers of the final exam.

  python check_exam.py

Each check computes an answer and looks for it in the exam page. The proofs in the model answers were checked by reading.
"""
import os
import re
import sys
from fractions import Fraction
from itertools import combinations, product

TF = (False, True)
PAGE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "final_exam.md"), encoding="utf-8").read()
CHECKS = []


def check(question):
    def add(test):
        CHECKS.append((question, test))
        return test
    return add


def imp(p, q):
    return not p or q


@check(1)
def _(shows):
    for d, t, r in product(TF, repeat=3):
        assert imp(d, t and r) == imp(not t or not r, not d)
        assert imp(d, imp(t, r)) == imp(d and t, r)
    assert imp(False, True) and not imp(True, False)                       # ready, but not started


@check(2)
def _(shows):
    opens = {(1, 1), (2, 2)}
    assert all(any((u, r) in opens for u in (1, 2)) for r in (1, 2))
    assert not any(all((u, r) in opens for r in (1, 2)) for u in (1, 2))
    for bits in product(TF, repeat=9):                                     # (b) on all tables with 3 users and 3 rooms
        if any(all(bits[3 * u + r] for r in range(3)) for u in range(3)):
            assert all(any(bits[3 * u + r] for u in range(3)) for r in range(3))


@check(3)
def _(shows):
    assert all((3 * n + 5) % 2 == 1 for n in range(-200, 200, 2))
    assert 100 % 3 == 1 and all(6 * x + 9 * y != 100 for x in range(-100, 100) for y in range(-100, 100))
    splits = {k: [(i, k + 1 - i) for i in range(k + 1) if 0 <= k + 1 - i <= k] for k in range(50)}
    assert splits[0] == [] and all(splits[k] for k in range(1, 50))


@check(4)
def _(shows):
    assert all(sum(i * (i + 1) for i in range(1, n + 1)) * 3 == n * (n + 1) * (n + 2) for n in range(1, 200))
    for big_b, big_e in product(range(-4, 5), range(12)):
        r, b, e = 1, big_b, big_e
        while True:
            assert r * b ** e == big_b ** big_e and e >= 0
            if not e > 0:
                break
            if e % 2 == 1:
                r *= b
            b, e = b * b, e // 2
        assert r == big_b ** big_e
    shows("**r · bᵉ = Bᴱ and e ≥ 0.**")


@check(5)
def _(shows):
    def power_of_two(q):
        while q.denominator % 2 == 0:
            q *= 2
        while q.numerator % 2 == 0:
            q /= 2
        return q == 1
    classes = {frozenset(b for b in range(1, 9) if power_of_two(Fraction(a, b))) for a in range(1, 9)}
    assert classes == {frozenset(x) for x in ({1, 2, 4, 8}, {3, 6}, {5}, {7})}
    shows("{1, 2, 4, 8}, {3, 6}, {5}, {7}")

    def f(n): return n + 1 if n % 2 == 0 else n - 1
    assert all(f(f(n)) == n for n in range(-100, 100))


@check(6)
def _(shows):
    words = list(product("ABCDEF", repeat=3))
    counts = [100 * len(words), 100 * sum(len(set(w)) == 3 for w in words), 100 * sum("A" in w for w in words)]
    assert 3 * 6 ** 2 * 100 == 10800 > counts[2]
    assert -(-500 // 120) == 5 and 20 * 5 + 100 * 4 == 500 and 20 + 100 == 120
    different = Fraction(1)
    for i in range(50):
        different *= Fraction(365 - i, 365)
    assert 365 - 49 == 316
    shows("**5**", "**366**", "316)/365⁵⁰", "about %.0f %%" % float(100 * (1 - different)), *["**{:,}**".format(c) for c in counts])


@check(7)
def _(shows):
    def t(n): return 1 if n == 1 else 2 * t(n // 2) + n * n
    assert 64 + 32 + 16 + 8 == t(8) == 120 and all(t(2 ** k) < 2 * 4 ** k for k in range(15))
    a = [2, 4]
    while len(a) < 40:
        a.append(4 * a[-1] - 3 * a[-2])
    assert all(x == 3 ** n + 1 for n, x in enumerate(a)) and a[2] == 10
    shows("**120**", "**aₙ = 3ⁿ + 1**")


@check(8)
def _(shows):
    for n in range(2, 6):                                                  # (a) on all graphs with up to 5 vertices
        pairs = list(combinations(range(n), 2))
        for bits in range(2 ** len(pairs)):
            edges = [e for i, e in enumerate(pairs) if bits >> i & 1]
            odd = [v for v in range(n) if sum(v in e for e in edges) % 2]
            if len(odd) == 2:
                seen = {odd[0]}
                for _ in range(n):
                    seen |= {x for e in edges if seen & set(e) for x in e}
                assert odd[1] in seen
    edges, left = ["AB", "BC", "CD", "DE", "EB"], set("BD")
    assert all((a in left) != (b in left) for a, b in edges)
    assert {frozenset(x) for x in ("BC", "CD", "BD")} <= {frozenset(x) for x in edges + ["BD"]}
    shows("{B, D} and {A, C, E}", "B, C, D, B of length 3")
    rows = re.findall(r"^\| ([01]) \| ([01]) \| ([01]) \| ([01]) \| ([01]) \|$", PAGE, re.M)
    assert [tuple(map(int, r)) for r in rows] == [(a, b, a & b | (1 - a) & (1 - b), a ^ b, 1 - (a ^ b)) for a, b in product((0, 1), repeat=2)]


if __name__ == "__main__":
    bad = 0
    for question, test in CHECKS:
        answer = re.search(r"<summary>Question %d .*?</details>" % question, PAGE, re.S).group(0)

        def shows(*texts):
            for x in texts:
                assert x in answer, "the model answer does not show %r" % x
        try:
            test(shows)
            print("[PASS] question %d" % question)
        except Exception as e:
            bad += 1
            print("[FAIL] question %d: %s: %s" % (question, type(e).__name__, e))
    heads = {int(q): int(p) for q, p in re.findall(r"^## Question (\d): .*\((\d+) points\)$", PAGE, re.M)}
    answers = {int(q): int(p) for q, p in re.findall(r"<summary>Question (\d) \((\d+) points\)</summary>", PAGE)}
    parts = {int(q): sum(map(int, re.findall(r"^\([a-d]\) \((\d+)\)", body, re.M)))
             for q, body in re.findall(r"^## Question (\d):[^\n]*\n(.*?)(?=^## Question|^---)", PAGE, re.S | re.M)}
    ok = heads == answers == parts and sum(heads.values()) == 100
    bad += not ok
    print("[%s] the points of the parts, questions and answers agree and add up to %d" % ("PASS" if ok else "FAIL", sum(heads.values())))
    print("RESULT: " + ("SOME FAILED" if bad else "ALL PASS"))
    sys.exit(1 if bad else 0)
