"""Lecture 1, section 6: a finite double is a rational with a power-of-two denominator; there are gaps."""
import math
from fractions import Fraction

print("A. 0.1 + 0.2")
print("  0.1 + 0.2 =", 0.1 + 0.2)
print("  0.1 + 0.2 == 0.3:", 0.1 + 0.2 == 0.3)
print("  0.3 =", repr(0.3), "; next double after 0.3 =", math.nextafter(0.3, 1.0))
print("  0.1 + 0.2 == nextafter(0.3, 1):", 0.1 + 0.2 == math.nextafter(0.3, 1.0))

print()
print("B. What the double 0.1 really is")
for x in [0.1, 0.5]:
    fr = Fraction(x)
    pow2 = fr.denominator & (fr.denominator - 1) == 0
    print(f"  Fraction({x}) = {fr}   denominator is a power of 2: {pow2}")
print("  Fraction(0.1) + Fraction(0.2) == Fraction(0.3):", Fraction(0.1) + Fraction(0.2) == Fraction(0.3))
print("  exact error of the stored 0.1:", Fraction(0.1) - Fraction(1, 10))

print()
print("C. The set {x double : x*x < 2}, with the square computed exactly")
d = math.sqrt(2)
while Fraction(d) ** 2 >= 2:
    d = math.nextafter(d, 0.0)
while Fraction(math.nextafter(d, 2.0)) ** 2 < 2:
    d = math.nextafter(d, 2.0)
e = math.nextafter(d, 2.0)
print("  largest double with x*x < 2 :", repr(d))
print("  the next double             :", repr(e))
print("  d*d < 2 < e*e (exact):", Fraction(d) ** 2 < 2 < Fraction(e) ** 2)
print("  math.sqrt(2) == the next double:", math.sqrt(2) == e)
print("  so this set HAS a largest element, and it is not sqrt(2)")

print()
print("D. Bisection on doubles, starting from [1, 2], stops")
lo, hi, steps = 1.0, 2.0, 0
while True:
    mid = (lo + hi) / 2
    if mid <= lo or mid >= hi:
        break
    steps += 1
    if Fraction(mid) ** 2 < 2:
        lo = mid
    else:
        hi = mid
print("  steps until the midpoint equals lo or hi:", steps)
print("  final lo, hi:", repr(lo), repr(hi), "  hi - lo =", repr(hi - lo))
