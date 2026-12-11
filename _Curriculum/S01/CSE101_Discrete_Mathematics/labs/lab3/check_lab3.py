#!/usr/bin/env python3
"""Grader for Lab 3.  Usage: python check_lab3.py [file.py]   (default: lab3_student.py)"""
import os
import sys
from itertools import combinations, product

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from grading import Grader, first, same                                # noqa: E402

g = Grader("Lab 3", "lab3_student.py")
s = g.s
A = (1, 2, 3)
PAIRS = list(product(A, A))
RELATIONS = [{p for i, p in enumerate(PAIRS) if bits >> i & 1} for bits in range(512)]

VALID = {"reflexive": lambda r, d, t: len(t) == 1 and t[0] in d and (t[0], t[0]) not in r,
         "symmetric": lambda r, d, t: len(t) == 2 and tuple(t) in r and (t[1], t[0]) not in r,
         "antisymmetric": lambda r, d, t: len(t) == 2 and t[0] != t[1] and tuple(t) in r and (t[1], t[0]) in r,
         "transitive": lambda r, d, t: len(t) == 3 and (t[0], t[1]) in r and (t[1], t[2]) in r and (t[0], t[2]) not in r}
LEN = {"reflexive": 1, "symmetric": 2, "antisymmetric": 2, "transitive": 3}


def holds(r, prop, d=A):
    return not any(VALID[prop](r, d, t) for t in product(d, repeat=LEN[prop]))


def t_violation(prop):
    def test():
        for r in RELATIONS:
            v = s.violation(set(r), set(A), prop)
            if v is None:
                if not holds(r, prop):
                    return "%s does not hold for %s, but None was returned" % (prop, sorted(r))
            elif not VALID[prop](r, A, tuple(v)):
                return "%r is not a violation of %s in %s" % (v, prop, sorted(r))
        return same(s.violation(set(), {1}, prop), (1,) if prop == "reflexive" else None, "the empty relation on {1}, " + prop)
    return test


def closure(r):
    r = set(r)
    while True:
        new = {(a, d) for a, b in r for c, d in r if b == c} - r
        if not new:
            return r
        r |= new


def t_closure():
    for r in RELATIONS:
        arg = set(r)
        p = same(s.transitive_closure(arg), closure(r), "closure of %s" % sorted(r)) or (None if arg == r else "the argument was changed")
        if p:
            return p
    chain = {(i, i + 1) for i in range(8)}
    return same(s.transitive_closure(chain), {(i, j) for i in range(9) for j in range(i + 1, 9)}, "closure of the chain 0..8")


def t_classes():
    n = 0
    for r in RELATIONS:
        eq = all(holds(r, p) for p in ("reflexive", "symmetric", "transitive"))
        try:
            got = s.classes(set(r), set(A))
        except ValueError:
            if eq:
                return "ValueError for the equivalence relation %s" % sorted(r)
            continue
        if not eq:
            return "%s is not an equivalence relation, but no ValueError was raised" % sorted(r)
        n += 1
        p = same(got, {frozenset(x for x in A if (x, a) in r) for a in A}, "classes of %s" % sorted(r))
        if p:
            return p
    return same(n, 5, "number of equivalence relations on {1, 2, 3}")


def sign(x):
    return (x > 0) - (x < 0)


def t_comparator():
    items = ("a", "b", "c")
    pairs = list(product(items, items))

    def valid(table, v):
        c = lambda x, y: table[x, y]
        if v[0] == "sign":
            return len(v) == 3 and sign(c(v[1], v[2])) != -sign(c(v[2], v[1]))
        _, x, y, z = v
        if v[0] == "transitive":
            return c(x, y) > 0 and c(y, z) > 0 and not c(x, z) > 0
        return v[0] == "tie" and c(x, y) == 0 and sign(c(x, z)) != sign(c(y, z))
    for i, vals in enumerate(product((-5, 0, 1), repeat=9)):
        table = dict(zip(pairs, vals))
        ok = not any(valid(table, ("sign", x, y)) for x, y in pairs) and not any(
            valid(table, (k, x, y, z)) for k in ("transitive", "tie") for x, y, z in product(items, repeat=3))
        if ok or i % 7 == 0:
            v = s.comparator_violation(lambda x, y: table[x, y], list(items))
            if ok and v is not None:
                return "a correct comparator was rejected with %r; table %r" % (v, table)
            if not ok and (v is None or not valid(table, tuple(v))):
                return "answer %r is wrong for the table %r" % (v, table)
    rank = {"HIGH": 2, "MEDIUM": 1, "LOW": 0}
    broken = lambda x, y: -1 if rank[x] > rank[y] else 0
    v = s.comparator_violation(broken, list(rank))
    ok = v is not None and valid({(x, y): broken(x, y) for x, y in product(rank, rank)}, tuple(v))
    return None if ok else "the comparator of Chapter 06 breaks the contract; got %r" % (v,)


def functions(xs, ys):
    for out in product(ys, repeat=len(xs)):
        yield dict(zip(xs, out))


def t_kinds():
    for nx, ny in product(range(4), range(4)):
        xs, ys = range(nx), "abc"[:ny]
        for f in functions(xs, ys):
            inj, sur = len(set(f.values())) == nx, set(f.values()) == set(ys)
            p = first([same(s.is_injective(dict(f)), inj, "is_injective(%r)" % f), same(s.is_surjective(dict(f), set(ys)), sur, "is_surjective(%r, %r)" % (f, set(ys)))])
            if p:
                return p


def t_inverse():
    for nx, ny in product(range(4), range(4)):
        ys = "abc"[:ny]
        for f in functions(range(nx), ys):
            bij = len(set(f.values())) == nx == ny
            p = same(s.inverse(dict(f), set(ys)), {b: a for a, b in f.items()} if bij else None, "inverse(%r, %r)" % (f, set(ys)))
            if p:
                return p


def t_compose():
    for f in functions(range(2), "ab"):
        for h in functions("ab", (7, 8, 9)):
            p = same(s.compose(dict(h), dict(f)), {x: h[f[x]] for x in f}, "compose(%r, %r)" % (h, f))
            if p:
                return p


def t_preimage():
    for f in functions(range(3), "ab"):
        for k in range(4):
            for out in combinations("abz", k):
                p = same(s.preimage(dict(f), set(out)), {x for x in f if f[x] in out}, "preimage(%r, %r)" % (f, set(out)))
                if p:
                    return p


for prop in ("reflexive", "symmetric", "antisymmetric", "transitive"):
    g.check("violation, %s: all 512 relations on {1, 2, 3}" % prop, t_violation(prop))
g.check("transitive_closure: all 512 relations and a chain of 9", t_closure)
g.check("classes: exactly the 5 equivalence relations are accepted", t_classes)
g.check("comparator_violation: signs, transitivity, ties", t_comparator)
g.check("is_injective and is_surjective: all functions between sets of up to 3 elements", t_kinds)
g.check("inverse: exists exactly for bijections", t_inverse)
g.check("compose: first f, then g", t_compose)
g.check("preimage: for every function and every set of outputs", t_preimage)
g.done()
