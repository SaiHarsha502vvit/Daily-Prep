# Wrong on purpose: starts once and forgets the other pieces
_two = two_colour


def two_colour(graph):
    if not graph:
        return ('bipartite', {})
    piece = reachable(graph, next(iter(graph)))
    return _two({v: graph[v] for v in graph if v in piece})
