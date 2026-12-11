# Wrong on purpose: formula used for m <= k as well
def collision_minima(m, k):
    return (-(-m // k), m - k, m - k + 1)
