# Wrong on purpose: overlooks the counterexample 0
def first_counterexample(predicate, numbers):
    found = None
    for n in numbers:
        if not predicate(n) and not found:
            found = n or None
    return found
