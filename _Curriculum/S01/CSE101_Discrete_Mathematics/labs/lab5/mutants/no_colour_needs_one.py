# Wrong on purpose: the graph without vertices gets one colour
_chi = chromatic_number


def chromatic_number(graph):
    return max(1, _chi(graph))
