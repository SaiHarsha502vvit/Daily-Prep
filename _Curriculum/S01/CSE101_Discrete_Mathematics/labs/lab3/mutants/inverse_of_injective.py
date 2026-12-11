# Wrong on purpose: forgets that every output needs an input
def inverse(f, codomain):
    return {b: a for a, b in f.items()} if is_injective(f) else None
