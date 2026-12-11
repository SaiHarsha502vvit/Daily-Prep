# Wrong on purpose: takes "share an address" for "arrive at a used one"
def collision_minima(m, k):
    return (-(-m // k), max(0, m - k), max(0, m - k))
