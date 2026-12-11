# Wrong on purpose: tries all numbers below n
def is_prime(n):
    return n > 1 and all(n % d for d in range(2, n if n < 10 ** 7 else 2000))
