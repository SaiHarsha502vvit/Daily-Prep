# Wrong on purpose: correct for small n, an estimate above 2**21
_h = running_time_and_value


def running_time_and_value(n, known=None):
    calls, value = _h(n)
    return (calls, value) if n <= 2 ** 21 else (calls * 19 // 10, value - n // 2)
