"""The cost model and the plan searches of L10 and Lab 6 Part B.

A query is n relations 0..n-1 with row counts and equality join predicates between pairs of them.  The size of the join of a
SET of relations does not depend on the order in which they were joined (assuming independence):

    size(S) = product of the row counts in S  x  product over predicates inside S of 1 / max(d_i, d_j)

where d_i and d_j are the numbers of distinct values of the two join columns.  The cost of a left-deep plan (an order of the
relations: join the first two, then join the third to that result, and so on) is the number of rows all its join steps produce:
cost(order) = sum of size(first k relations) for k = 2..n, the last step included.
Exact fractions are used, so ties are real ties.
"""
import itertools
from fractions import Fraction
from math import factorial


class Model:
    def __init__(self, cards, predicates):
        """cards: row counts.  predicates: list of (i, j, d_i, d_j)."""
        self.cards = list(cards)
        self.n = len(cards)
        self.predicates = [(min(i, j), max(i, j), di if i < j else dj, dj if i < j else di) for i, j, di, dj in predicates]
        self.calls = 0                                   # how often join_cost() was asked
        self._memo = {}

    def size(self, s):
        """Rows in the join of the relations in the set s (no counting)."""
        s = frozenset(s)
        if s not in self._memo:
            r = Fraction(1)
            for i in s:
                r *= self.cards[i]
            for i, j, di, dj in self.predicates:
                if i in s and j in s:
                    r /= max(di, dj)
            self._memo[s] = r
        return self._memo[s]

    def join_cost(self, left, right):
        """The cost of the step that joins the relations in `left` with the relations in `right` (disjoint sets): the number of
        rows it produces.  This is the function a dynamic program asks; every call is counted."""
        self.calls += 1
        return self.size(frozenset(left) | frozenset(right))


def plan_cost(model, order):
    """Cost of the left-deep plan that joins the relations in this order."""
    return sum((model.size(order[:k]) for k in range(2, len(order) + 1)), Fraction(0))


def exhaustive_left_deep(model):
    """Try all n! orders.  Returns (best cost, one best order)."""
    best = None
    for p in itertools.permutations(range(model.n)):
        c = plan_cost(model, p)
        if best is None or c < best[0]:
            best = (c, list(p))
    return best


def dp_left_deep(model):
    """System R's idea: best[S] = cheapest way to join the set S, left-deep.  The last relation r joined to S - {r} costs
    size(S); so best[S] = size(S) + min over r in S of best[S - {r}].  Asks join_cost n * 2**(n-1) times, about."""
    n = model.n
    if n == 1:
        return Fraction(0), [0]
    best = {frozenset([i]): (Fraction(0), [i]) for i in range(n)}
    for k in range(2, n + 1):
        for s in map(frozenset, itertools.combinations(range(n), k)):
            options = []
            for r in s:
                rest = s - {r}
                options.append((best[rest][0] + model.join_cost(rest, {r}), best[rest][1] + [r]))
            best[s] = min(options, key=lambda o: o[0])
    return best[frozenset(range(n))]


def dp_table(model):
    """The same dynamic program, returning every row of the table: (set, best cost, best order)."""
    n = model.n
    best = {frozenset([i]): (Fraction(0), [i]) for i in range(n)}
    rows = []
    for k in range(2, n + 1):
        for s in map(frozenset, itertools.combinations(range(n), k)):
            options = []
            for r in s:
                rest = s - {r}
                options.append((best[rest][0] + model.size(s), best[rest][1] + [r], rest, r))
            o = min(options, key=lambda o: o[0])
            best[s] = (o[0], o[1])
            rows.append((sorted(s), model.size(s), [(sorted(x[2]), x[3], x[0]) for x in options], o[1], o[0]))
    return rows


def dp_bushy(model):
    """Bushy plans: best[S] = size(S) + min over splits S = A + B of best[A] + best[B]  (3**n splits in all)."""
    n = model.n
    best = {frozenset([i]): Fraction(0) for i in range(n)}
    for k in range(2, n + 1):
        for s in map(frozenset, itertools.combinations(range(n), k)):
            items = sorted(s)
            first, others = items[0], items[1:]
            opt = None
            for m in range(0, len(others)):
                for part in itertools.combinations(others, m):
                    a = frozenset((first,) + part)
                    b = s - a
                    c = best[a] + best[b] + model.join_cost(a, b)
                    if opt is None or c < opt:
                        opt = c
            best[s] = opt
    return best[frozenset(range(n))]


def greedy_left_deep(model):
    """Start with the smallest relation, then always add the relation that gives the smallest next intermediate result."""
    left = set(range(model.n))
    first = min(left, key=lambda i: (model.cards[i], i))
    order = [first]
    left.remove(first)
    while left:
        r = min(left, key=lambda i: (model.size(order + [i]), i))
        order.append(r)
        left.remove(r)
    return plan_cost(model, order), order


def count_left_deep(n):
    return factorial(n)


def count_bushy(n):
    """All binary join trees with n labelled leaves (order of the two inputs matters): (2n-2)! / (n-1)!"""
    return factorial(2 * n - 2) // factorial(n - 1)
