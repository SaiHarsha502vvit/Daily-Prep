"""Lab 6, Part B: choose the cheapest left-deep join order by dynamic programming.

`model` (see the lab page) offers:
    model.n                       number of relations, numbered 0 .. n-1
    model.join_cost(left, right)  the cost of the step that joins two disjoint sets of relations (frozensets are fine)
Return the best order as a list of the relation numbers, for example [2, 0, 1, 3].  The cost of an order is the sum, over
k = 2 .. n, of join_cost(first k-1 relations, the k-th relation).  Do not import optimiser.py: it holds the answer.
"""


def best_left_deep_order(model):
    raise NotImplementedError("best_left_deep_order is not written yet")
