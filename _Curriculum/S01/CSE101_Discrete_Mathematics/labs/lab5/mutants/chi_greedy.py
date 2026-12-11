# Wrong on purpose: largest degree + 1 is taken for the chromatic number
def chromatic_number(graph):
    return max((len(x) + 1 for x in graph.values()), default=0)
