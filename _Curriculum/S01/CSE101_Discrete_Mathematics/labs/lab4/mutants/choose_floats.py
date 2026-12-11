# Wrong on purpose: uses floating point numbers
def choose(n, k):
    if k < 0 or k > n:
        return 0
    result = 1.0
    for i in range(1, k + 1):
        result = result * (n - k + i) / i
    return int(round(result))
