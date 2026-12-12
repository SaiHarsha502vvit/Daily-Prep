"""Lecture 4, section 1: a sign change f(a) < 0 < f(b) does not give a root without continuity or completeness.

A. A step function: bisection keeps a sign change forever and never meets a zero.
B. x^2 - 2 on the rationals: bisection keeps a sign change inside Q and never meets a zero in Q.
All arithmetic is exact (Fraction).
"""
from fractions import Fraction as F


def step(x):
    return F(-1) if x < F(1, 2) else F(1)


def g(x):
    return x * x - 2


def bisect(f, lo, hi, steps):
    """Keep f(lo) < 0 < f(hi); returns the bracket after each step and whether a midpoint value was ever 0."""
    out, hit_zero = [(lo, hi)], False
    for _ in range(steps):
        mid = (lo + hi) / 2
        v = f(mid)
        if v == 0:
            hit_zero = True
        if v < 0:
            lo = mid
        else:
            hi = mid
        out.append((lo, hi))
    return out, hit_zero


print("A. step(x) = -1 for x < 1/2, +1 for x >= 1/2, on [0, 1]")
brackets, zero = bisect(step, F(0), F(1), 60)
print("  n | width     | step(lo) | step(hi) | lo")
for n in (0, 5, 60):
    lo, hi = brackets[n]
    print(f"  {n:>2} | {float(hi - lo):.3e} | {int(step(lo)):>8} | {int(step(hi)):>8} | {float(lo):.12f}")
print(f"  a midpoint value was 0 in 60 steps: {zero}")

print()
print("B. g(x) = x^2 - 2 on [1, 2], rational endpoints, exact")
brackets, zero = bisect(g, F(1), F(2), 40)
print("  n | width     | g(lo)      | g(hi)     | denominator of lo")
for n in (0, 5, 40):
    lo, hi = brackets[n]
    print(f"  {n:>2} | {float(hi - lo):.3e} | {float(g(lo)):>10.3e} | {float(g(hi)):>9.3e} | {lo.denominator}")
print(f"  a midpoint value was 0 in 40 steps: {zero}")
print(f"  g(lo) < 0 < g(hi) at all 41 brackets: {all(g(l) < 0 < g(h) for l, h in brackets)}")
