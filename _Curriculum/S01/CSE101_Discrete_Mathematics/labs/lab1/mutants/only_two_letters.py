# Wrong on purpose: ignores n and always uses two letters
_tt = truth_table


def classify(f, n):
    values = [f(*r) for r in product((False, True), repeat=2)]
    return 'tautology' if all(values) else 'contingency' if any(values) else 'contradiction'
