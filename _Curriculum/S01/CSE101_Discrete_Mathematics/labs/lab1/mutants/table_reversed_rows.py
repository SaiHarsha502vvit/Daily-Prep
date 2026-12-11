# Wrong on purpose: rows start with True
def truth_table(f, n):
    return [(r, f(*r)) for r in product((True, False), repeat=n)]
