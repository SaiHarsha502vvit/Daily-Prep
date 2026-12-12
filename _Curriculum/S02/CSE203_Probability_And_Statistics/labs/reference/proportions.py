from math import erfc, sqrt


def summarize(success_a, size_a, success_b, size_b):
    counts = (success_a, size_a, success_b, size_b)
    if any(type(count) is not int for count in counts):
        raise ValueError("Counts must be integers.")
    if min(success_a, size_a - success_a, success_b, size_b - success_b) < 10:
        raise ValueError("Each group needs at least ten successes and ten failures.")

    a = success_a / size_a
    b = success_b / size_b
    lift = b - a
    pooled = (success_a + success_b) / (size_a + size_b)
    null_se = sqrt(pooled * (1 - pooled) * (1 / size_a + 1 / size_b))
    interval_se = sqrt(a * (1 - a) / size_a + b * (1 - b) / size_b)
    z = lift / null_se
    margin = 1.96 * interval_se
    return lift, z, erfc(abs(z) / sqrt(2)), lift - margin, lift + margin
