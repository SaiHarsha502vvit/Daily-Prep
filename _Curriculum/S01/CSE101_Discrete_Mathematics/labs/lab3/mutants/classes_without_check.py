# Wrong on purpose: groups without testing the three properties
def classes(relation, domain):
    return {frozenset(x for x in domain if (x, a) in relation) for a in domain}
