#!/usr/bin/env python3
"""Recomputes the statements that the 2026-12-11 audit of this course examined.

Each entry names a chapter, what the old text said, what is true, and the evidence. Run: python check_claims.py
A line says how far its evidence reaches:
  [complete]  every possible case was examined, so the run settles the statement (for example all rows of a truth table)
  [refuted]   the old statement is false because of one concrete counterexample, which is printed
  [checked]   only finitely many cases of an infinite statement were examined; the proof is in the chapter named
"""
import itertools as it
import math
from fractions import Fraction

CLAIMS = []
B = (False, True)
imp = lambda a, b: (not a) or b


def claim(where, kind, text):
    def deco(f):
        CLAIMS.append((where, kind, text, f))
        return f
    return deco


# ---------------------------------------------------------------- the three claims named in the audit request
@claim("README wk 1", "complete", "(P -> Q) and (not P -> Q) simplifies to Q: the old text was right")
def _():
    rows = [(p, q, imp(p, q) and imp(not p, q)) for p, q in it.product(B, B)]
    assert all(v == q for p, q, v in rows)
    return "4 of 4 rows: value = Q"


@claim("README wk 1", "refuted", "'access denied implies not admin' is guaranteed 'if the IF is the only path to allowAccess': wrong condition")
def _():
    # world: admin, the rule admin -> access, and 'only admins get access' (only path)
    worlds = [(a, g) for a, g in it.product(B, B)]
    rule = [(a, g) for a, g in worlds if imp(a, g)]              # every admin is let in
    assert all(imp(not g, not a) for a, g in rule)               # contrapositive needs nothing else
    assert any(g and not a for a, g in rule)                     # converse fails without 'only path'
    only = [(a, g) for a, g in worlds if imp(g, a)]              # 'only path' alone, rule broken
    bad = [(a, g) for a, g in only if not g and a]
    assert bad == [(True, False)]                                # an admin who was denied: contrapositive false
    both = [w for w in rule if w in only]
    assert all(a == g for a, g in both)                          # both conditions together: access <-> admin
    return "'only path' holds and an admin is denied in world admin=T, access=F"


@claim("README wk 9", "checked", "300 devices on 256 addresses: what is guaranteed (every distribution of 7 items on 5 boxes; proof for all sizes in Ch09)")
def _():
    m, k = 7, 5
    worst = dict(largest=m, sharing=m, occupied_beyond=m, pairs=m * m)
    for f in it.product(range(k), repeat=m):
        c = [f.count(b) for b in range(k)]
        worst["largest"] = min(worst["largest"], max(c))
        worst["sharing"] = min(worst["sharing"], sum(x for x in c if x > 1))
        worst["occupied_beyond"] = min(worst["occupied_beyond"], m - sum(x > 0 for x in c))
        worst["pairs"] = min(worst["pairs"], sum(x * (x - 1) // 2 for x in c))
    assert worst == dict(largest=2, sharing=m - k + 1, occupied_beyond=m - k, pairs=m - k)
    # 300 on 256: two constructions that reach the minima proved in Ch09
    even = [2] * 44 + [1] * 212
    lump = [45] + [1] * 255
    assert sum(even) == sum(lump) == 300 and len(even) == len(lump) == 256
    assert max(even) == 2 and sum(x for x in lump if x > 1) == 45
    assert 300 - sum(x > 0 for x in even) == 44 and sum(x * (x - 1) // 2 for x in even) == 44
    return "some address has >= 2 devices; >= 44 arrive at a used address; >= 45 share; minima reached by 44x2+212x1 and 45+255x1"


# ---------------------------------------------------------------- chapter 1 and 2
@claim("Ch01", "complete", "De Morgan on the alarm rule: quiet <-> not A or (not D and not W) or not R")
def _():
    assert all((not (a and (d or w) and r)) == ((not a) or ((not d) and (not w)) or (not r)) for a, d, w, r in it.product(B, repeat=4))
    return "16 of 16 rows"


@claim("Ch02", "refuted", "swapping the quantifiers in the limit definition gives 'a uniform limit'")
def _():
    # exists delta, for all eps: forces f(x) = L near a. f(x) = x, a = 0, L = 0 has the limit but fails the swapped form.
    for d in (Fraction(1), Fraction(1, 10), Fraction(1, 1000)):
        x, eps = d / 2, d / 4
        assert 0 < abs(x) < d and not abs(x) < eps
    return "f(x) = x at 0: for every delta take x = delta/2, eps = delta/4"


@claim("Ch02", "refuted", "'strong induction is: for all n, P(n) -> P(n+1)' (that is the step of ordinary induction)")
def _():
    n = 4                                                        # P(0..n-1) as truth assignments
    ordinary = [w for w in it.product(B, repeat=n) if all(imp(w[i], w[i + 1]) for i in range(n - 1))]
    strong = [w for w in it.product(B, repeat=n) if all(imp(all(w[:i + 1]), w[i + 1]) for i in range(n - 1))]
    assert set(ordinary) < set(strong) and (False, True, False, False) in set(strong) - set(ordinary)
    return "P = F,T,F,F satisfies the strong step but not the ordinary one"


# ---------------------------------------------------------------- chapter 3 and 4
def prime(n):
    return n > 1 and all(n % d for d in range(2, n))


@claim("Ch03", "refuted", "'no divisor strictly between 1 and sqrt(n), so n is prime'")
def _():
    strict = lambda n: n > 1 and not any(n % d == 0 for d in range(2, n) if d * d < n)
    wrong = [n for n in range(2, 200) if strict(n) != prime(n)]
    assert wrong == [4, 9, 25, 49, 121, 169]
    fixed = lambda n: n > 1 and not any(n % d == 0 for d in range(2, n) if d * d <= n)
    assert all(fixed(n) == prime(n) for n in range(2, 2000))
    return "wrong for %s; with d <= sqrt(n) right for 2..1999 (proof in Ch03)" % wrong


@claim("Ch03", "refuted", "Euclid: 'multiply all primes and add 1: a new prime'")
def _():
    n = 2 * 3 * 5 * 7 * 11 * 13 + 1
    assert n == 30031 == 59 * 509 and not prime(n)
    return "2*3*5*7*11*13 + 1 = 30031 = 59 * 509"


@claim("Ch03", "complete", "n^2 + n + 41 is prime for n = 0..39 and fails first at n = 40")
def _():
    assert all(prime(n * n + n + 41) for n in range(40)) and 40 * 40 + 40 + 41 == 41 * 41
    return "1681 = 41 * 41"


@claim("Ch04", "refuted", "stamps: 'for k+1 = 16 we used the hypothesis for 13'")
def _():
    k = 15
    assert k - 3 == 12 and (k + 1) - 4 == 12
    ok = {n for n in range(0, 200) if any((n - 5 * b) >= 0 and (n - 5 * b) % 4 == 0 for b in range(n // 5 + 1))}
    assert 11 not in ok and set(range(12, 200)) <= ok
    return "16 uses 12, 17 uses 13; 11 cannot be made"


@claim("Ch04", "refuted", "'a full binary tree of height h has exactly 2^(h+1)-1 nodes'")
def _():
    full = {0: {1}}                                              # height -> possible node counts, every node 0 or 2 children
    for h in range(1, 4):
        full[h] = {1 + a + b for x in full for y in full if max(x, y) == h - 1 for a in full[x] for b in full[y]}
    assert full[2] == {5, 7}
    return "full trees of height 2 have 5 or 7 nodes; only the perfect one has 7"


@claim("Ch04", "refuted", "binary search claim without the condition 'the array is sorted'")
def _():
    def bs(a, t):
        lo, hi = 0, len(a) - 1
        while lo <= hi:
            m = (lo + hi) // 2
            if a[m] == t:
                return m
            lo, hi = (m + 1, hi) if a[m] < t else (lo, m - 1)
        return -1
    assert bs([3, 1, 2], 3) == -1 and all(bs(list(range(n)), t) == t for n in range(1, 20) for t in range(n))
    return "bsearch([3, 1, 2], 3) = -1 although 3 is present"


# ---------------------------------------------------------------- chapter 6 and 7
@claim("Ch06", "refuted", "'is a colleague of' as an example of neither symmetric nor antisymmetric")
def _():
    sym = lambda r: all((b, a) in r for a, b in r)
    anti = lambda r: all(a == b or (b, a) not in r for a, b in r)
    colleague, good = {(1, 2), (2, 1)}, {(1, 2), (2, 1), (1, 3)}
    assert sym(colleague) and not sym(good) and not anti(good)
    return "colleague is symmetric; {(1,2),(2,1),(1,3)} is neither"


@claim("Ch06", "refuted", "'the fixed comparator makes TreeSet<Task> safe'")
def _():
    rank = {"HIGH": 2, "MEDIUM": 1, "LOW": 0}
    cmp = lambda a, b: (rank[b[1]] > rank[a[1]]) - (rank[b[1]] < rank[a[1]])
    a, b = ("fix login", "HIGH"), ("fix payment", "HIGH")
    assert a != b and cmp(a, b) == 0
    return "two different HIGH tasks compare as 0, so a TreeSet keeps only one"


@claim("Ch07", "refuted", "'key -> ciphertext of one fixed message must be a bijection'")
def _():
    # toy cipher: 2-bit blocks, 24 permutations, 4 keys. Each E_k is a bijection on blocks; key -> E_k(0) is not.
    perms = list(it.permutations(range(4)))
    e = [perms[0], perms[1], perms[6], perms[23]]
    assert all(sorted(p) == [0, 1, 2, 3] for p in e) and len({p[0] for p in e}) < 4
    return "all 4 toy keys decrypt correctly, yet two keys send block 0 to the same ciphertext"


# ---------------------------------------------------------------- chapter 8 and 9
@claim("Ch08", "refuted", "P(95, 8) is 5.7 * 10^15")
def _():
    assert "%.1e" % math.perm(95, 8) == "4.9e+15" and "%.1e" % 95 ** 8 == "6.6e+15"
    return "P(95,8) = %d, 95^8 = %d, ratio %.2f" % (math.perm(95, 8), 95 ** 8, math.perm(95, 8) / 95 ** 8)


@claim("Ch08", "refuted", "2^50 steps at 10^9 per second take 11 days")
def _():
    assert 13.0 <= 2 ** 50 / 1e9 / 86400 < 13.1
    return "%.1f days" % (2 ** 50 / 1e9 / 86400)


@claim("Ch08", "refuted", "'the alternating sum of C(n,k) is 0' for every n (n = 0 gives 1)")
def _():
    s = lambda n: sum((-1) ** k * math.comb(n, k) for k in range(n + 1))
    assert s(0) == 1 and all(s(n) == 0 for n in range(1, 40))
    return "n = 0 gives 1; n = 1..39 give 0 (proof for n >= 1 in Ch08)"


def p_shared(n, m):
    q = Fraction(1)
    for i in range(n):
        q *= Fraction(m - i, m)
    return 1 - q


@claim("README wk 8", "complete", "birthday: 30 people about 70.63 %, 23 people are the first above 50 %")
def _():
    assert round(float(p_shared(30, 365)) * 100, 2) == 70.63 and p_shared(22, 365) < Fraction(1, 2) < p_shared(23, 365)
    return "30 -> %.4f, 22 -> %.4f, 23 -> %.4f" % tuple(float(p_shared(n, 365)) for n in (30, 22, 23))


@claim("Ch09", "refuted", "'50 % collision at sqrt(m)': 32 keys in 1,000 buckets, 1.87 million short links")
def _():
    n = next(n for n in range(1, 1001) if p_shared(n, 1000) >= Fraction(1, 2))
    m = 62 ** 7
    root = math.isqrt(m)
    p = -math.expm1(-root * (root - 1) / (2 * m))                # 1 - exp(-n(n-1)/2m), the usual approximation
    half = math.sqrt(2 * m * math.log(2))
    assert n == 38 and 0.39 < p < 0.40 and 2.20e6 < half < 2.22e6
    return "1,000 buckets: 38 keys; 62^7 codes: sqrt gives %.0f %%, 50 %% needs about %.2f million" % (100 * p, half / 1e6)


@claim("Ch09", "refuted", "'2,000 buckets guarantee at most 5 of 10,000 keys per bucket'")
def _():
    counts = [10000] + [0] * 1999                                # a hash function may send every key to bucket 0
    assert sum(counts) == 10000 and len(counts) == 2000 and max(counts) == 10000
    assert math.ceil(10000 / 2000) == 5 and math.ceil(10000 / 1999) == 6
    return "h(x) = 0 puts all 10,000 in one bucket; 2,000 is necessary, never sufficient"


@claim("Ch09", "checked", "Erdos-Szekeres: 5 distinct numbers hold a monotone run of 3 (all 120 orders); 4 do not suffice")
def _():
    mono = lambda p, k: any(all(x < y for x, y in zip(s, s[1:])) or all(x > y for x, y in zip(s, s[1:])) for s in it.combinations(p, k))
    assert all(mono(p, 3) for p in it.permutations(range(5))) and not mono((1, 0, 3, 2), 3)
    return "n = 2 complete; 2,1,4,3 has none (general proof in Ch09)"


# ---------------------------------------------------------------- chapter 10
def calls(children, n, stop):
    return 1 + sum(calls(children, c, stop) for c in children(n)) if n > stop else 1


@claim("Ch10", "checked", "the running time of f(n/3)+f(n/3)+f(n/3)+n is linear, not n log n (that is its return value)")
def _():
    t = [calls(lambda n: [n // 3] * 3, 3 ** k, 1) for k in range(1, 9)]
    assert all(x == (3 ** (k + 1) - 1) // 2 for k, x in enumerate(t, 1))
    def value(n):
        return 1 if n <= 1 else 3 * value(n // 3) + n
    assert all(value(3 ** k) == 3 ** k * (k + 1) for k in range(1, 9))
    return "n = 3^8 = 6561: %d calls (3n/2), value %d = n(log3 n + 1)" % (t[-1], value(3 ** 8))


@claim("Ch10", "checked", "the running time of h(n/2)+h(n/4)+n grows like n^0.694, not linearly")
def _():
    t = {k: calls(lambda n: [n // 2, n // 4], 2 ** k, 1) for k in (10, 20)}
    fib = lambda n: round(((1 + 5 ** .5) / 2) ** n / 5 ** .5)
    assert all(t[k] == 2 * fib(k + 2) - 1 or t[k] == 2 * fib(k + 1) - 1 for k in t)
    return "n = 2^20 = %d: only %d calls, exponent log2(phi) = %.3f" % (2 ** 20, t[20], math.log2((1 + 5 ** .5) / 2))


@claim("Ch10", "checked", "T(n) = 2T(n/2) + 1 is linear, not O(log n); the height of a balanced tree is H(n) = H(n/2) + 1")
def _():
    def t2(n):
        return 1 if n == 1 else 2 * t2(n // 2) + 1
    def h(n):
        return 0 if n == 1 else h(n // 2) + 1
    assert t2(1024) == 2047 and h(1024) == 10
    return "n = 1024: 2T(n/2)+1 gives 2047 (linear), H(n/2)+1 gives 10"


@claim("Ch10", "refuted", "psi^10 = -0.0081")
def _():
    psi = (1 - 5 ** .5) / 2
    assert psi ** 10 > 0 and round(psi ** 10, 4) == 0.0081
    return "an even power is positive: +%.5f" % psi ** 10


# ---------------------------------------------------------------- chapter 11 and 12
@claim("Ch11", "refuted", "adjacency lists for 50 million undirected edges hold 60 million entries")
def _():
    assert 10_000_000 + 2 * 50_000_000 == 110_000_000
    return "each undirected edge is stored twice: 10 million lists with 100 million entries"


@claim("Ch12", "refuted", "the 3-variable Karnaugh map group (BC = 01, 11) simplifies to B")
def _():
    ones = {(a, b, c) for a in (0, 1) for b, c in ((0, 1), (1, 1))}
    assert ones == {t for t in it.product((0, 1), repeat=3) if t[2]} != {t for t in it.product((0, 1), repeat=3) if t[1]}
    return "the group is C; B is wrong at A=0, B=0, C=1"


@claim("Ch12", "complete", "priority encoder: Y1 = B + C and Y0 = C + A*(not B); four gates are the minimum with AND, OR, NOT")
def _():
    rows = list(it.product((0, 1), repeat=3))                    # (c, b, a)
    vec = lambda f: sum(f(*r) << i for i, r in enumerate(rows))
    full = 255
    c, b, a = (vec(lambda c, b, a: c), vec(lambda c, b, a: b), vec(lambda c, b, a: a))
    y1 = vec(lambda c, b, a: int(c or b))
    y0 = vec(lambda c, b, a: int(c or (a and not b)))
    table = {(0, 0, 0): (0, 0), (0, 0, 1): (0, 1), (0, 1, 0): (1, 0), (0, 1, 1): (1, 0)}
    assert all(((y1 >> i) & 1, (y0 >> i) & 1) == table.get(r, (1, 1)) for i, r in enumerate(rows))
    level = {frozenset((a, b, c))}
    for gates in range(1, 5):
        nxt = set()
        for s in level:
            for x in s:
                nxt.add(s | {full ^ x})
                for y in s:
                    nxt.add(s | {x & y})
                    nxt.add(s | {x | y})
        level = nxt
        found = any(y0 in s and y1 in s for s in level)
        assert found == (gates == 4), gates
    return "no circuit with 3 two-input AND/OR or NOT gates gives both outputs; 4 gates do"


def main():
    bad = 0
    for where, kind, text, f in CLAIMS:
        try:
            print("[PASS] [%s] %s: %s\n        %s" % (kind, where, text, f()))
        except AssertionError as e:
            bad += 1
            print("[FAIL] %s: %s %s" % (where, text, e))
    print("\n%d statements examined" % len(CLAIMS))
    print("RESULT: " + ("ALL PASS" if not bad else "%d FAILED" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
