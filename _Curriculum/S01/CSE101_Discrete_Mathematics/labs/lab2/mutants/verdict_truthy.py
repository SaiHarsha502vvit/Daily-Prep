# Wrong on purpose: counterexample 0 or False counts as none
def verdict(domain_size, checked, counterexample):
    if counterexample:
        return 'refuted'
    return 'proved' if domain_size is not None and checked >= domain_size else 'evidence only'
