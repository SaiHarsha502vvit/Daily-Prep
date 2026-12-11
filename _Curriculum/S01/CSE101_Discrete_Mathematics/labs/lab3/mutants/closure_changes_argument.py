# Wrong on purpose: works on the caller's set
def transitive_closure(relation):
    while True:
        new = {(a, d) for a, b in relation for c, d in relation if b == c} - relation
        if not new:
            return relation
        relation |= new
