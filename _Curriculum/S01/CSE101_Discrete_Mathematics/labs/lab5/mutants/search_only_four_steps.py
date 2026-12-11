# Wrong on purpose: the search stops four steps from the start
def reachable(graph, start):
    seen = {start}
    for _ in range(4):
        seen |= {w for v in seen for w in graph[v]}
    return seen
