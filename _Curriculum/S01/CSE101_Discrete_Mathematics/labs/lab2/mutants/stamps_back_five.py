# Wrong on purpose: the step adds a 5-cent stamp
def stamps(n):
    if n >= 17:
        a, b = stamps(n - 5)
        return (a, b + 1)
    for b in range(n // 5 + 1):
        if (n - 5 * b) % 4 == 0:
            return ((n - 5 * b) // 4, b)
    return None
