"""Wrong solution b4: dynamic programming that forgets the cost of the earlier steps: best[S] = cheapest LAST step only."""
from itertools import combinations


def best_left_deep_order(model):
    n = model.n
    best = {frozenset([i]): (0, [i]) for i in range(n)}
    for k in range(2, n + 1):
        for subset in combinations(range(n), k):
            s = frozenset(subset)
            options = []
            for r in s:
                rest = s - {r}
                options.append((model.join_cost(rest, {r}), best[rest][1] + [r]))
            best[s] = min(options, key=lambda o: o[0])
    return best[frozenset(range(n))][1]
