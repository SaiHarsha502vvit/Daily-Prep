# Wrong on purpose: ties are never compared with a third element
def comparator_violation(cmp, items):
    sign = lambda x: (x > 0) - (x < 0)
    for a in items:
        for b in items:
            if sign(cmp(a, b)) != -sign(cmp(b, a)):
                return ('sign', a, b)
            for c in items:
                if cmp(a, b) > 0 and cmp(b, c) > 0 and not cmp(a, c) > 0:
                    return ('transitive', a, b, c)
    return None
