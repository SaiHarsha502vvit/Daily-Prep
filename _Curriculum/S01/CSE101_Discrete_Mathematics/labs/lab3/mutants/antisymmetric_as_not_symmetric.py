# Wrong on purpose: antisymmetric read as "not symmetric"
_v = violation


def violation(relation, domain, prop):
    if prop == 'antisymmetric':
        bad = _v(relation, domain, 'symmetric')
        return None if bad else next(iter(relation), None)
    return _v(relation, domain, prop)
