#!/usr/bin/env python3
"""Recomputes the answers of the homework sheets.

  python check_sheets.py

Each check computes an answer and also looks for that answer in the sheet, so a wrong number on the page is found.
A check over all cases of a finite question settles it. For claims about all numbers, sets or graphs the checks are
evidence only. Those claims are proved on the sheets, and the proofs were checked by reading.
"""
import glob
import os
import re
import sys
from fractions import Fraction
from itertools import combinations, combinations_with_replacement, permutations, product
from math import comb, factorial, isqrt

HERE = os.path.dirname(os.path.abspath(__file__))
TF = (False, True)
CHECKS = []


def exercise(sheet, number):
    def add(test):
        CHECKS.append((sheet, number, test))
        return test
    return add


def text(sheet, number):
    path, = glob.glob(os.path.join(HERE, "SHEET%d_*.md" % sheet))
    page = open(path, encoding="utf-8").read()
    return re.search(r"^## Exercise %d .*?(?=^## |\Z)" % number, page, re.S | re.M).group(0)


def shows(page, *answers):
    for a in answers:
        assert a in page, "the sheet does not show %r" % a


def imp(p, q):
    return not p or q


def is_prime(n):
    return n > 1 and all(n % d for d in range(2, isqrt(n) + 1))


def subsets(s):
    s = list(s)
    return [frozenset(c) for r in range(len(s) + 1) for c in combinations(s, r)]


# ---------------------------------------------------------------- sheet 1

@exercise(1, 1)
def _(page):
    for l, a, s in product(TF, repeat=3):
        three = imp(s, l) and imp(not a, not s) and imp(l and a, s)
        assert (s == (l and a)) == three
    assert any(imp(s, l) and not imp(l, s) for l, s in product(TF, repeat=2))


@exercise(1, 2)
def _(page):
    rows = re.findall(r"^\| ([TF]) \| ([TF]) \| ([TF]) \| ([TF]) \| ([TF]) \| ([TF]) \| ([TF]) \| ([TF]) \|$", page, re.M)
    assert len(rows) == 8
    for row, (p, q, r) in zip(rows, product(TF, repeat=3)):
        pq, qr, pr = imp(p, q), imp(q, r), imp(p, r)
        assert row == tuple("FT"[v] for v in (p, q, r, pq, qr, pq and qr, pr, imp(pq and qr, pr)))
    assert all(r[-1] == "T" for r in rows)
    assert imp(False, False) and not imp(True, False)


@exercise(1, 3)
def _(page):
    worlds = list(product(TF, repeat=4))                                   # admin, owner, customer, granted

    def follows(facts, claim):
        return all(claim(*w) for w in worlds if all(f(*w) for f in facts))

    def rule(a, o, c, g): return imp(a or o, g)
    def only_way(a, o, c, g): return imp(g, a or o)
    def rule3(a, o, c, g): return imp(a or o or c, g)
    def only_way3(a, o, c, g): return imp(g, a or o or c)
    def claim_a(a, o, c, g): return imp(not g, not o)
    def claim_b(a, o, c, g): return imp(g and not a, o)
    def claim_c(a, o, c, g): return imp(g, a)
    answers = [[follows(f, x) for x in (claim_a, claim_b, claim_c)]
               for f in ((rule, only_way), (rule3, only_way3), (only_way,))]
    assert answers == [[True, True, False], [True, False, False], [False, True, False]]
    assert follows([rule], claim_a) and not follows([rule], claim_b)       # (a) needs the rule, (b) the other fact


@exercise(1, 4)
def _(page):
    for p, q in product(TF, repeat=2):
        assert ((p and q) or (p and not q)) == p
        assert (not imp(p, q or p)) is False
    assert all(r for p, q, r in product(TF, repeat=3) if (p or q) and imp(p, r) and imp(q, r))


@exercise(1, 5)
def _(page):
    n = 3
    for bits in product(TF, repeat=n * n):
        def wrote(d, t): return bits[d * n + t]
        a = all(any(wrote(d, t) for d in range(n)) for t in range(n))
        b = any(all(wrote(d, t) for t in range(n)) for d in range(n))
        assert (not a) == any(all(not wrote(d, t) for d in range(n)) for t in range(n))
        assert (not b) == all(any(not wrote(d, t) for t in range(n)) for d in range(n))


@exercise(1, 6)
def _(page):
    d = (1, 2, 3)

    def four(r):
        return [all(any((x, y) in r for y in d) for x in d), any(all((x, y) in r for x in d) for y in d),
                any(all((x, y) in r for y in d) for x in d), all(any((x, y) in r for x in d) for y in d)]
    assert four({(1, 2), (2, 2), (3, 1)}) == [True, False, False, False]
    assert four({(1, 2), (2, 2), (3, 2)})[1]


@exercise(1, 7)
def _(page):
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE e (salary INTEGER)")
    db.executemany("INSERT INTO e VALUES (?)", [(1200,), (900,), (None,)])
    found = [db.execute("SELECT count(*) FROM e WHERE " + c).fetchone()[0]
             for c in ("salary > 1000", "NOT (salary > 1000)", "(salary > 1000) IS NOT TRUE")]
    assert found == [1, 1, 2]
    shows(page, "1, 1 and 2")


# ---------------------------------------------------------------- sheet 2

@exercise(2, 1)
def _(page):
    assert all((a + b) % 2 for a in range(-20, 21, 2) for b in range(-19, 21, 2))


@exercise(2, 2)
def _(page):
    assert {n * n % 3 for n in range(300) if n % 3} == {1}
    assert all((3 * k + 1) ** 2 == 3 * (3 * k * k + 2 * k) + 1 and (3 * k + 2) ** 2 == 3 * (3 * k * k + 4 * k + 1) + 1 for k in range(-50, 50))


@exercise(2, 3)
def _(page):
    half = Fraction(1, 2)
    assert half * half < half and all(x * x >= x for x in range(-1000, 1000))


@exercise(2, 4)
def _(page):
    values = [n * n - n + 11 for n in range(1, 11)]
    assert all(map(is_prime, values)) and 11 * 11 - 11 + 11 == 121
    shows(page, ", ".join(map(str, values)))


@exercise(2, 5)
def _(page):
    assert all(sum(i * i for i in range(1, n + 1)) * 6 == n * (n + 1) * (2 * n + 1) for n in range(1, 200))
    assert all(k * (2 * k + 1) + 6 * (k + 1) == 2 * k * k + 7 * k + 6 == (k + 2) * (2 * k + 3) for k in range(200))


@exercise(2, 6)
def _(page):
    def powers(n):
        p = 1
        while 2 * p <= n:
            p *= 2
        return [p] + (powers(n - p) if n > p else [])
    assert all(sum(powers(n)) == n and len(set(powers(n))) == len(powers(n)) for n in range(1, 5000))
    assert powers(13) == [8, 4, 1]


@exercise(2, 7)
def _(page):
    for size in range(1, 6):
        for a in product(range(4), repeat=size):
            m, i = a[0], 1
            while True:
                assert 1 <= i <= len(a) and m == max(a[:i])
                if not i < len(a):
                    break
                m, i = max(m, a[i]), i + 1
            assert m == max(a)


# ---------------------------------------------------------------- sheet 3

@exercise(3, 1)
def _(page):
    a, b = {1, 2, 3, 4}, {3, 4, 5}
    assert (a | b, a & b, a - b, b - a) == ({1, 2, 3, 4, 5}, {3, 4}, {1, 2}, {5})
    assert len(subsets(a & b)) == 4 and len(a) * len(b) == 12 and 2 ** 12 == 4096
    shows(page, "4,096")


@exercise(3, 2)
def _(page):
    u = subsets(range(4))
    assert all((a <= b) == (a & b == a) for a in u for b in u)
    assert all(b == c for a in u for b in u for c in u if a | b == a | c and a & b == a & c)
    assert {1} | {1} == {1} | set()


@exercise(3, 3)
def _(page):
    j, p, s, jp, js, ps, all3 = 70, 50, 40, 20, 15, 10, 5
    some = j + p + s - jp - js - ps + all3
    two = (jp - all3) + (js - all3) + (ps - all3)
    assert (some, 130 - some, two, some - two - all3) == (120, 10, 30, 85)
    shows(page, "**10**", "**30**", "**85**", "40, only Python", "25, only SQL")


@exercise(3, 4)
def _(page):
    groups = {}
    for n in range(1, 7):
        groups.setdefault(sum(n % d == 0 for d in range(1, n + 1)), []).append(n)
    assert sorted(groups.values()) == [[1], [2, 3, 5], [4], [6]]


@exercise(3, 5)
def _(page):
    def by_start(a, b): return -1 if a < b else 1
    assert by_start(9, 9) == 1                                             # never 0, not even for the same element


@exercise(3, 6)
def _(page):
    def f(n): return n // 2 if n % 2 == 0 else -(n + 1) // 2
    assert [f(n) for n in range(7)] == [0, -1, 1, -2, 2, -3, 3]
    assert sorted(f(n) for n in range(2001)) == list(range(-1000, 1001))
    assert all(f(2 * z if z >= 0 else -2 * z - 1) == z for z in range(-500, 500))
    shows(page, "0, −1, 1, −2, 2, −3, 3")


@exercise(3, 7)
def _(page):
    for size in range(1, 5):
        for values in product(range(3), repeat=size):
            def back(x): return frozenset(a for a in range(size) if values[a] in {values[i] for i in x})
            sets = subsets(range(size))
            assert all(x <= back(x) for x in sets)
            assert all(x == back(x) for x in sets) == (len(set(values)) == size)


# ---------------------------------------------------------------- sheet 4

@exercise(4, 1)
def _(page):
    pins = list(product(range(10), repeat=4))
    different = sum(len(set(x)) == 4 for x in pins)
    found = [len(pins), different, len(pins) - different, sum(x.count(7) == 1 for x in pins),
             sum(x[0] < x[1] < x[2] < x[3] for x in pins)]
    assert found == [10000, 5040, 4960, 2916, 210]
    shows(page, *["**{:,}**".format(x) for x in found])


@exercise(4, 2)
def _(page):
    teams = list(combinations(range(12), 4))                               # 0 to 6 developers, 7 to 11 testers
    by_testers = [sum(sum(x > 6 for x in t) == k for t in teams) for k in range(5)]
    assert by_testers == [35, 175, 210, 70, 5] and len(teams) == 495
    assert 5 * comb(11, 3) == sum(k * c for k, c in enumerate(by_testers)) == 825
    shows(page, "**495**", "**460**", "**210**", "**825**", "175, 210, 70 and 5")


@exercise(4, 3)
def _(page):
    places = [x for x in product(range(11), repeat=4) if sum(x) == 10]
    assert (len(places), sum(min(x) > 0 for x in places), 4 ** 10) == (286, 84, 1048576)
    assert sum(factorial(10) // (factorial(a) * factorial(b) * factorial(c) * factorial(d)) for a, b, c, d in places) == 4 ** 10
    shows(page, "**286**", "**84**", "**1,048,576**")


@exercise(4, 4)
def _(page):
    def three(load):
        return max(load), sum(x - 1 for x in load if x), sum(x for x in load if x > 1)
    assert three([5] * 4 + [4] * 20) == (5, 76, 100) and three([77] + [1] * 23) == (77, 76, 77)
    for m in range(1, 13):                                                 # the same bounds for all small cases
        for k in range(1, 6):
            all3 = [three([c.count(i) for i in range(k)]) for c in combinations_with_replacement(range(k), m)]
            assert tuple(map(min, zip(*all3))) == (-(-m // k), max(0, m - k), m - k + 1 if m > k else 0)
    shows(page, "**5**", "**76**", "**77**")


@exercise(4, 5)
def _(page):
    def same(n):
        p = Fraction(1)
        for i in range(n):
            p *= Fraction(256 - i, 256)
        return 1 - p
    fixed = 1 - Fraction(255, 256) ** 9
    assert same(19) < Fraction(1, 2) < same(20) and same(256) < 1 and same(257) == 1 and comb(10, 2) == 45
    shows(page, "**%.1f %%**" % (100 * same(10)), "**%.1f %%**" % (100 * fixed), "%.1f %%" % (100 * same(20)), "**257**", "**20**")


@exercise(4, 6)
def _(page):
    def block(a, n):
        return any(sum(a[i:j]) % n == 0 for i in range(len(a)) for j in range(i + 1, len(a) + 1))
    sums = [sum([3, 1, 4, 1, 5][:i]) for i in range(6)]
    shows(page, "0, 3, 4, 8, 9, 14", "**%s**" % ", ".join(str(s % 5) for s in sums))
    assert sums == [0, 3, 4, 8, 9, 14]
    for n in range(1, 6):                                                  # only the remainders matter, so this covers all lists
        assert all(block(a, n) for a in product(range(n), repeat=n))
        assert n == 1 or not block([1] * (n - 1), n)


@exercise(4, 7)
def _(page):
    def t(n): return 1 if n == 1 else 3 * t(n // 2) + n
    assert all(t(2 ** k) == 3 ** (k + 1) - 2 ** (k + 1) for k in range(12)) and 8 + 12 + 18 + 27 == t(8) == 65
    a = [1, 4]
    while len(a) < 50:
        a.append(5 * a[-1] - 6 * a[-2])
    assert all(x == 2 * 3 ** n - 2 ** n for n, x in enumerate(a)) and a[2:4] == [14, 46]
    shows(page, "Sum **65**", "**aₙ = 2 · 3ⁿ − 2ⁿ**")


# ---------------------------------------------------------------- sheet 5

def graphs(n):
    pairs = list(combinations(range(n), 2))
    for bits in product(TF, repeat=len(pairs)):
        yield [e for e, b in zip(pairs, bits) if b]


def degrees(n, edges):
    return [sum(v in e for e in edges) for v in range(n)]


def colourings(n, edges, k):
    return any(all(c[a] != c[b] for a, b in edges) for c in product(range(k), repeat=n))


def longest_cycle(n, edges):
    es = {frozenset(e) for e in edges}
    return max([r for r in range(3, n + 1) for c in permutations(range(n), r)
                if c[0] == min(c) and all(frozenset((c[i - 1], c[i])) in es for i in range(r))], default=0)


@exercise(5, 1)
def _(page):
    possible = {n: {tuple(sorted(degrees(n, e), reverse=True)) for e in graphs(n)} for n in (4, 5)}
    assert (3, 3, 2, 2) in possible[4] and (3,) * 5 not in possible[5]
    assert (4, 1, 1, 1, 1) in possible[5] and (3, 3, 3, 1) not in possible[4]


@exercise(5, 2)
def _(page):
    arrows = re.findall(r"([A-F]) → ([A-F])", page.split("\n\n")[1])
    assert len(arrows) == 6
    valid = [o for o in permutations("ABCDEF") if all(o.index(a) < o.index(b) for a, b in arrows)]
    assert len(valid) == 7 and tuple("ABCDEF") in valid
    day = {}
    for v in valid[0]:
        day[v] = 1 + max([day[a] for a, b in arrows if b == v], default=0)
    assert day == dict(A=1, B=1, C=2, E=2, D=3, F=4)
    assert {("B", "E"), ("E", "F"), ("B", "C"), ("C", "D"), ("D", "F")} <= set(arrows)
    shows(page, "**7**", "**4** days")


@exercise(5, 3)
def _(page):
    for n in (3, 4, 5):
        assert all(longest_cycle(n, e) for e in graphs(n) if len(e) >= n)
    assert longest_cycle(5, [(0, 1), (1, 2), (0, 2)]) == 3


@exercise(5, 4)
def _(page):
    cycle, maths = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 4)], [(i, 5) for i in range(5)]
    slots = [1, 2, 1, 2, 3, 4]
    assert all(slots[a] != slots[b] for a, b in cycle + maths) and not colourings(6, cycle + maths, 3)
    assert colourings(6, cycle[:4] + maths, 3) and not colourings(6, cycle[:4] + maths, 2)
    shows(page, "(c) **3**")


@exercise(5, 5)
def _(page):
    def nand(x, y): return 1 - (x & y)
    rows = {tuple(map(int, r)) for r in re.findall(r"^\| ([01]) \| ([01]) \| ([01]) \| ([01]) \|", page, re.M)}
    assert len(rows) == 4
    for d, n, k in product((0, 1), repeat=3):
        f = d & (n | (1 - k))
        assert f == nand(nand(d, n), nand(d, nand(k, k))) == (d & (1 - k)) | (d & n)
        assert f == int((d, n, k) in {(1, 0, 0), (1, 1, 0), (1, 1, 1)})
        assert d == 0 and f == 0 or (d, n, k, f) in rows


@exercise(5, 6)
def _(page):
    p = 7
    for value in (p & ~2, p | 8, p ^ 1):
        shows(page, "{:04b} = {}".format(value, value))
    assert p & 9 == 1
    assert all(((q ^ 2) == (q & ~2)) == bool(q & 2) for q in range(256))


@exercise(5, 7)
def _(page):
    for n in (3, 4, 5):
        for e in graphs(n):
            k = min(degrees(n, e))
            assert k < 2 or longest_cycle(n, e) >= k + 1


# ---------------------------------------------------------------- run

if __name__ == "__main__":
    bad = 0
    for sheet, number, test in CHECKS:
        try:
            test(text(sheet, number))
            print("[PASS] sheet %d, exercise %d" % (sheet, number))
        except Exception as e:
            bad += 1
            print("[FAIL] sheet %d, exercise %d: %s: %s" % (sheet, number, type(e).__name__, e))
    for path in sorted(glob.glob(os.path.join(HERE, "SHEET*.md"))):
        page = open(path, encoding="utf-8").read()
        sheet = int(re.search(r"SHEET(\d)", path).group(1))
        points = [int(p) for p in re.findall(r"^## Exercise \d+ .*\((\d+) points\)$", page, re.M)]
        checked = {n for s, n, _ in CHECKS if s == sheet}
        ok = sum(points) == 40 and page.count("**Grading:**") == len(points) and checked == set(range(1, len(points) + 1))
        bad += not ok
        print("[%s] sheet %d: %d exercises, %d points, each with grading notes and a check" % ("PASS" if ok else "FAIL", sheet, len(points), sum(points)))
    print("RESULT: " + ("SOME FAILED" if bad else "ALL PASS"))
    sys.exit(1 if bad else 0)
