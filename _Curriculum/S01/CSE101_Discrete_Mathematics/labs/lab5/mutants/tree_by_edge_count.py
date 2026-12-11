# Wrong on purpose: V - 1 edges, without the connection test
def is_tree(graph):
    return len(graph) > 0 and sum(len(x) for x in graph.values()) == 2 * (len(graph) - 1)
