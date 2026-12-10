#!/usr/bin/env python3
"""A small relational algebra evaluator for B3-DB lecture L01.

Every operator is a function that takes relations and returns a relation, and reports how many tuples it produced
to the global METER, so two equivalent expressions can be compared by the number of intermediate tuples.

A Relation is a list of attribute names and a list of tuples.  By default it is a SET (duplicates are removed
after every operator, as in the textbook algebra); Relation(..., bag=True) keeps duplicates, as SQL does.
NULL is Python None.  Predicates are functions of a dict {attribute: value} that return True, False or None
(unknown); a selection keeps a tuple only when the predicate is exactly True.  The helpers eq, lt, le, gt, ge, ne,
AND, OR, NOT implement SQL's three-valued logic.

Run `python algebra.py` for a self-test (it prints OK lines and ends with RESULT: ALL PASS).
"""
import itertools
import sys
from collections import defaultdict


# ---------------------------------------------------------------- three-valued logic (None = unknown)
def eq(a, b): return None if a is None or b is None else a == b
def ne(a, b): return None if a is None or b is None else a != b
def lt(a, b): return None if a is None or b is None else a < b
def le(a, b): return None if a is None or b is None else a <= b
def gt(a, b): return None if a is None or b is None else a > b
def ge(a, b): return None if a is None or b is None else a >= b


def AND(*xs):
    if any(x is False for x in xs):
        return False
    return None if any(x is None for x in xs) else True


def OR(*xs):
    if any(x is True for x in xs):
        return True
    return None if any(x is None for x in xs) else False


def NOT(x): return None if x is None else (not x)


# ---------------------------------------------------------------- the meter
class Meter:
    """Counts the tuples every operator produces. `total` is the sum over all operators of the expression."""
    def __init__(self):
        self.log = []

    def reset(self):
        self.log = []

    def emit(self, op, rel):
        self.log.append((op, len(rel.rows)))
        return rel

    @property
    def total(self):
        return sum(n for _, n in self.log)

    def report(self, title=""):
        lines = ["%-34s %s" % (title, "tuples produced")] if title else []
        for op, n in self.log:
            lines.append("  %-32s %6d" % (op, n))
        lines.append("  %-32s %6d" % ("TOTAL (intermediate + result)", self.total))
        return "\n".join(lines)


METER = Meter()


# ---------------------------------------------------------------- relations
class Relation:
    def __init__(self, attrs, rows, bag=False):
        self.attrs = list(attrs)
        self.bag = bag
        rows = [tuple(r) for r in rows]
        self.rows = rows if bag else list(dict.fromkeys(rows))      # dict.fromkeys keeps the first of equal tuples

    def __len__(self):
        return len(self.rows)

    def idx(self, a):
        try:
            return self.attrs.index(a)
        except ValueError:
            raise KeyError("no attribute %r in %s" % (a, self.attrs))

    def dicts(self):
        return [dict(zip(self.attrs, r)) for r in self.rows]

    def sorted_rows(self):
        return sorted(self.rows, key=lambda r: tuple((x is None, "" if x is None else x) for x in r))

    def show(self, limit=60):
        w = [max(len(str(a)), *(len(fmt(r[i])) for r in self.rows)) if self.rows else len(str(a))
             for i, a in enumerate(self.attrs)]
        out = [" | ".join(str(a).ljust(w[i]) for i, a in enumerate(self.attrs)), "-+-".join("-" * x for x in w)]
        for r in self.sorted_rows()[:limit]:
            out.append(" | ".join(fmt(x).ljust(w[i]) for i, x in enumerate(r)))
        out.append("(%d row%s%s)" % (len(self.rows), "" if len(self.rows) == 1 else "s", ", bag" if self.bag else ""))
        return "\n".join(out)

    def __repr__(self):
        return self.show()


def fmt(x):
    return "NULL" if x is None else str(x)


def _new(op, attrs, rows, bag):
    return METER.emit(op, Relation(attrs, rows, bag))


def base(name, rel):
    """Reading a stored relation: produces its tuples (so scans are counted too)."""
    return METER.emit("scan " + name, rel)


# ---------------------------------------------------------------- unary operators
def select(rel, pred, label="select"):
    """sigma: keep the tuples for which pred is True (False and unknown are dropped)."""
    return _new(label, rel.attrs, [r for r, d in zip(rel.rows, rel.dicts()) if pred(d) is True], rel.bag)


def project(rel, attrs, label="project"):
    """pi: keep the listed attributes; a set removes the duplicates this creates, a bag keeps them."""
    ix = [rel.idx(a) for a in attrs]
    return _new(label, attrs, [tuple(r[i] for i in ix) for r in rel.rows], rel.bag)


def extend(rel, name, fn, label="extend"):
    """Add a computed attribute (the algebra's generalised projection)."""
    return _new(label, rel.attrs + [name], [r + (fn(d),) for r, d in zip(rel.rows, rel.dicts())], rel.bag)


def rename(rel, mapping, label="rename"):
    """rho: rename attributes, mapping = {old: new}."""
    return _new(label, [mapping.get(a, a) for a in rel.attrs], rel.rows, rel.bag)


def prefix(rel, p):
    """Rename every attribute a to p.a (what SQL does with a table alias)."""
    return rename(rel, {a: "%s.%s" % (p, a) for a in rel.attrs}, "rename " + p)


def order_by(rel, keys):
    """Ordering leaves the algebra: the result is a list, not a set. Returns a bag in the requested order."""
    ix = [rel.idx(k) for k in keys]
    rows = sorted(rel.rows, key=lambda r: tuple((r[i] is None, r[i]) for i in ix))
    out = Relation(rel.attrs, [], True)
    out.rows = rows
    return METER.emit("order by", out)


def group(rel, by, aggs):
    """gamma: group by the attributes `by`; aggs = {name: (function, attribute)} with function in
    count, count_star, sum, avg, min, max. NULLs are ignored by every aggregate except count_star.
    An empty input with by = [] yields ONE row (count 0, the rest NULL), as SQL does."""
    ix = [rel.idx(a) for a in by]
    groups = defaultdict(list)
    for r in rel.rows:
        groups[tuple(r[i] for i in ix)].append(r)
    if not by and not rel.rows:
        groups[()] = []
    out = []
    for key, rs in groups.items():
        vals = []
        for name, (fn, a) in aggs.items():
            xs = [r[rel.idx(a)] for r in rs] if fn != "count_star" else rs
            nn = [x for x in xs if x is not None] if fn != "count_star" else xs
            if fn in ("count", "count_star"):
                vals.append(len(nn))
            elif not nn:
                vals.append(None)
            elif fn == "sum":
                vals.append(sum(nn))
            elif fn == "avg":
                vals.append(sum(nn) / len(nn))
            elif fn == "min":
                vals.append(min(nn))
            elif fn == "max":
                vals.append(max(nn))
            else:
                raise ValueError(fn)
        out.append(key + tuple(vals))
    return _new("group by " + ",".join(by), list(by) + list(aggs), out, False)


# ---------------------------------------------------------------- binary operators
def _same_kind(r, s):
    if len(r.attrs) != len(s.attrs):
        raise ValueError("union-compatible relations need the same number of attributes: %s vs %s" % (r.attrs, s.attrs))


def union(r, s):
    _same_kind(r, s)
    return _new("union", r.attrs, r.rows + s.rows, r.bag and s.bag)


def intersect(r, s):
    _same_kind(r, s)
    if r.bag or s.bag:        # INTERSECT ALL: each tuple min(multiplicity) times
        from collections import Counter
        c = Counter(r.rows) & Counter(s.rows)
        return _new("intersect all", r.attrs, list(c.elements()), True)
    return _new("intersect", r.attrs, [t for t in r.rows if t in set(s.rows)], False)


def difference(r, s):
    _same_kind(r, s)
    if r.bag or s.bag:        # EXCEPT ALL: multiplicities subtract
        from collections import Counter
        c = Counter(r.rows) - Counter(s.rows)
        return _new("except all", r.attrs, list(c.elements()), True)
    ss = set(s.rows)
    return _new("difference", r.attrs, [t for t in r.rows if t not in ss], False)


def product(r, s):
    """Cartesian product; attribute names must be different (use prefix)."""
    clash = set(r.attrs) & set(s.attrs)
    if clash:
        raise ValueError("product needs disjoint attribute names, clash on %s: rename first" % sorted(clash))
    return _new("product", r.attrs + s.attrs, [a + b for a in r.rows for b in s.rows], r.bag or s.bag)


def theta_join(r, s, pred, label="theta join"):
    """R join_theta S = sigma_theta(R x S), evaluated by nested loops (it counts only the tuples it keeps)."""
    clash = set(r.attrs) & set(s.attrs)
    if clash:
        raise ValueError("theta join needs disjoint attribute names, clash on %s: rename first" % sorted(clash))
    attrs = r.attrs + s.attrs
    rows = [a + b for a in r.rows for b in s.rows if pred(dict(zip(attrs, a + b))) is True]
    return _new(label, attrs, rows, r.bag or s.bag)


def _join_parts(r, s):
    common = [a for a in r.attrs if a in s.attrs]
    ri = [r.idx(a) for a in common]
    si = [s.idx(a) for a in common]
    keep = [i for i, a in enumerate(s.attrs) if a not in common]
    return common, ri, si, keep


def natural_join(r, s, label="natural join"):
    """Equality on all attributes with the same name, each shared attribute kept once. Hash join; NULL never matches.
    With no shared attribute this is the Cartesian product."""
    common, ri, si, keep = _join_parts(r, s)
    index = defaultdict(list)
    for t in s.rows:
        k = tuple(t[i] for i in si)
        if None not in k:
            index[k].append(t)
    rows = []
    for a in r.rows:
        k = tuple(a[i] for i in ri)
        if None in k:
            continue
        for b in index.get(k, []):
            rows.append(a + tuple(b[i] for i in keep))
    return _new(label, r.attrs + [s.attrs[i] for i in keep], rows, r.bag or s.bag)


def outer_join(r, s, kind="left", label=None):
    """Natural left, right or full outer join: unmatched tuples are padded with NULL."""
    common, ri, si, keep = _join_parts(r, s)
    index = defaultdict(list)
    for t in s.rows:
        k = tuple(t[i] for i in si)
        if None not in k:
            index[k].append(t)
    rows, matched_s = [], set()
    for a in r.rows:
        k = tuple(a[i] for i in ri)
        ms = index.get(k, []) if None not in k else []
        for b in ms:
            rows.append(a + tuple(b[i] for i in keep))
            matched_s.add(b)
        if not ms and kind in ("left", "full"):
            rows.append(a + (None,) * len(keep))
    if kind in ("right", "full"):
        for b in s.rows:
            if b not in matched_s:
                pad = [None] * len(r.attrs)
                for i, j in zip(ri, si):
                    pad[i] = b[j]
                rows.append(tuple(pad) + tuple(b[i] for i in keep))
    return _new(label or kind + " outer join", r.attrs + [s.attrs[i] for i in keep], rows, r.bag or s.bag)


def semijoin(r, s):
    """R semijoin S: the tuples of R that have a partner in S (R's attributes only, no duplication)."""
    common, ri, si, _ = _join_parts(r, s)
    keys = {tuple(t[i] for i in si) for t in s.rows}
    return _new("semijoin", r.attrs, [a for a in r.rows if tuple(a[i] for i in ri) in keys
                                       and None not in tuple(a[i] for i in ri)], r.bag)


def antijoin(r, s):
    """R antijoin S: the tuples of R that have NO partner in S. (A NULL join value has no partner.)"""
    common, ri, si, _ = _join_parts(r, s)
    keys = {tuple(t[i] for i in si) for t in s.rows}
    return _new("antijoin", r.attrs, [a for a in r.rows if tuple(a[i] for i in ri) not in keys
                                       or None in tuple(a[i] for i in ri)], r.bag)


def divide(r, s):
    """R / S with attrs(S) a subset of attrs(R): the values x of the remaining attributes such that (x, y) is in R
    for EVERY y in S.  Computed by the textbook definition  pi_A(R) - pi_A((pi_A(R) x S) - R)."""
    a_attrs = [a for a in r.attrs if a not in s.attrs]
    pa = project(r, a_attrs, "pi_A(R)")
    allpairs = product(pa, s)
    allpairs = project(allpairs, r.attrs, "reorder")
    missing = difference(allpairs, r)
    bad = project(missing, a_attrs, "pi_A(missing)")
    return difference(pa, bad)


def divide_by_counting(r, s):
    """The same result by counting: x qualifies when it is paired with as many distinct y of S as S has tuples."""
    a_attrs = [a for a in r.attrs if a not in s.attrs]
    sset = set(s.rows)
    cnt = defaultdict(set)
    for t in r.rows:
        y = tuple(t[r.idx(a)] for a in s.attrs)
        if y in sset:
            cnt[tuple(t[r.idx(a)] for a in a_attrs)].add(y)
    # when S is empty, every x of R qualifies (empty "for all"), matching the formula above
    xs = [x for x in {tuple(t[r.idx(a)] for a in a_attrs) for t in r.rows} if len(cnt.get(x, ())) == len(sset)]
    return _new("divide (counting)", a_attrs, xs, False)


def closure(edges, label="transitive closure"):
    """Transitive closure of a binary relation by repeated join: the fixpoint iteration of L03. Returns
    (relation, number of rounds). NOT an algebra expression: the number of joins depends on the data."""
    a, b = edges.attrs
    reach = Relation([a, b], edges.rows)
    rounds = 0
    while True:
        step = project(natural_join(rename(reach, {b: "_m"}), rename(edges, {a: "_m"})), [a, b])
        nxt = Relation([a, b], reach.rows + step.rows)
        rounds += 1
        if len(nxt.rows) == len(reach.rows):
            return METER.emit(label, nxt), rounds
        reach = nxt


# ---------------------------------------------------------------- the university data
COLS = {"professor": ["pid", "name", "dept"], "course": ["cid", "title", "credits", "pid"], "prereq": ["cid", "req"],
        "student": ["sid", "name", "major", "start_year"], "enrolment": ["sid", "cid", "term"],
        "exam": ["sid", "cid", "attempt", "grade"]}
KINDS = {"professor": "isa", "course": "ssii", "prereq": "ss", "student": "issi", "enrolment": "iss", "exam": "isin"}


def convert(kind, text):
    if text is None:
        return None
    from decimal import Decimal
    return int(text) if kind == "i" else Decimal(text) if kind == "n" else text


def load_university(db="lab"):
    """Read the six tables of data/university.sql from the course server into Relations."""
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import pgcourse as pg
    out = {}
    for t, cols in COLS.items():
        rows = pg.query("select %s from %s" % (", ".join(cols), t), db=db)
        kinds = KINDS[t]
        out[t] = Relation(cols, [tuple(convert(k, v) for k, v in zip(kinds, r)) for r in rows])
    return out


# ---------------------------------------------------------------- self-test
def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        print("[%s] %s" % ("PASS" if cond else "FAIL", name))
        ok = ok and cond

    R = Relation(["a", "b"], [(1, 2), (1, 3), (2, 3)])
    S = Relation(["b", "c"], [(3, 9), (4, 8), (None, 7)])
    check("natural join drops unmatched and NULL keys", natural_join(R, S).rows == [(1, 3, 9), (2, 3, 9)])
    check("left outer join pads with NULL", sorted(map(str, outer_join(R, S).rows)) == sorted(map(str, [(1, 2, None), (1, 3, 9), (2, 3, 9)])))
    check("full outer join keeps both sides", len(outer_join(R, S, "full").rows) == 5)
    check("semijoin + antijoin partition R", len(semijoin(R, S).rows) + len(antijoin(R, S).rows) == len(R.rows))
    check("project removes duplicates in a set", len(project(R, ["a"]).rows) == 2)
    check("project keeps duplicates in a bag", len(project(Relation(["a", "b"], R.rows, True), ["a"]).rows) == 3)
    X = Relation(["x", "y"], [(1, "p"), (1, "q"), (2, "p"), (3, "q"), (3, "p"), (3, "r")])
    Y = Relation(["y"], [("p",), ("q",)])
    check("division = formula = counting", sorted(divide(X, Y).rows) == sorted(divide_by_counting(X, Y).rows) == [(1,), (3,)])
    check("division by empty relation gives every x", len(divide(X, Relation(["y"], [])).rows) == 3)
    E = Relation(["a", "b"], [(1, 2), (2, 3), (3, 4)])
    check("closure has 6 pairs after 3 rounds", (len(closure(E)[0].rows), closure(E)[1]) == (6, 3))
    check("3VL: NULL = NULL is unknown", eq(None, None) is None and OR(None, True) is True and AND(None, False) is False)
    check("group by on empty input without keys yields one row", group(Relation(["x"], []), [], {"n": ("count_star", "x"), "s": ("sum", "x")}).rows == [(0, None)])
    print("RESULT: ALL PASS" if ok else "RESULT: SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(_selftest())
