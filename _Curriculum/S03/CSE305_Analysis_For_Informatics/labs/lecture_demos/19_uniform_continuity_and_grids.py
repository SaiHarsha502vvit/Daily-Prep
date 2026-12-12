"""Lecture 4, sections 9 and 10: witnesses that uniform continuity fails, Lipschitz constants and grid sizes.

Exact Fractions. 'Guaranteed' numbers follow from the proofs in the text; 'measured' numbers come from test points.
"""
from fractions import Fraction as F
from math import ceil, floor

print("A. x^2 on R is not uniformly continuous. eps = 1; for delta = 1/k take x = k, y = k + 1/(2k)")
print("  k    | delta = 1/k | |x - y|   | |x^2 - y^2|")
for k in (10, 1000):
    x, y = F(k), F(k) + F(1, 2 * k)
    print(f"  {k:>4} | {float(F(1, k)):.4f}      | {float(abs(x - y)):.6f} | {float(abs(x * x - y * y)):.8f}")

print()
print("B. 1/x on (0, 1] is not uniformly continuous. eps = 1; for delta = 1/k take x = 1/k, y = 1/(2k)")
print("  k    | delta = 1/k | |x - y|   | |1/x - 1/y|")
for k in (10, 1000):
    x, y = F(1, k), F(1, 2 * k)
    print(f"  {k:>4} | {float(F(1, k)):.4f}      | {float(abs(x - y)):.6f} | {float(abs(1 / x - 1 / y)):.1f}")

print()
print("C. Grid for table lookup: nearest grid point, spacing h; error <= L*h/2 if |f(x) - f(y)| <= L|x - y|")
eps = F(1, 1000)
test = [F(j, 20011) for j in range(20012)]       # 20012 test points on [0, 1], off the grid


def run(name, f, a, b, L):
    h = 2 * eps / L                      # guaranteed: L*h/2 = eps
    cells = ceil((b - a) / h)            # grid a, a+h', ... with spacing h' = (b-a)/cells <= h
    h2 = (b - a) / cells
    worst = F(0)
    near = [a + (j + F(1, 3)) * h2 for j in range(min(2000, cells))]      # up to 2000 more test points next to a (all inside [a, b]), where 1/x is steepest
    for x in test + near:
        if a <= x <= b:
            g = a + floor((x - a) / h2 + F(1, 2)) * h2
            worst = max(worst, abs(f(x) - f(g)))
    print(f"  {name:<22} | L = {str(L):>6} | grid points {cells + 1:>9} | measured max error {float(worst):.3e}")


print("  function on interval   | Lipschitz | guaranteed (eps = 1/1000) | measured on the test points")
run("x^2 on [0, 1]", lambda x: x * x, F(0), F(1), F(2))
for a in (F(1, 2), F(1, 10), F(1, 100)):
    run(f"1/x on [{a}, 1]", lambda x: 1 / x, a, F(1), 1 / (a * a))
