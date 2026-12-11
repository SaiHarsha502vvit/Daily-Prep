# Wrong on purpose: range inside the codomain is taken for surjective
def is_surjective(f, codomain):
    return set(f.values()) <= set(codomain)
