# Wrong on purpose: a pair (a, a) is taken for a violation
_v = violation


def violation(relation, domain, prop):
    if prop == 'antisymmetric':
        return next(((a, b) for a, b in relation if (b, a) in relation), None)
    return _v(relation, domain, prop)
