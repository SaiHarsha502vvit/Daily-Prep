# Wrong on purpose: rounds m/k down
def collision_minima(m, k):
    return (m // k, max(0, m - k), m - k + 1 if m > k else 0)
