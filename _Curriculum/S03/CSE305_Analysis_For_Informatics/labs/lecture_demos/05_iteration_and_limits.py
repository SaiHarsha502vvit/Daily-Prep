"""Lecture 2, sections 1 to 3: iterations as sequences, the eps-N definition."""
from fractions import Fraction
from math import floor


def heron(x):
    return (x + 2 / x) / 2


def lecture1_map(x):
    return (2 * x + 2) / (x + 2)


print("A. Two iterations, exact Fractions (error measure: x^2 - 2)")
x, y = Fraction(2), Fraction(1)
print("  n | Heron x_n (from 2)       | x_n^2 - 2 | map f y_n (from 1) | y_n^2 - 2")
for n in range(0, 6):
    print(f"  {n} | {str(x):>25} | {float(x*x-2):>9.2e} | {str(y):>18} | {float(y*y-2):>10.2e}")
    x, y = heron(x), lecture1_map(y)

print()
print("B. 1/n -> 0 with N(eps) = floor(1/eps) + 1")
for eps in [Fraction(1, 10), Fraction(1, 1000), Fraction(1, 10**6)]:
    N = floor(1 / eps) + 1
    ok = all(Fraction(1, n) < eps for n in range(N, N + 3000))
    print(f"  eps = {str(eps):>9}  N = {N:>8}  |1/n - 0| < eps for n = N..N+2999: {ok}")

print()
print("C. (n+1)/(2n+3) -> 1/2 with N(eps) = floor(1/(4 eps)) + 1")
L = Fraction(1, 2)
print("  eps       | N formula | least N (search) | n = N..N+2999 all within eps")
for eps in [Fraction(1, 10), Fraction(1, 100), Fraction(1, 1000), Fraction(1, 10**6)]:
    N = floor(1 / (4 * eps)) + 1
    ok = all(abs(Fraction(n + 1, 2 * n + 3) - L) < eps for n in range(N, N + 3000))
    least = 1  # the error 1/(2(2n+3)) decreases in n, so the first n that works is the least N
    while abs(Fraction(least + 1, 2 * least + 3) - L) >= eps:
        least += 1
    print(f"  {str(eps):>9} | {N:>9} | {least:>16} | {ok}")

