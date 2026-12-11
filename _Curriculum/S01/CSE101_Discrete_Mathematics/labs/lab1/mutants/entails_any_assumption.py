# Wrong on purpose: one true assumption is taken for enough
def entails(assumptions, conclusion, n):
    for row in product((False, True), repeat=n):
        if any(a(*row) for a in assumptions) and not conclusion(*row):
            return (False, row)
    return (True, None)
