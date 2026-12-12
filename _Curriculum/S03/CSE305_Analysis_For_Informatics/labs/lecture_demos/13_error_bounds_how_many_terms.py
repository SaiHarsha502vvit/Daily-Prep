"""Lecture 3, sections 7 and 10: how many terms guarantee an error below 10^-6, and a stopping rule that fails.

Reference for the alternating harmonic sum: Decimal(2).ln() to 30 digits (a measuring stick, not proved in the lecture).
"""
import math
from decimal import Decimal, getcontext
from fractions import Fraction

TOL = Fraction(1, 10 ** 6)

print("A. Geometric series sum_{k>=0} r^k = 1/(1-r); S_n has the terms k = 0..n; exact error = r^(n+1)/(1-r)")
print("  r      | least n with error < 1e-6 (exact) | error at n-1  | error at n    | first n with term r^n < 1e-6 | error there")
for r in (Fraction(1, 2), Fraction(9, 10), Fraction(99, 100)):
    n = 0
    while r ** (n + 1) / (1 - r) >= TOL:
        n += 1
    m = 0
    while r ** m >= TOL:
        m += 1
    print(f"  {str(r):>6} | {n:>33} | {float(r ** n / (1 - r)):.3e} | {float(r ** (n + 1) / (1 - r)):.3e} | {m:>28} | {float(r ** (m + 1) / (1 - r)):.3e}")

print()
print("B. Alternating harmonic series: |S - S_n| <= 1/(n+1), which is below 1e-6 once n + 1 > 10^6")
getcontext().prec = 30
ref = Decimal(2).ln()
s = Decimal(0)
first = None
last_bad = 0
errs = {}
for k in range(1, 1_000_001):
    s += Decimal((-1) ** (k + 1)) / Decimal(k)
    e = abs(ref - s)
    if e >= Decimal("1e-6"):
        last_bad = k
    if first is None and e < Decimal("1e-6"):
        first = k
    if k in (499999, 500000, 1000000):
        errs[k] = e
print(f"  guaranteed n = 1000000; measured error at n = 1000000: {float(errs[1000000]):.3e}")
print(f"  measured: first n with error < 1e-6 is {first}; last n up to 1000000 with error >= 1e-6 is {last_bad}")
print(f"  measured error at n = 499999: {float(errs[499999]):.9e}; at n = 500000: {float(errs[500000]):.9e}")

print()
print("C. A stopping rule 'stop at the first n whose last added term is below 1e-6' on the harmonic series")
n = 1
while 1.0 / n >= 1e-6:
    n += 1
h_stop = math.fsum(1.0 / k for k in range(1, n + 1))
h_more = math.fsum(1.0 / k for k in range(1, 10 ** 7 + 1))
print(f"  the rule stops at n = {n}; H(n) = {h_stop:.6f}")
print(f"  measured H(10^7) = {h_more:.6f}, which is {h_more - h_stop:.6f} larger")
