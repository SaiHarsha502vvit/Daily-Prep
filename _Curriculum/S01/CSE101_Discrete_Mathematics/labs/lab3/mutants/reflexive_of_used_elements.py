# Wrong on purpose: elements without any pair are forgotten
_v = violation


def violation(relation, domain, prop):
    if prop == 'reflexive':
        return next(((a,) for p in relation for a in p if (a, a) not in relation), None)
    return _v(relation, domain, prop)
