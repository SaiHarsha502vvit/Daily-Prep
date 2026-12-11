# Wrong on purpose: the certificate contains vertices that are not on the cycle
_to = topological_order


def topological_order(digraph):
    kind, cert = _to(digraph)
    if kind == 'order':
        return (kind, cert)
    tail = [v for v in digraph if v not in cert and digraph[v] & set(cert)]
    return (kind, tail[:1] + cert)
