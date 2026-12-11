# Wrong on purpose: probability that somebody hits one fixed day
def shared_birthday(n, days):
    return 1 - Fraction(days - 1, days) ** max(0, n - 1)
