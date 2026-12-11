# Wrong on purpose: everything that is not a tautology is called a contradiction
def classify(f, n):
    return 'tautology' if all(v for _, v in truth_table(f, n)) else 'contradiction'
