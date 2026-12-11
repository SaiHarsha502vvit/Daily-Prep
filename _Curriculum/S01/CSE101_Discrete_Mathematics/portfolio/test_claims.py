#!/usr/bin/env python3
"""Searches small cases of the portfolio claims for a counterexample.

  python test_claims.py 1b 9a     the claims you name
  python test_claims.py --check   all claims: only slots 9 and 10 may be refuted

"No counterexample" is evidence. Your proof has to cover the cases that this program never sees.
"""
import sys
from fractions import Fraction
from itertools import combinations, permutations, product

CLAIMS = {}


def claim(name):
    """A claim is a generator of (case, holds). The text of the first case that fails is the counterexample."""
    def add(cases):
        CLAIMS[name] = cases
        return cases
    return add


@claim("1a")
def _():
    for n in range(200):
        yield "n = %d" % n, (8 ** n - 1) % 7 == 0


@claim("1b")
def _():
    for n in range(4, 201):
        yield "n = %d" % n, 2 ** n >= n * n


@claim("2a")
def _():
    known = {(1, 1): {0}}

    def breaks(a, b):                                                      # every number of breaks that some way of breaking needs
        if (a, b) not in known:
            first = [((i, b), (a - i, b)) for i in range(1, a)] + [((a, i), (a, b - i)) for i in range(1, b)]
            known[a, b] = {1 + x + y for p, q in first for x in breaks(*p) for y in breaks(*q)}
        return known[a, b]
    for a, b in product(range(1, 13), repeat=2):
        yield "%d x %d squares" % (a, b), breaks(a, b) == {a * b - 1}


@claim("2b")
def _():
    def merge(a, b):
        out = []
        while a and b:
            out.append((a if a[0] <= b[0] else b).pop(0))
        return out + a + b

    def merge_sort(a):
        return a if len(a) < 2 else merge(merge_sort(a[:len(a) // 2]), merge_sort(a[len(a) // 2:]))
    for size in range(7):
        for a in product(range(3), repeat=size):
            yield a, merge_sort(list(a)) == sorted(a)


def full_trees(inner):
    if inner == 0:
        yield ()
    for left in range(inner):
        for a, b in product(full_trees(left), full_trees(inner - 1 - left)):
            yield a, b


def trees(nodes):
    if nodes == 0:
        yield None
    for left in range(nodes):
        for a, b in product(trees(left), trees(nodes - 1 - left)):
            yield a, b


@claim("3a")
def _():
    def leaves(t): return 1 if t == () else leaves(t[0]) + leaves(t[1])
    for inner in range(8):
        for t in full_trees(inner):
            yield t, leaves(t) == inner + 1


@claim("3b")
def _():
    def height(t): return -1 if t is None else 1 + max(height(t[0]), height(t[1]))
    def swap(t): return None if t is None else (swap(t[1]), swap(t[0]))
    for nodes in range(9):
        for t in trees(nodes):
            yield t, height(swap(t)) == height(t)


@claim("4a")
def _():
    for p, q in product(range(1, 60), repeat=2):
        yield "p = %d, q = %d" % (p, q), 2 ** p != 3 ** q


@claim("4b")
def _():
    # thread i holds lock held[i] and waits for lock wanted[i]; increasing order means held[i] < wanted[i]
    for m in range(2, 5):
        for held in permutations(range(5), m):
            wanted = [held[(i + 1) % m] for i in range(m)]
            yield held, not all(h < w for h, w in zip(held, wanted))


@claim("5a")
def _():
    for x, y in product(range(1, 100), repeat=2):
        yield "x = %d, y = %d" % (x, y), x * x - y * y != 1


@claim("5b")
def _():
    pairs = list(combinations(range(4), 2))
    for weights in product((0, 1, 2), repeat=6):                           # 0 means: no edge
        w = {frozenset(p): x for p, x in zip(pairs, weights) if x}
        best = None
        for length in range(1, 6):                                         # walks from 0 to 3 with up to 5 edges
            for mid in product(range(4), repeat=length - 1):
                walk = (0,) + mid + (3,)
                steps = [frozenset(s) for s in zip(walk, walk[1:])]
                if all(s in w for s in steps):
                    cost = sum(w[s] for s in steps)
                    if best is None or cost < best[0]:
                        best = (cost, [walk])
                    elif cost == best[0]:
                        best[1].append(walk)
        if best:
            yield best, all(len(set(x)) == len(x) for x in best[1])


@claim("6a")
def _():
    for x, y in product(range(-30, 30), repeat=2):
        yield "x = %d, y = %d" % (x, y), x * x * (y + 3) % 2 == 1 or x % 2 == 0 or y % 2 == 1


@claim("6b")
def _():
    for a, b in product(range(1, 60), repeat=2):
        x, y = Fraction(a, 2), Fraction(b, 2)
        yield (x, y), x * y <= 100 or x > 10 or y > 10


@claim("7a")
def _():
    for equal, same_hash in product((False, True), repeat=2):
        if not equal or same_hash:                                         # the contract holds in this situation
            yield (equal, same_hash), same_hash or not equal


@claim("7b")
def _():
    sets = [frozenset(c) for r in range(4) for c in combinations(range(3), r)]
    for a, b, c in product(sets, repeat=3):
        yield (a, b, c), a & c <= b & c or not a <= b


@claim("8a")
def _():
    for a, m, n, x, y in product(range(1, 5), range(-3, 4), range(-3, 4), range(-3, 4), range(-3, 4)):
        yield (a, a * m, a * n, x, y), (a * m * x + a * n * y) % a == 0


@claim("8b")
def _():
    for n, j in product(range(1, 40), repeat=2):
        yield "n = %d, j = %d" % (n, j), all(((i - 1) // 2 == j) == (i in (2 * j + 1, 2 * j + 2)) for i in range(1, n))


@claim("9a")
def _():
    for big in range(3, 7):
        for coins in combinations(range(2, big + 1), 2):
            coins = (1,) + coins
            best = [0]
            for amount in range(1, 30):
                best.append(1 + min(best[amount - c] for c in coins if c <= amount))
                rest, used = amount, 0
                for c in reversed(coins):
                    used, rest = used + rest // c, rest % c
                yield "coins %s, amount %d: greedy uses %d coins, %d are enough" % (coins, amount, used, best[amount]), used == best[amount]


@claim("9b")
def _():
    for a, b, c in product(range(1, 10), repeat=3):
        yield "a = %d, b = %d, c = %d" % (a, b, c), b * c % a != 0 or b % a == 0 or c % a == 0


@claim("10a")
def _():
    size = {"A": (10, 90), "B": (90, 10)}                                  # requests on weekdays, weekends
    for a1, a2, b1, b2 in product(range(0, 11), range(0, 91, 10), range(0, 91, 10), range(0, 11)):
        rate = [Fraction(a1, 10), Fraction(a2, 90), Fraction(b1, 90), Fraction(b2, 10)]
        if rate[0] > rate[2] and rate[1] > rate[3]:
            yield ("A %d of 10 and %d of 90, B %d of 90 and %d of 10: overall A %d %%, B %d %%" % (a1, a2, b1, b2, a1 + a2, b1 + b2),
                   a1 + a2 > b1 + b2)


@claim("10b")
def _():
    for n in range(3, 7):
        pairs = list(combinations(range(n), 2))
        for bits in range(2 ** len(pairs)):
            edges = [e for i, e in enumerate(pairs) if bits >> i & 1]
            if min(sum(v in e for e in edges) for v in range(n)) >= 2:
                seen = {0}
                for _ in range(n):
                    seen |= {x for e in edges if seen & set(e) for x in e}
                yield "%d vertices, edges %s" % (n, edges), len(seen) == n


def search(name):
    cases = 0
    for case, holds in CLAIMS[name]():
        cases += 1
        if not holds:
            return False, "refuted. Counterexample: %s" % (case,)
    if name == "7a":                                                       # equal or not, same hash or not: no other situations
        return True, "true in all %d rows of the truth table that the contract allows. Your proof has to say why." % cases
    return True, "no counterexample in %d cases. Evidence only, not a proof." % cases


if __name__ == "__main__":
    names = sys.argv[1:]
    if names == ["--check"]:
        wrong = [n for n in CLAIMS if search(n)[0] == n.startswith(("9", "10"))]
        print("RESULT: " + ("ALL PASS" if not wrong and len(CLAIMS) == 20 else "SOME FAILED " + ", ".join(wrong)))
        sys.exit(1 if wrong else 0)
    if not names or any(n not in CLAIMS for n in names):
        sys.exit("Name one or more claims: " + " ".join(CLAIMS))
    for n in names:
        print("%-4s %s" % (n, search(n)[1]))
