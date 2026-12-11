# Wrong on purpose: accepts the graph without vertices
_t = is_tree


def is_tree(graph):
    return not graph or _t(graph)
