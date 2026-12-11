"""Lab 1: truth tables, entailment and quantifiers. Replace every 'raise NotImplementedError'.

A formula with n letters is a Python function with n Boolean parameters, for example  lambda p, q: p and not q.
A row is a tuple of n Booleans. Rows are listed like a binary counter: (False, False), (False, True), (True, False), (True, True).
"""
from itertools import product


def implies(p, q):
    """The value of p -> q."""
    raise NotImplementedError


def truth_table(f, n):
    """A list of (row, value) for all 2**n rows, in the order described above."""
    raise NotImplementedError


def classify(f, n):
    """'tautology', 'contradiction' or 'contingency'."""
    raise NotImplementedError


def entails(assumptions, conclusion, n):
    """Does the conclusion hold in EVERY row in which ALL assumptions hold?

    Return (True, None), or (False, row) with the first row that satisfies all assumptions and not the conclusion.
    """
    raise NotImplementedError


def equivalent(f, g, n):
    """(True, None), or (False, row) with the first row in which f and g differ."""
    raise NotImplementedError


def for_all(domain, predicate):
    """(True, None), or (False, x) with the first x for which the predicate is false."""
    raise NotImplementedError


def exists(domain, predicate):
    """(True, x) with the first x for which the predicate is true, or (False, None)."""
    raise NotImplementedError


def forall_exists(xs, ys, related):
    """For every x there is a y with related(x, y). The y may depend on x. Return a Boolean."""
    raise NotImplementedError


def exists_forall(xs, ys, related):
    """There is one y with related(x, y) for every x. Return a Boolean."""
    raise NotImplementedError
