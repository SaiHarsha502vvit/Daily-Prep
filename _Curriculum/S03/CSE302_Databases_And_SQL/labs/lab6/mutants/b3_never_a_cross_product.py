"""Wrong solution b3: dynamic programming that only adds a relation connected by a predicate to what is already joined.
A cross product is sometimes the cheapest start."""
from itertools import combinations


def best_left_deep_order(model):
    n = model.n
    linked = {i: set() for i in range(n)}
    for i, j, _, _ in model.predicates:
        linked[i].add(j)
        linked[j].add(i)
    best = {frozenset([i]): (0, [i]) for i in range(n)}
    for k in range(2, n + 1):
        for subset in combinations(range(n), k):
            s = frozenset(subset)
            options = []
            for r in s:
                rest = s - {r}
                if rest in best and (linked[r] & rest or not any(linked[r])):
                    cost, order = best[rest]
                    options.append((cost + model.join_cost(rest, {r}), order + [r]))
            if options:
                best[s] = min(options, key=lambda o: o[0])
    full = frozenset(range(n))
    if full in best:
        return best[full][1]
    return list(range(n))
