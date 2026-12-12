"""Lecture 3, sections 3, 5 and 6: geometric partial sums, the 1/n^2 bound, a limit comparison, condensation blocks.

Everything here is a finite check. The proofs in the lecture cover every n and every k.
"""
import math
from fractions import Fraction

print("A. Geometric series sum_{k=0}^{n} r^k, exact Fractions: S_n = (1 - r^(n+1))/(1 - r), error = r^(n+1)/(1 - r)")
ok = True
for r in (Fraction(1, 2), Fraction(-1, 3), Fraction(9, 10)):
    s = Fraction(0)
    for n in range(0, 201):
        s += r ** n
        ok = ok and s == (1 - r ** (n + 1)) / (1 - r) and (1 / (1 - r) - s) == r ** (n + 1) / (1 - r)
print(f"  both identities hold exactly for r = 1/2, -1/3, 9/10 and n = 0..200: {ok}")
print("  r     | n  | S_n (float)  | 1/(1-r)      | error r^(n+1)/(1-r)")
for r in (Fraction(1, 2), Fraction(-1, 3), Fraction(9, 10)):
    for n in (5, 50):
        s = sum(r ** k for k in range(n + 1))
        print(f"  {str(r):>5} | {n:>2} | {float(s):12.9f} | {float(1 / (1 - r)):12.9f} | {float(r ** (n + 1) / (1 - r)):.3e}")

print()
print("B. sum 1/k^2: S_n <= 2 - 1/n (exact for n = 1..2000), then measured values")
s = Fraction(0)
ok = True
for n in range(1, 2001):
    s += Fraction(1, n * n)
    ok = ok and s <= 2 - Fraction(1, n)
print(f"  S_n <= 2 - 1/n for n = 1..2000: {ok}")
big = math.fsum(1.0 / (k * k) for k in range(1, 1_000_001))
print(f"  measured S_(10^6) = {big:.9f}")
print("  n      | S_n (measured) | guaranteed bound 2 - 1/n | measured S_(10^6) - S_n | guaranteed tail bound 1/n")
for n in (10, 100, 1000, 10000):
    sn = math.fsum(1.0 / (k * k) for k in range(1, n + 1))
    print(f"  {n:>6} | {sn:14.9f} | {2 - 1 / n:24.9f} | {big - sn:23.3e} | {1 / n:.3e}")

print()
print("C. Limit comparison: a_n = (n+1)/n^3 against b_n = 1/n^2")
print("  n      | a_n / b_n    (equals 1 + 1/n)")
for n in (10, 100, 10000):
    print(f"  {n:>6} | {((n + 1) / n ** 3) / (1 / n ** 2):.6f}")
ok = True
for n in range(1, 2001):
    ok = ok and Fraction(n + 1, n ** 3) <= Fraction(2, n * n)
print(f"  a_n <= 2/n^2 for n = 1..2000 (exact): {ok}")

print()
print("D. Condensation blocks, exact. T_k = sum_{j=0}^{k} 2^j a(2^j); claims S_n <= T_k for n < 2^(k+1), S_(2^k) >= T_k/2")
for name, a in (("1/n   ", lambda n: Fraction(1, n)), ("1/n^2 ", lambda n: Fraction(1, n * n))):
    s = Fraction(0)
    ok = True
    row = []
    n = 0
    for k in range(0, 13):
        t = sum(2 ** j * a(2 ** j) for j in range(k + 1))
        while n < 2 ** (k + 1) - 1:
            n += 1
            s += a(n)
            ok = ok and s <= t
            if n == 2 ** k:
                ok = ok and s >= t / 2
                row.append((k, t, s))
    print(f"  a_n = {name}: both claims hold for k = 0..12: {ok}")
    for k, t, s2 in row:
        if k in (4, 8, 12):
            print(f"    k = {k:>2}: T_k = {float(t):.6f}, S_(2^k) = {float(s2):.6f}")

print()
print("E. a_n = 1/(n*sqrt(n)) (the power 3/2): T_k = sum_{j<=k} (1/sqrt 2)^j, doubles, k = 0..16")
r = 1 / math.sqrt(2)
ok = True
s = 0.0
n = 0
for k in range(0, 17):
    t = sum(r ** j for j in range(k + 1))
    while n < 2 ** (k + 1) - 1:
        n += 1
        s += 1 / (n * math.sqrt(n))
        ok = ok and s <= t + 1e-9
        if n == 2 ** k:
            ok = ok and s >= t / 2 - 1e-9
print(f"  S_n <= T_k and S_(2^k) >= T_k/2 hold for k = 0..16 (float tolerance 1e-9): {ok}")
print(f"  guaranteed: T_k < 1/(1 - 1/sqrt 2) = {1 / (1 - r):.6f}; measured S_(2^17 - 1) = {s:.6f}")
