# Wrong on purpose: divides before multiplying and loses remainders
def choose(n, k):
    if k < 0 or k > n:
        return 0
    result = 1
    for i in range(1, k + 1):
        result = result // i * (n - k + i)
    return result
