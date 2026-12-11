# Wrong on purpose: counts odd degrees only
def euler_kind(graph):
    odd = sum(len(graph[v]) % 2 for v in graph)
    return {0: 'circuit', 2: 'path'}.get(odd, 'none')
