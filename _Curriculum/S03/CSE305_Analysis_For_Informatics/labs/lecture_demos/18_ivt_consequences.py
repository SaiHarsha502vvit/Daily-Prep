"""Lecture 4, section 6: three consequences of the intermediate value theorem, found by exact bisection.

A. An odd-degree polynomial has a sign change on [-M, M], M = 1 + sum of |coefficients|.
B. n-th roots of a positive number.
C. A fixed point of a continuous f: [0,1] -> [0,1], as a root of f(x) - x.
Exact Fractions. The final brackets are certified by exact sign tests at their endpoints.
"""
from fractions import Fraction as F


def bisect(f, lo, hi, n):
    """n steps with f(lo) and f(hi) of opposite sign; returns the final bracket."""
    lo, hi = F(lo), F(hi)
    neg = f(lo) < 0
    for _ in range(n):
        m = (lo + hi) / 2
        if (f(m) < 0) == neg:
            lo = m
        else:
            hi = m
    return lo, hi


print("A. p(x) = x^5 - 100 x^4 + 3x - 7")
p = lambda x: x ** 5 - 100 * x ** 4 + 3 * x - 7
M = 1 + 100 + 3 + 7
print(f"  M = 1 + |-100| + |3| + |-7| = {M}: p(M) = {p(F(M))}, p(-M) = {p(F(-M))}")
print(f"  a guess M = 50 instead: p(50) = {p(F(50))}, p(-50) = {p(F(-50))} (both negative: [-50, 50] is not a bracket)")
lo, hi = bisect(p, -M, M, 60)
print(f"  60 steps on [-{M}, {M}]: p(lo) < 0 < p(hi): {p(lo) < 0 < p(hi)}, width {float(hi - lo):.3e}, lo = {float(lo):.10f}")

print()
print("B. n-th root of c by bisection on [1, c] (c > 1), 50 steps; certificate lo^n < c < hi^n")
print("  c  | n | lo                 | hi                 | lo^n < c < hi^n")
for c, n in ((2, 3), (10, 5), (7, 2)):
    lo, hi = bisect(lambda x: x ** n - c, 1, c, 50)
    print(f"  {c:>2} | {n} | {float(lo):.15f} | {float(hi):.15f} | {lo ** n < c < hi ** n}")

print()
print("C. f(x) = 1 - x^3 maps [0,1] into [0,1]; root of g(x) = f(x) - x on [0,1]")
f = lambda x: 1 - x ** 3
g = lambda x: f(x) - x
print(f"  g(0) = {g(F(0))}, g(1) = {g(F(1))}")
lo, hi = bisect(g, 0, 1, 50)
print(f"  50 steps: g(lo) > 0 > g(hi): {g(lo) > 0 > g(hi)}, lo = {float(lo):.15f}, f(lo) - lo = {float(g(lo)):.3e}")
