"""Lecture 2, section 8: correct digits per step, Heron (x_0 = 2) against bisection on [1, 2], exact Fractions.

Reference: R = isqrt(2 * 10^(2D)) / 10^D, which is within 10^-D of sqrt(2) from below, with D = 3000.
'Correct digits' of an approximation t: the largest k with |t - R| < 10^-k. This is meaningful while the
error is far above 10^-D; every row printed is.
"""
from fractions import Fraction
from math import isqrt

D = 3000
R = Fraction(isqrt(2 * 10 ** (2 * D)), 10 ** D)


def digits(t):
    err = abs(t - R)
    k = 0
    while err < Fraction(1, 10 ** (k + 1)):
        k += 1
    return k


x = Fraction(2)
heron_d = [digits(x)]
for _ in range(10):
    x = (x + 2 / x) / 2
    heron_d.append(digits(x))

lo, hi = Fraction(1), Fraction(2)
bis_d = [digits(lo)]
for _ in range(10):
    mid = (lo + hi) / 2
    if mid * mid < 2:
        lo = mid
    else:
        hi = mid
    bis_d.append(digits(lo))

print("A. Correct decimal digits of x_n (Heron) and of lo_n (bisection), n steps")
print("  n | Heron digits | bisection digits")
for n in range(0, 11):
    print(f"  {n:>2} | {heron_d[n]:>12} | {bis_d[n]:>16}")

print()
print("B. Heron: digits(x_(n+1)) / digits(x_n) for n = 4..9")
print("  " + ", ".join(f"{heron_d[n + 1] / heron_d[n]:.2f}" for n in range(4, 10)))

print()
print("C. Exact identity behind it: x_(n+1)^2 - 2 = (x_n^2 - 2)^2 / (4 x_n^2), n = 0..7")
x = Fraction(2)
ok = True
for _ in range(8):
    nxt = (x + 2 / x) / 2
    ok = ok and (nxt * nxt - 2 == (x * x - 2) ** 2 / (4 * x * x))
    x = nxt
print("  holds for all 8 steps:", ok)

print()
print("D. First step n at which the measured error is below 10^-16 (16 correct digits)")
x = Fraction(2)
n = 0
while digits(x) < 16:
    x = (x + 2 / x) / 2
    n += 1
print(f"  Heron x_n: n = {n}")
lo, hi = Fraction(1), Fraction(2)
n = 0
while digits(lo) < 16:
    mid = (lo + hi) / 2
    if mid * mid < 2:
        lo = mid
    else:
        hi = mid
    n += 1
print(f"  bisection lo_n: n = {n}")
