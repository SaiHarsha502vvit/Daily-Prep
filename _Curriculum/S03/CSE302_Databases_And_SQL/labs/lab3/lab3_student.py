"""Lab 3, Part A: functional dependencies, keys, covers and decompositions.

Conventions (read them once, they apply to every function):
  * An attribute is a one-character string such as "A".  A set of attributes is a frozenset of them.
  * A functional dependency (FD) is a pair (lhs, rhs) of frozensets: fd("AB", "C") means AB -> C.
  * `schema` is the frozenset of attributes of the relation (or of a fragment of it).
  * `fds` is a list of FDs of the WHOLE relation.  When `schema` is a fragment, the dependencies that hold on it are all
    X -> A with X and A inside the fragment and A in the closure of X under `fds`; you never need to compute a projection
    as a list, the closure of X under `fds`, cut down to the fragment, is enough.
  * Never change the arguments you are given (copy first).  Return new frozensets / lists.
  * Several answers can be correct (a schema can have more than one minimal cover or BCNF decomposition); the grader
    checks properties of your answer, never one fixed output.
"""


def fd(lhs, rhs):
    """fd("AB", "C") is the dependency AB -> C."""
    return (frozenset(lhs), frozenset(rhs))


def closure(attrs, fds):
    """The attribute closure of the set `attrs` under `fds`: a frozenset."""
    raise NotImplementedError("closure is not written yet")


def is_superkey(attrs, schema, fds):
    """True if `attrs` determines every attribute of `schema`."""
    raise NotImplementedError("is_superkey is not written yet")


def candidate_keys(schema, fds):
    """All candidate keys (minimal superkeys) of `schema`: a list of frozensets, in any order, each key once."""
    raise NotImplementedError("candidate_keys is not written yet")


def minimal_cover(fds):
    """A minimal cover of `fds`: a list of FDs whose right sides each hold ONE attribute, with no extraneous attribute on any
    left side and no redundant FD, equivalent to `fds`.  Drop trivial FDs."""
    raise NotImplementedError("minimal_cover is not written yet")


def bcnf_violations(schema, fds):
    """The BCNF violations of `schema`: a list of FDs (lhs, rhs) that hold on the schema, are non-trivial, and whose lhs is not
    a superkey of the schema.  The list is empty exactly when the schema is in BCNF."""
    raise NotImplementedError("bcnf_violations is not written yet")


def bcnf_decompose(schema, fds):
    """A lossless decomposition of `schema` into fragments (a list of frozensets) that are all in BCNF.  The fragments must cover
    exactly the attributes of `schema`.  If `schema` is already in BCNF, return it whole: [schema]."""
    raise NotImplementedError("bcnf_decompose is not written yet")


def synthesize_3nf(schema, fds):
    """A lossless, dependency-preserving decomposition of `schema` into fragments in 3NF (a list of frozensets) that cover exactly
    the attributes of `schema`."""
    raise NotImplementedError("synthesize_3nf is not written yet")


def is_lossless(schema, fragments, fds):
    """True if joining the projections of any legal instance on `fragments` gives back exactly the instance (use the chase)."""
    raise NotImplementedError("is_lossless is not written yet")


def preserves_dependencies(schema, fragments, fds):
    """True if every FD of `fds` follows from the dependencies that hold inside the single fragments."""
    raise NotImplementedError("preserves_dependencies is not written yet")
