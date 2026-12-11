# Wrong on purpose: checks f => g only
def equivalent(f, g, n):
    for row in product((False, True), repeat=n):
        if f(*row) and not g(*row):
            return (False, row)
    return (True, None)
