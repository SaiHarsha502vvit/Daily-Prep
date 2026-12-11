# Wrong on purpose: claims about nothing are called false
def for_all(domain, predicate):
    if not domain:
        return (False, None)
    for x in domain:
        if not predicate(x):
            return (False, x)
    return (True, None)
