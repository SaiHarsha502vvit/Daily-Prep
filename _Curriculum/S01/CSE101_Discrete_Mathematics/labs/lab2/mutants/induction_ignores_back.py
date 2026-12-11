# Wrong on purpose: one base is always enough
def proved_numbers(bases, back, step_from, limit):
    return list(range(min(bases), limit + 1)) if bases else []
