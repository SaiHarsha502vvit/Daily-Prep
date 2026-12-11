# Wrong on purpose: number of pairs times 1/days
def shared_birthday(n, days):
    return min(Fraction(1), Fraction(n * (n - 1) // 2, days))
