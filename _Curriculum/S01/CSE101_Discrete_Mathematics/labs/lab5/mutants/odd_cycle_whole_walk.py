# Wrong on purpose: the certificate goes back to the start, not to the meeting point
def odd_cycle(u, v, parent):
    a, b = [u], [v]
    while parent[a[-1]] is not None:
        a.append(parent[a[-1]])
        b.append(parent[b[-1]])
    return a + b[-2::-1]
