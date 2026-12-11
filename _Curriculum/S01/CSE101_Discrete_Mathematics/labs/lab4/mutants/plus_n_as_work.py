# Wrong on purpose: counts + n as n operations
def running_time_and_value(n, known=None):
    known = {} if known is None else known
    if n <= 1:
        return (1, 1)
    if n not in known:
        a, b = running_time_and_value(n // 2, known), running_time_and_value(n // 4, known)
        known[n] = (n + a[0] + b[0], a[1] + b[1] + n)
    return known[n]
