"""Lecture 3, sections 7 and 9: the alternating harmonic series, a rearrangement of it, a greedy rearrangement, float order.

The reference value of the alternating sum is Decimal(2).ln() to 40 digits. The lecture does not prove what that value is;
it is used only as a measuring stick.
"""
import math
from decimal import Decimal, getcontext
from fractions import Fraction

getcontext().prec = 40
REF = Decimal(2).ln()


def dec(fr):
    return Decimal(fr.numerator) / Decimal(fr.denominator)


print("A. Alternating harmonic series S_n = 1 - 1/2 + 1/3 - ... (exact Fractions, n up to 2000)")
s = Fraction(0)
S = []
for k in range(1, 2001):
    s += Fraction((-1) ** (k + 1), k)
    S.append(s)  # S[n-1] is S_n
inc = all(S[2 * m + 1] > S[2 * m - 1] for m in range(1, 1000))  # S_(2m+2) > S_(2m)
dec_odd = all(S[2 * m] < S[2 * m - 2] for m in range(1, 1000))  # S_(2m+1) < S_(2m-1)
below = all(S[2 * m - 1] < S[2 * m] for m in range(1, 1000))  # S_(2m) < S_(2m+1)
bound = all(abs(REF - dec(S[n - 1])) <= Decimal(1) / (n + 1) for n in range(1, 2001))
print(f"  even sums increase: {inc}; odd sums decrease: {dec_odd}; S_(2m) < S_(2m+1): {below}")
print(f"  |S - S_n| <= 1/(n+1) for n = 1..2000: {bound}")
print("  n    | S_n          | |S - S_n|    | 1/(n+1)")
for n in (10, 100, 1000, 2000):
    print(f"  {n:>4} | {float(S[n - 1]):.10f} | {float(abs(REF - dec(S[n - 1]))):.6e} | {1 / (n + 1):.6e}")

print()
print("B. Rearrangement: after each positive term 1/(2k-1), take -1/(2(2k-1)) and -1/(4k)")
terms = []
for k in range(1, 6):
    terms += [Fraction(1, 2 * k - 1), -Fraction(1, 2 * (2 * k - 1)), -Fraction(1, 4 * k)]
print("  first 9 terms:", ", ".join(str(t) for t in terms[:9]))
ok = True
used = set()
t = Fraction(0)
rows = {}
for m in range(1, 1001):
    k = m
    for d in (2 * k - 1, 2 * (2 * k - 1), 4 * k):
        ok = ok and d not in used
        used.add(d)
    t += Fraction(1, 2 * k - 1) - Fraction(1, 2 * (2 * k - 1)) - Fraction(1, 4 * k)
    ok = ok and t == S[2 * m - 1] / 2
    if m in (10, 100, 1000):
        rows[m] = t
print(f"  T_(3m) == S_(2m)/2 exactly, and no denominator used twice, for m = 1..1000: {ok}")
print(f"  every denominator 1..2000 appears among these 3000 terms: {set(range(1, 2001)) <= used}")
print("  m    | T_(3m)       | S_(2m)       | S_(2m)/2")
for m, t in rows.items():
    print(f"  {m:>4} | {float(t):.10f} | {float(S[2 * m - 1]):.10f} | {float(S[2 * m - 1] / 2):.10f}")

print()
print("C. Greedy rearrangement towards the target 3/2 (exact Fractions, each term used at most once)")
target = Fraction(3, 2)
pos, neg = 0, 0
total = Fraction(0)
checkpoints = {10, 100, 1000, 3000}
print("  steps | positives used | negatives used | partial sum  | |sum - 3/2|")
for step in range(1, 3001):
    if total <= target:
        pos += 1
        total += Fraction(1, 2 * pos - 1)
    else:
        neg += 1
        total -= Fraction(1, 2 * neg)
    if step in checkpoints:
        print(f"  {step:>5} | {pos:>14} | {neg:>14} | {float(total):.10f} | {float(abs(total - target)):.3e}")

print()
print("D. Float order (doubles): the same finite sum, added in different orders")
print(f"  (1e16 + 1.0) + -1e16 = {(1e16 + 1.0) + -1e16}")
print(f"  (1e16 + -1e16) + 1.0 = {(1e16 + -1e16) + 1.0}")
terms = [1.0 / k for k in range(1, 1_000_001)]
fwd = 0.0
for x in terms:
    fwd += x
bwd = 0.0
for x in reversed(terms):
    bwd += x
print(f"  sum of 1/k, k = 1..10^6: forward {fwd:.15f}, backward {bwd:.15f}, math.fsum {math.fsum(terms):.15f}")
print(f"  forward == backward: {fwd == bwd}")
