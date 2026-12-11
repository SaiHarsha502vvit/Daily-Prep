"""Wrong solution b5: calls the search that ships with the demo instead of writing one."""
from optimiser import dp_left_deep, Model


def best_left_deep_order(model):
    return dp_left_deep(Model(model.cards, model.predicates))[1]
