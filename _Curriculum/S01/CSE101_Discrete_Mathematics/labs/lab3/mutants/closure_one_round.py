# Wrong on purpose: adds shortcuts once
def transitive_closure(relation):
    return set(relation) | {(a, d) for a, b in relation for c, d in relation if b == c}
