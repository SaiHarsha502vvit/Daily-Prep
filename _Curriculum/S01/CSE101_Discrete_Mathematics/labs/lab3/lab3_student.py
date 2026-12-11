"""Lab 3: relations and functions. Replace every 'raise NotImplementedError'.

A relation on a set A is a Python set of pairs, for example {(1, 2), (2, 1)}.
A function between finite sets is a dict {input: output}.
"""


def violation(relation, domain, prop):
    """The reason why a property fails, or None if it holds.

    prop is 'reflexive', 'symmetric', 'antisymmetric' or 'transitive'. Return for
      reflexive:      (a,)       with (a, a) missing
      symmetric:      (a, b)     with (a, b) in the relation and (b, a) not
      antisymmetric:  (a, b)     with both (a, b) and (b, a) in the relation and a != b
      transitive:     (a, b, c)  with (a, b) and (b, c) in the relation and (a, c) not
    Any valid example counts.
    """
    raise NotImplementedError


def transitive_closure(relation):
    """The smallest transitive relation that contains the given one, as a new set."""
    raise NotImplementedError


def classes(relation, domain):
    """The equivalence classes as a set of frozensets. Raise ValueError if the relation is not an equivalence relation on the domain."""
    raise NotImplementedError


def comparator_violation(cmp, items):
    """Check the contract of a comparator on all pairs and triples of items (cmp returns a negative number, 0 or a positive number).

    Return None, or
      ('sign', a, b)           if the signs of cmp(a, b) and cmp(b, a) are not opposite
      ('transitive', a, b, c)  if cmp(a, b) > 0 and cmp(b, c) > 0, but not cmp(a, c) > 0
      ('tie', a, b, c)         if cmp(a, b) == 0, but a and b compare with c in different ways
    Any valid example counts. Compare a also with itself: cmp(a, a) must be 0.
    """
    raise NotImplementedError


def is_injective(f):
    raise NotImplementedError


def is_surjective(f, codomain):
    raise NotImplementedError


def inverse(f, codomain):
    """The inverse function as a dict, or None if it does not exist."""
    raise NotImplementedError


def compose(g, f):
    """g after f, as a dict: x -> g(f(x))."""
    raise NotImplementedError


def preimage(f, outputs):
    """The set of all inputs whose output is in outputs. Exists for every function."""
    raise NotImplementedError
