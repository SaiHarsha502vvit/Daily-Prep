"""Wrong solution b1: greedy. Start with the smallest relation, then always add the relation that gives the smallest next result."""


def best_left_deep_order(model):
    n = model.n
    left = set(range(n))
    first = min(left, key=lambda i: (model.cards[i], i))
    order, left = [first], left - {first}
    while left:
        r = min(left, key=lambda i: (model.join_cost(frozenset(order), {i}), i))
        order.append(r)
        left.remove(r)
    return order
