#!/usr/bin/env python3
"""Grader for Lab 5.  Usage: python check_lab5.py [file.py]   (default: lab5_student.py)"""
import copy
import itertools as it
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from grading import Grader, first, same                                # noqa: E402

g = Grader("Lab 5", "lab5_student.py")
s = g.s


def graphs(n):
    pairs = list(it.combinations(range(n), 2))
    for bits in range(1 << len(pairs)):
        yield make(n, [e for i, e in enumerate(pairs) if bits >> i & 1])


def make(n, edges):
    g_ = {v: set() for v in range(n)}
    for u, v in edges:
        g_[u].add(v)
        g_[v].add(u)
    return g_


def edges(gr):
    return [(u, v) for u in gr for v in gr[u] if u < v]


def parts(gr):
    """Number of connected components, by merging labels (a different method from the one in the lab page)."""
    lab = {v: v for v in gr}
    for u, v in edges(gr):
        old, new = lab[u], lab[v]
        lab = {x: new if y == old else y for x, y in lab.items()}
    return len(set(lab.values()))


SMALL = [gr for n in range(0, 6) for gr in graphs(n)]
LARGER = [make(9, [(i, i + 1) for i in range(8)]),                                                # a path
          make(9, [(i, (i + 1) % 9) for i in range(9)]),                                          # a cycle
          make(8, [(0, 1), (1, 2), (2, 3), (4, 5), (5, 6), (6, 7)]),                              # two paths
          make(8, [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4)]),              # two cycles
          make(9, [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (5, 6), (6, 7), (7, 8)]),              # a tree with a long arm
          make(9, [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8)])]              # as many edges as a tree, two pieces


def over(function, want, graphs_=None):
    def test():
        for gr in graphs_ or SMALL + LARGER:
            arg = copy.deepcopy(gr)
            p = same(getattr(s, function)(arg), want(gr), "%s(%r)" % (function, gr)) or (None if arg == gr else "the graph was changed")
            if p:
                return p
    return test


def colourable(gr, k):
    vs = list(gr)
    return any(all(c[u] != c[v] for u, v in edges(gr)) for c in (dict(zip(vs, t)) for t in it.product(range(k), repeat=len(vs))))


def t_two():
    for gr in SMALL + LARGER + [make(7, [(i, (i + 1) % 7) for i in range(7)]), make(9, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 2), (7, 8)])]:
        kind, cert = s.two_colour(copy.deepcopy(gr))
        if kind == "bipartite":
            if set(cert) != set(gr) or not set(cert.values()) <= {0, 1} or any(cert[u] == cert[v] for u, v in edges(gr)):
                return "%r is not a valid 2-colouring of %r" % (cert, gr)
        elif kind == "odd cycle":
            k = len(cert)
            if k % 2 == 0 or k < 3 or len(set(cert)) != k or any(cert[(i + 1) % k] not in gr[cert[i]] for i in range(k)):
                return "%r is not an odd cycle of %r" % (cert, gr)
        else:
            return "unknown answer %r" % kind


def euler(gr):
    odd = sum(len(gr[v]) % 2 for v in gr)
    if parts(gr) - sum(not gr[v] for v in gr) > 1 or odd > 2:
        return "none"
    return "path" if odd else "circuit"


def euler_by_search(gr):
    """Try every trail. Used to check the rule above on the small graphs."""
    es = {frozenset(e) for e in edges(gr)}

    def go(v, left):
        if not left:
            return {v}
        return {x for w in gr[v] if frozenset((v, w)) in left for x in go(w, left - {frozenset((v, w))})}
    found = {(a == b) for a in gr for b in go(a, es)}
    return "circuit" if True in found or not es else "path" if found else "none"


def t_euler():
    for n in range(0, 5):
        for gr in graphs(n):
            assert euler(gr) == euler_by_search(gr), "grader error"
    return over("euler_kind", euler)()


def t_topo():
    def one(d):
        arg = copy.deepcopy(d)
        kind, cert = s.topological_order(arg)
        if arg != d:
            return "the graph was changed"
        if kind == "order":
            if sorted(cert) != sorted(d):
                return "%r does not list every vertex of %r exactly once" % (cert, d)
            pos = {v: i for i, v in enumerate(cert)}
            bad = [(u, v) for u in d for v in d[u] if pos[u] >= pos[v]]
            return "in %r the arrow %r points backwards; graph %r" % (cert, bad[0], d) if bad else None
        if kind != "cycle" or not cert or len(set(cert)) != len(cert) or any(cert[(i + 1) % len(cert)] not in d[cert[i]] for i in range(len(cert))):
            return "%r, %r is neither an order nor a cycle of %r" % (kind, cert, d)
    arcs = [(u, v) for u in range(4) for v in range(4) if u != v]
    for bits in range(1 << 12):
        d = {v: set() for v in range(4)}
        for i, (u, v) in enumerate(arcs):
            if bits >> i & 1:
                d[u].add(v)
        p = one(d)
        if p:
            return p
    return one({}) or one({0: {0}}) or one({i: {i + 1} if i < 300 else set() for i in range(301)}) \
        or one({"A": {"B", "C"}, "B": {"D"}, "C": {"D", "E"}, "D": set(), "E": set(), "F": {"A", "G"}, "G": {"F"}})


def t_chi():
    k33 = make(6, [(a, b) for a in range(3) for b in range(3, 6)])
    wheel = make(6, [(i, (i + 1) % 5) for i in range(5)] + [(5, i) for i in range(5)])
    special = [make(0, []), make(1, []), k33, wheel, make(6, list(it.combinations(range(6), 2)))]
    return over("chromatic_number", lambda gr: next(k for k in range(0, 7) if colourable(gr, k)), special + SMALL[::5])()


def t_sop():
    for n in range(0, 4):
        rows = list(it.product((0, 1), repeat=n))
        for vals in it.product((0, 1), repeat=len(rows)):
            t = dict(zip(rows, vals))
            ms = s.minterms(lambda *r: t[r], n)
            p = same(ms, [r for r in rows if t[r]], "minterms of the function with values %r" % (vals,))
            p = p or first(same(int(s.evaluate_sop(ms, r)), t[r], "evaluate_sop(%r, %r)" % (ms, r)) for r in rows)
            if p:
                return p


def t_masks():
    for a in range(16):
        for b in range(16):
            bits = [i for i in range(4) if b >> i & 1]
            p = first([same(s.has_all(a, b), all(a >> i & 1 for i in bits), "has_all(0b%s, 0b%s)" % (bin(a)[2:], bin(b)[2:])),
                       same(s.has_any(a, b), any(a >> i & 1 for i in bits), "has_any(0b%s, 0b%s)" % (bin(a)[2:], bin(b)[2:]))])
            if p:
                return p


g.check("is_connected: all 1,100 graphs with up to 5 vertices and 6 larger ones", over("is_connected", lambda gr: parts(gr) <= 1))
g.check("is_tree: the same graphs", over("is_tree", lambda gr: parts(gr) == 1 and len(edges(gr)) == len(gr) - 1))
g.check("two_colour: a valid colouring or a real odd cycle", t_two)
g.check("euler_kind: compared with a rule that was checked against all trails", t_euler)
g.check("topological_order: all 4,096 directed graphs with 4 vertices, a chain of 301", t_topo)
g.check("chromatic_number: K6, K3,3, a wheel and 225 small graphs", t_chi)
g.check("minterms and evaluate_sop: every function of up to 3 letters", t_sop)
g.check("has_all and has_any: all pairs of 4-bit masks", t_masks)
g.done()
