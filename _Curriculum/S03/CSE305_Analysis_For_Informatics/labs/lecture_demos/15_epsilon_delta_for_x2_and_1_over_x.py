"""Lecture 4, section 3: the delta of an epsilon-delta proof depends on the point.

Claim 1 (x^2 at a):  delta = min(1, eps / (2|a| + 1)).
Claim 2 (1/x at a > 0): delta = min(a/2, eps a^2 / 2).
The proofs are in the text. The script spot-checks them on finitely many test points, exact Fractions.
"""
from fractions import Fraction as F

eps = F(1, 100)


def test_points(a, delta, k=40):
    """Points x with |x - a| < delta: a + t*delta for t = j/k, j = -(k-1)..(k-1)."""
    return [a + delta * F(j, k) for j in range(-(k - 1), k)]


print("A. f(x) = x^2, eps = 1/100, delta = min(1, eps/(2|a|+1))")
print("  a      | delta            | largest |x^2 - a^2| on 79 test points | below eps")
for a in (F(1), F(1000)):
    d = min(F(1), eps / (2 * abs(a) + 1))
    worst = max(abs(x * x - a * a) for x in test_points(a, d))
    print(f"  {str(a):>6} | {str(d):>16} | {float(worst):.6e}{'':>21} | {worst < eps}")

print()
print("B. f(x) = 1/x, eps = 1/100, delta = min(a/2, eps a^2/2)")
print("  a        | delta                | largest |1/x - 1/a| on 79 test points | below eps")
for a in (F(1), F(1, 1000)):
    d = min(a / 2, eps * a * a / 2)
    worst = max(abs(1 / x - 1 / a) for x in test_points(a, d))
    print(f"  {str(a):>8} | {str(d):>20} | {float(worst):.6e}{'':>22} | {worst < eps}")
