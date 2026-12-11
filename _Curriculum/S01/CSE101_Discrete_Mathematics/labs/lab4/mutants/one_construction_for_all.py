# Wrong on purpose: the even distribution for all three questions
def construction(m, k, which):
    return [m // k + (1 if i < m % k else 0) for i in range(k)]
