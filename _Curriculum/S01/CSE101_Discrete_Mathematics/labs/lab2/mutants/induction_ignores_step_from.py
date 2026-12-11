# Wrong on purpose: the horse proof: the step is used where it was not proved
def proved_numbers(bases, back, step_from, limit):
    proved = set()
    for n in range(min(bases, default=limit + 1), limit + 1):
        if n in bases or n - back in proved:
            proved.add(n)
    return sorted(proved)
