# Wrong on purpose: forgets the base cases
def level_work(a, b, d, n):
    work, calls = [], 1
    while n > 1:
        work.append(calls * n ** d)
        calls, n = calls * a, n // b
    return work
