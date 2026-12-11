#!/usr/bin/env python3
"""Checks the twelve chapters as they are now: theorems on small cases, the numbers of the practice problems, and paths.

  python check_chapters.py

check_claims.py examines statements of the old text. This script examines the present text. A theorem about all sets,
functions or graphs is proved in its chapter. The run here only looks for a small counterexample and finds none.
"""
import glob
import os
import re
import sys
from fractions import Fraction
from itertools import combinations, combinations_with_replacement, permutations, product
from math import comb, factorial, isqrt, log2

COURSE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REPO = os.path.normpath(os.path.join(COURSE, "..", "..", ".."))
CHECKS = []


def chapter(number, name):
    def add(test):
        CHECKS.append((number, name, test))
        return test
    return add


def page(number):
    path, = glob.glob(os.path.join(COURSE, "%02d_*.md" % number))
    return open(path, encoding="utf-8").read()


def shows(number, *texts):
    for t in texts:
        assert t in page(number), "chapter %d does not show %r" % (number, t)


def subsets(s):
    return [frozenset(c) for r in range(len(s) + 1) for c in combinations(s, r)]


def graphs(top):
    for n in range(1, top + 1):
        pairs = list(combinations(range(n), 2))
        for bits in range(2 ** len(pairs)):
            g = {v: set() for v in range(n)}
            for i, (a, b) in enumerate(pairs):
                if bits >> i & 1:
                    g[a].add(b)
                    g[b].add(a)
            yield g


def piece(g, v):
    seen, stack = {v}, [v]
    while stack:
        for w in g[stack.pop()] - seen:
            seen.add(w)
            stack.append(w)
    return seen


def pieces(g):
    return len({frozenset(piece(g, v)) for v in g})


def edges(g):
    return sum(map(len, g.values())) // 2


def colours(g):
    return next(k for k in range(1, len(g) + 1) if any(all(c[a] != c[b] for a in g for b in g[a]) for c in product(range(k), repeat=len(g))))


def cycle_lengths(g):
    return {r for r in range(3, len(g) + 1) for c in permutations(g, r) if c[0] == min(c) and all(c[i - 1] in g[c[i]] for i in range(r))}


@chapter(5, "set laws on all triples of subsets of a set with 3 elements; power set sizes; 266")
def _():
    u = frozenset(range(3))
    for a, b, c in product(subsets(u), repeat=3):
        assert a | (b & c) == (a | b) & (a | c) and a & (b | c) == (a & b) | (a & c)
        assert u - (a | b) == (u - a) & (u - b) and u - (a & b) == (u - a) | (u - b)
        assert a - (b | c) == (a - b) & (a - c)
        assert len(a | b) == len(a) + len(b) - len(a & b)
        assert len(a | b | c) == len(a) + len(b) + len(c) - len(a & b) - len(a & c) - len(b & c) + len(a & b & c)
        assert set(subsets(a)) & set(subsets(b)) == set(subsets(a & b))
    assert all(len(subsets(range(n))) == 2 ** n for n in range(11))
    assert sum(n % 2 > 0 and n % 3 > 0 and n % 5 > 0 for n in range(1, 1001)) == 266
    shows(5, "**266**")


@chapter(6, "all 512 relations on 3 elements: 5 equivalence relations, classes cut the set into groups")
def _():
    d = (1, 2, 3)
    pairs = list(product(d, d))
    count = 0
    for bits in range(512):
        r = {p for i, p in enumerate(pairs) if bits >> i & 1}
        if all((a, a) in r for a in d) and all((b, a) in r for a, b in r) and all((a, e) in r for a, b in r for c, e in r if b == c):
            count += 1
            classes = {frozenset(b for b in d if (a, b) in r) for a in d}
            assert sum(map(len, classes)) == 3 and frozenset().union(*classes) == set(d)
    assert count == 5
    shows(6, "**5.** There are 2⁹ = 512 relations")
    assert "1.10" < "1.9"


@chapter(7, "all functions between sets with 1 to 3 elements: composition, inverse, preimage, image")
def _():
    sizes = (1, 2, 3)

    def injective(f): return len(set(f)) == len(f)
    for a, b, c in product(sizes, repeat=3):
        for f in product(range(b), repeat=a):
            two_sided = any(all(h[f[x]] == x for x in range(a)) and all(f[h[y]] == y for y in range(b)) for h in product(range(a), repeat=b))
            assert two_sided == (injective(f) and len(set(f)) == b)
            for g in product(range(c), repeat=b):
                gf = [g[y] for y in f]
                assert not (injective(f) and injective(g)) or injective(gf)
                assert not (len(set(f)) == b and len(set(g)) == c) or len(set(gf)) == c
                assert not injective(gf) or injective(f)
                assert len(set(gf)) != c or len(set(g)) == c
            for s, t in product(subsets(range(b)), repeat=2):
                assert {x for x in range(a) if f[x] in s & t} == {x for x in range(a) if f[x] in s} & {x for x in range(a) if f[x] in t}
    assert sum(injective(f) for f in product(range(5), repeat=3)) == 60
    assert sum(len(set(f)) == 2 for f in product(range(2), repeat=4)) == 14
    shows(7, "5 · 4 · 3 = 60", "16 functions minus the 2 that use only one output: 14")


@chapter(8, "the counting formulas against complete lists; numbers of the practice problems and the self-test")
def _():
    for n, k in product(range(6), repeat=2):
        assert len(list(permutations(range(n), k))) == (factorial(n) // factorial(n - k) if k <= n else 0)
        assert len(list(combinations(range(n), k))) == comb(n, k)
        assert len(list(product(range(n), repeat=k))) == n ** k
        assert len(list(combinations_with_replacement(range(n), k))) == (comb(n + k - 1, k) if k else 1)
        assert n == 0 or k == 0 or comb(n, k) == comb(n - 1, k - 1) + comb(n - 1, k)
    for a, b, n in product(range(-3, 4), range(-3, 4), range(8)):
        assert (a + b) ** n == sum(comb(n, k) * a ** (n - k) * b ** k for k in range(n + 1))
    assert all(sum(k * comb(n, k) for k in range(n + 1)) * 2 == n * 2 ** n for n in range(1, 30))
    assert sum(comb(12, k) for k in range(4, 13)) == 3797 and 4096 - 1 - 3797 == 12 + 66 + 220 == 298
    words = set(permutations("BANANA"))
    assert len(words) == 60 and sum("NN" not in "".join(w) for w in words) == 40
    routes = [r for r in product("EN", repeat=7) if r.count("N") == 3]
    assert len(routes) == 35 and sum(r[:3].count("N") == 1 for r in routes) == 18
    assert sum(abs(p.index("A") - p.index("B")) == 1 for p in permutations("ABCDE")) == 48
    assert sum(sum(x) == 4 for x in product(range(5), repeat=3)) == 15
    shows(8, "**{:,}**".format(36 ** 8 - 26 ** 8), "**60**", "**40**", "**35**", "**18**", "{:,}".format(26 ** 3 - 25 ** 3))


@chapter(8, "birthday table")
def _():
    def same(n):
        p = Fraction(1)
        for i in range(n):
            p *= Fraction(365 - i, 365)
        return 100 * float(1 - p)
    for n in (10, 22, 23, 30, 50):
        assert re.search(r"\| %.1f%%" % same(n), page(8).replace("*", "")), (n, same(n))


@chapter(9, "three collision minima on all distributions of up to 9 devices on up to 5 addresses; numbers of the problems")
def _():
    for m, k in product(range(1, 10), range(1, 6)):
        loads = [[c.count(i) for i in range(k)] for c in combinations_with_replacement(range(k), m)]
        assert min(max(x) for x in loads) == -(-m // k)
        assert min(sum(y - 1 for y in x if y) for x in loads) == max(0, m - k)
        assert min(sum(y for y in x if y > 1) for x in loads) == (m - k + 1 if m > k else 0)
    for load, want in (([2] * 44 + [1] * 212, (2, 44, 88)), ([45] + [1] * 255, (45, 44, 45))):
        assert (sum(load), len(load)) == (300, 256)
        assert (max(load), sum(y - 1 for y in load), sum(y for y in load if y > 1)) == want
    for size in range(1, 5):
        assert all(any(b - a == 1 for a, b in zip(c, c[1:])) for c in combinations(range(1, 2 * size + 1), size + 1))
    assert all((a + b) % 7 == 2 for a, b in combinations(range(1, 400, 7), 2))
    assert -(-121 // 3) == 41 and 12 * 4 + 1 == 49


@chapter(10, "closed formulas against the recurrences of the chapter's problems")
def _():
    def run(first, step, n):
        a = list(first)
        while len(a) < n:
            a.append(step(a, len(a)))
        return a
    assert all(x == 2 ** n - 1 for n, x in enumerate(run([0], lambda a, n: 2 * a[-1] + 1, 40)))
    assert all(x == 2 ** (n + 1) - n - 2 for n, x in enumerate(run([0], lambda a, n: 2 * a[-1] + n, 40)))
    assert all(x == (n + 1) * 3 ** n for n, x in enumerate(run([1, 6], lambda a, n: 6 * a[-1] - 9 * a[-2], 40)))
    assert all(x == 3 ** n - 2 ** n for n, x in enumerate(run([0, 1], lambda a, n: 5 * a[-1] - 6 * a[-2], 40)))
    strings = [sum("11" not in "".join(s) for s in product("01", repeat=n)) for n in range(12)]
    assert strings == run([1, 2], lambda a, n: a[-1] + a[-2], 12) and strings[5] == 13
    assert round(log2(3), 3) == 1.585
    for s, a0, a1 in product((-3, -2, -1, 1, 2, 3), range(-2, 3), range(-2, 3)):   # double root s
        seq = run([a0, a1], lambda a, n: 2 * s * a[-1] - s * s * a[-2], 15)
        assert all(x == (a0 + (Fraction(a1, s) - a0) * n) * s ** n for n, x in enumerate(seq))
    big = run([0, 1], lambda a, n: a[-1] + a[-2], 48)
    assert big[46] < 2 ** 31 <= big[47] == 2971215073

    def fib(n): return (1, n) if n < 2 else (1 + fib(n - 1)[0] + fib(n - 2)[0], fib(n - 1)[1] + fib(n - 2)[1])
    f = run([0, 1], lambda a, n: a[-1] + a[-2], 20)
    assert all(fib(n)[0] == 2 * f[n + 1] - 1 for n in range(12))


@chapter(11, "handshake, trees, forests, bipartite and colouring on all 1,099 graphs with 1 to 5 vertices")
def _():
    count = 0
    for g in graphs(5):
        count += 1
        e, c, n, cycles, chi = edges(g), pieces(g), len(g), cycle_lengths(g), colours(g)
        assert sum(len(x) % 2 for x in g.values()) % 2 == 0
        assert (not cycles) == (e == n - c)                                # forest: one edge fewer per tree
        tree = c == 1 and not cycles
        assert tree == (c == 1 and e == n - 1) == (not cycles and e == n - 1)
        assert not tree or max(map(len, g.values())) < 3 or sum(len(x) == 1 for x in g.values()) >= 3
        assert (chi <= 2) == all(r % 2 == 0 for r in cycles)
        assert chi <= 1 + max(map(len, g.values()))
    assert count == 1099
    assert comb(10, 2) - min(a * (10 - a) for a in range(1, 10)) + 1 == 37
    shows(11, "**37.**")


@chapter(11, "Euler: a walk over every edge exactly once exists exactly for 0 or 2 odd vertices in one piece (up to 4 vertices)")
def _():
    def walk(g, v, left):
        return not left or any(walk(g, w, left - {frozenset((v, w))}) for w in g[v] if frozenset((v, w)) in left)
    for g in graphs(4):
        left = {frozenset((a, b)) for a in g for b in g[a]}
        used = [v for v in g if g[v]]
        rule = not used or (piece(g, used[0]) >= set(used) and sum(len(g[v]) % 2 for v in g) in (0, 2))
        assert any(walk(g, v, left) for v in g) == rule


@chapter(11, "topological order exists exactly without a directed cycle: all directed graphs with up to 4 vertices")
def _():
    for n in range(1, 5):
        pairs = list(permutations(range(n), 2))
        places = [{v: i for i, v in enumerate(o)} for o in permutations(range(n))]
        for bits in range(2 ** len(pairs)):
            arrows = {p for i, p in enumerate(pairs) if bits >> i & 1}
            order = any(all(o[a] < o[b] for a, b in arrows) for o in places)
            reach = set(arrows)
            for k, i, j in product(range(n), repeat=3):
                if (i, k) in reach and (k, j) in reach:
                    reach.add((i, j))
            assert order == (not any((v, v) in reach for v in range(n)))


@chapter(12, "identities over all rows; NAND builds NOT, AND, OR; majority; n & -n")
def _():
    def nand(x, y): return 1 - (x & y)
    for a, b, c in product((0, 1), repeat=3):
        assert a | a & b == a == a & (a | b)
        assert nand(a, a) == 1 - a and nand(nand(a, b), nand(a, b)) == a & b and nand(nand(a, a), nand(b, b)) == a | b
        assert (a & b | a & c | b & c) == int(a + b + c >= 2)
        assert a ^ 1 == 1 - a
    assert all(n & -n == 2 ** (len(bin(n)) - len(bin(n).rstrip("0"))) for n in range(1, 3000)) and 12 & -12 == 4


@chapter(0, "every repository path that the course pages name in code font exists")
def _():
    missing, seen = [], 0
    for path in glob.glob(os.path.join(COURSE, "**", "*.md"), recursive=True):
        for name in re.findall(r"`(\d\d_[A-Za-z_]+/[^`\s]*)`", open(path, encoding="utf-8").read()):
            seen += 1
            if not glob.glob(os.path.join(REPO, name.rstrip("/"))):
                missing.append("%s: %s" % (os.path.basename(path), name))
    assert seen > 20 and not missing, missing


if __name__ == "__main__":
    bad = 0
    for number, name, test in CHECKS:
        try:
            test()
            print("[PASS] Ch%02d: %s" % (number, name) if number else "[PASS] " + name, flush=True)
        except Exception as e:
            bad += 1
            print("[FAIL] Ch%02d: %s: %s: %s" % (number, name, type(e).__name__, e), flush=True)
    print("Evidence only for statements about all sizes: no small counterexample was found. Their proofs are in the chapters.")
    print("RESULT: " + ("SOME FAILED" if bad else "ALL PASS"))
    sys.exit(1 if bad else 0)
