# Wrong on purpose: selections with repetition counted as C(n, k)
_cc = count_choices


def count_choices(n, k, order, repetition):
    return _cc(n, k, order, repetition and order)
