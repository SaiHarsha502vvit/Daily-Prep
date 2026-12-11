# Wrong on purpose: no way to choose 0 things from 0 kinds
_cc = count_choices


def count_choices(n, k, order, repetition):
    return _cc(n, k, order, repetition) if n else 0
