#!/usr/bin/env python3
"""Grader for Lab 1.  Usage: python check_lab1.py [file.py]   (default: lab1_student.py)"""
import os
import sys
from itertools import product

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from grading import Grader, first, same                                # noqa: E402

g = Grader("Lab 1", "lab1_student.py")
s = g.s
B = (False, True)


def formulas(n):
    """Every Boolean function of n letters, as (table, function)."""
    rows = list(product(B, repeat=n))
    for values in product(B, repeat=len(rows)):
        yield values, (lambda *r, t=dict(zip(rows, values)): t[r])


def t_implies():
    want = {(False, False): True, (False, True): True, (True, False): False, (True, True): True}
    return first(same(s.implies(*r), v, "implies%r" % (r,)) for r, v in want.items())


def t_table():
    probs = [same(s.truth_table(lambda: True, 0), [((), True)], "a formula without letters")]
    probs += [same(s.truth_table(f, 2), list(zip(product(B, repeat=2), v)), "table with values %r" % (v,)) for v, f in formulas(2)]
    probs += [same([r for r, _ in s.truth_table(lambda a, b, c: a, 3)], list(product(B, repeat=3)), "row order for 3 letters")]
    return first(probs)


def t_classify():
    def want(v):
        return "tautology" if all(v) else "contradiction" if not any(v) else "contingency"
    return first(same(s.classify(f, n), want(v), "classify of the function with values %r" % (v,)) for n in (2, 0, 1, 3) for v, f in formulas(n))


def t_entails():
    rows = list(product(B, repeat=2))
    fs = list(formulas(2))
    for va, fa in fs:
        for vb, fb in fs:
            for vc, fc in fs[::3]:
                bad = [r for r, a, b, c in zip(rows, va, vb, vc) if a and b and not c]
                p = same(s.entails([fa, fb], fc, 2), (False, bad[0]) if bad else (True, None), "entails, values %r, %r => %r" % (va, vb, vc))
                if p:
                    return p
    chain = [lambda p, q, r: (not p) or q, lambda p, q, r: (not q) or r]
    return first([same(s.entails([], lambda p: p, 1), (False, (False,)), "no assumptions: the conclusion must hold in every row"),
                  same(s.entails(chain, lambda p, q, r: (not p) or r, 3), (True, None), "p -> q, q -> r => p -> r"),
                  same(s.entails(chain, lambda p, q, r: (not r) or p, 3), (False, (False, False, True)), "p -> q, q -> r => r -> p")])


def t_access():
    rule, only = (lambda adm, acc: (not adm) or acc), (lambda adm, acc: (not acc) or adm)
    contra, conv = (lambda adm, acc: acc or not adm), (lambda adm, acc: adm or not acc)
    return first([
        same(s.entails([rule], contra, 2), (True, None), "rule 'admin -> access' => 'no access -> not admin'"),
        same(s.entails([only], contra, 2), (False, (True, False)), "only 'access -> admin' => 'no access -> not admin'"),
        same(s.entails([rule], conv, 2), (False, (False, True)), "rule => 'access -> admin'"),
        same(s.entails([rule, only], conv, 2), (True, None), "rule and 'only admins' => 'access -> admin'")])


def t_equivalent():
    rows = list(product(B, repeat=2))
    fs = list(formulas(2))
    for va, fa in fs:
        for vb, fb in fs:
            bad = [r for r, a, b in zip(rows, va, vb) if a != b]
            p = same(s.equivalent(fa, fb, 2), (False, bad[0]) if bad else (True, None), "equivalent, values %r and %r" % (va, vb))
            if p:
                return p
    and3, zero = (lambda p, q, r: p and q and r), (lambda p, q, r: False)
    return first([same(s.equivalent(and3, zero, 3), (False, (True, True, True)), "p and q and r, compared with False"),
                  same(s.equivalent(lambda p, q, r: p and (q or r), lambda p, q, r: (p and q) or (p and r), 3), (True, None), "distributive law"),
                  same(s.equivalent(lambda: True, lambda: False, 0), (False, ()), "True and False, no letters")])


def t_quantifiers():
    doms = [[], [0], [1], [0, 2, 3, 4, 5], [2, 4, 6], [1, 3], [1, 3, 4, 6]]
    even = lambda x: x % 2 == 0
    probs = []
    for d in doms:
        bad, good = [x for x in d if not even(x)], [x for x in d if even(x)]
        probs += [same(s.for_all(d, even), (False, bad[0]) if bad else (True, None), "for_all(%r, even)" % d),
                  same(s.exists(d, even), (True, good[0]) if good else (False, None), "exists(%r, even)" % d)]
    return first(probs)


def t_nested():
    for nx, ny in product(range(3), range(3)):
        xs, ys = list(range(nx)), list(range(ny))
        pairs = list(product(xs, ys))
        for bits in product(B, repeat=len(pairs)):
            rel = {p for p, b in zip(pairs, bits) if b}
            r = lambda x, y: (x, y) in rel
            p = first([same(s.forall_exists(xs, ys, r), all(any((x, y) in rel for y in ys) for x in xs), "forall_exists, xs=%r, ys=%r, pairs %r" % (xs, ys, sorted(rel))),
                       same(s.exists_forall(xs, ys, r), any(all((x, y) in rel for x in xs) for y in ys), "exists_forall, xs=%r, ys=%r, pairs %r" % (xs, ys, sorted(rel)))])
            if p:
                return p


g.check("implies: all 4 rows", t_implies)
g.check("truth_table: order and values, also with no letters", t_table)
g.check("classify: all functions of 0 to 3 letters", t_classify)
g.check("entails: first counterexample row, also without assumptions", t_entails)
g.check("entails: the four questions about the access rule", t_access)
g.check("equivalent: all 256 pairs of two-letter functions, some with 0 and 3 letters", t_equivalent)
g.check("for_all and exists: witness, counterexample, empty domain", t_quantifiers)
g.check("forall_exists and exists_forall: every relation between sets of up to 2 elements", t_nested)
g.done()
