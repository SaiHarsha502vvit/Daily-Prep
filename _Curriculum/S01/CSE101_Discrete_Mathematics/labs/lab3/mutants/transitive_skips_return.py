# Wrong on purpose: a -> b -> a is not checked for (a, a)
_v = violation


def violation(relation, domain, prop):
    if prop == 'transitive':
        return next(((a, b, d) for a, b in relation for c, d in relation if b == c and a != d and (a, d) not in relation), None)
    return _v(relation, domain, prop)
