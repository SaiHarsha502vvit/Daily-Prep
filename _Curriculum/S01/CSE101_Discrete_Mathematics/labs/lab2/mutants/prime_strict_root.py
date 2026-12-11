# Wrong on purpose: d*d < n: squares of primes pass as primes
def is_prime(n):
    d = 2
    while d * d < n:
        if n % d == 0:
            return False
        d += 1
    return n > 1
