# Wrong on purpose: gives up after the first element
def exists(domain, predicate):
    for x in domain:
        return (True, x) if predicate(x) else (False, None)
    return (False, None)
