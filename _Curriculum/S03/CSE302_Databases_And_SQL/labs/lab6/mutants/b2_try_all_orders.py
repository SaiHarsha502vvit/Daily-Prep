"""Wrong solution b2: tries all n! orders. Correct, and hopeless with 12 relations."""
from itertools import permutations


def best_left_deep_order(model):
    best = None
    for p in permutations(range(model.n)):
        c = sum(model.join_cost(frozenset(p[:k - 1]), {p[k - 1]}) for k in range(2, model.n + 1))
        if best is None or c < best[0]:
            best = (c, list(p))
    return best[1]
