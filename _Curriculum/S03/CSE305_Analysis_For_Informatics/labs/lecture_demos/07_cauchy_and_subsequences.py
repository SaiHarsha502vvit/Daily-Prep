"""Lecture 2, section 7: Heron is a Cauchy sequence in Q (tail spread shrinks, every term rational)."""
from fractions import Fraction


def heron(x):
    return (x + 2 / x) / 2


print("A. Heron in Q: the tail spread max |x_m - x_n| over m, n >= N (terms x_0..x_8, exact)")
xs = [Fraction(2)]
for _ in range(8):
    xs.append(heron(xs[-1]))
for N in range(0, 6):
    tail = xs[N:]
    spread = max(tail) - min(tail)
    print(f"  N = {N}: spread = {float(spread):.3e}")
print("  every x_n is a rational, and x_n^2 - 2 > 0 for all of them:", all(x * x > 2 for x in xs))

