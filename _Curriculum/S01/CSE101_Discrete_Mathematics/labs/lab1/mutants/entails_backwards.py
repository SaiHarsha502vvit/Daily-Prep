# Wrong on purpose: looks for rows in which the conclusion holds and an assumption fails
def entails(assumptions, conclusion, n):
    for row in product((False, True), repeat=n):
        if conclusion(*row) and not all(a(*row) for a in assumptions):
            return (False, row)
    return (True, None)
