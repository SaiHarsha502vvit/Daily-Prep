"""Lecture 1, section 4 and 5: Archimedean property, density, nested intervals, 0.999... = 1."""
from fractions import Fraction
from math import floor, isqrt

print("A. Archimedean: for x, n = floor(x) + 1 beats x")
for x in [Fraction(7, 2), Fraction(10**6) + Fraction(1, 3)]:
    n = floor(x) + 1
    print(f"  x = {float(x):>15.4f}  n = {n:>8}  n > x: {n > x}")
for eps in [Fraction(1, 1000), Fraction(1, 10**6)]:
    n = floor(1 / eps) + 1
    print(f"  eps = {str(eps):>9}  n = {n:>8}  1/n < eps: {Fraction(1, n) < eps}")

print()
print("B. Density: a rational strictly between a and b")
a, b = Fraction(1, 3), Fraction(334, 1000)
n = floor(1 / (b - a)) + 1
m = floor(n * a) + 1
q = Fraction(m, n)
print(f"  a = {a}, b = {b}, b - a = {b - a}")
print(f"  n = {n}, m = {m}, q = m/n = {q}, a < q < b: {a < q < b}")

print()
print("C. Nested intervals [d/10^k, (d+1)/10^k] around sqrt(2)")
prev_l, prev_r = Fraction(0), Fraction(10)
for k in range(0, 9):
    d = isqrt(2 * 10 ** (2 * k))
    assert d * d < 2 * 10 ** (2 * k) < (d + 1) ** 2          # strict: 2*10^(2k) is never a square
    left, right = Fraction(d, 10**k), Fraction(d + 1, 10**k)
    assert prev_l <= left and right <= prev_r
    prev_l, prev_r = left, right
    text = str(d) if k == 0 else str(d)[0] + "." + str(d)[1:]
    if k % 2 == 0:
        print(f"  k = {k}: left = {text:>10}  width = 10^-{k}  left^2 < 2 < right^2: {left * left < 2 < right * right}")

print()
print("D. 0.999...: the set {1 - 10^-n}")
for n in range(1, 4):
    print(f"  n = {n}: 1 - 10^-{n} = {1 - Fraction(1, 10**n)}")
print("  is any of the first 1000 elements equal to 1:", any(1 - Fraction(1, 10**n) == 1 for n in range(1, 1001)))
for c in [Fraction(99, 100), 1 - Fraction(1, 10**6), 1 - Fraction(1, 10**12)]:
    n = 1
    while 1 - Fraction(1, 10**n) <= c:
        n += 1
    print(f"  claimed upper bound c = 1 - {1 - c}: first n above it is n = {n}")
