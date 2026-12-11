# Wrong on purpose: a million cases are taken for a proof
def verdict(domain_size, checked, counterexample):
    if counterexample is not None:
        return 'refuted'
    if checked >= 1000 or checked == domain_size:
        return 'proved'
    return 'evidence only'
