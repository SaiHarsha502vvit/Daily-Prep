# Wrong on purpose: lists vertices when they are first seen
def topological_order(digraph):
    order = []

    def visit(v):
        if v not in order:
            order.append(v)
            for w in digraph[v]:
                visit(w)
    for v in digraph:
        visit(v)
    return ('order', order)
