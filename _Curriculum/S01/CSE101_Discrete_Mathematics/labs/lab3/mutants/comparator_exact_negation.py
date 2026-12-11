# Wrong on purpose: demands cmp(a, b) == -cmp(b, a) instead of opposite signs
_c = comparator_violation


def comparator_violation(cmp, items):
    for a in items:
        for b in items:
            if cmp(a, b) != -cmp(b, a):
                return ('sign', a, b)
    return _c(cmp, items)
