"""Lecture 1, section 1: bisection on exact rationals never lands on sqrt(2)."""
from fractions import Fraction
from math import isqrt


def bisect(steps):
    lo, hi = Fraction(1), Fraction(2)          # 1*1 < 2 < 2*2
    rows = []
    for k in range(1, steps + 1):
        mid = (lo + hi) / 2
        gap = mid * mid - 2
        assert gap != 0, "a rational square equal to 2 (impossible)"
        if gap < 0:
            lo = mid
        else:
            hi = mid
        rows.append((k, mid, gap, hi - lo))
    return lo, hi, rows


lo, hi, rows = bisect(8)
print("step | midpoint | midpoint^2 - 2 | width of [lo, hi]")
for k, mid, gap, width in rows:
    print(f"{k:4d} | {str(mid):>9} | {str(gap):>14} | {width}")

lo, hi, _ = bisect(2000)
print()
print("after 2000 steps: no midpoint squared was 2")
print("width == 1/2**2000:", hi - lo == Fraction(1, 2**2000))
print("digits in the denominator of lo:", len(str(lo.denominator)))

# Evidence, not proof: look for p/q with p*p == 2*q*q.
hits = [q for q in range(1, 200001) if isqrt(2 * q * q) ** 2 == 2 * q * q]
print("denominators q up to 200000 with 2*q*q a perfect square:", len(hits))
