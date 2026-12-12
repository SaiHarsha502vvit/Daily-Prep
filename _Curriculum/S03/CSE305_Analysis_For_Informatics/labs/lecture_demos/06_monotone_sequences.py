"""Lecture 2, section 6: Heron is decreasing and bounded below; (1 + 1/n)^n is increasing and below 3."""
from fractions import Fraction
from math import factorial, comb


def heron(x):
    return (x + 2 / x) / 2


print("A. Heron from x_0 = 2: x_n^2 - 2 >= 0 and x_{n+1} <= x_n, exactly")
x = Fraction(2)
terms = [x]
for _ in range(12):
    x = heron(x)
    terms.append(x)
print("  all x_n^2 - 2 >= 0 for n = 0..12:", all(t * t - 2 >= 0 for t in terms))
print("  all x_(n+1) <= x_n for n = 0..11:", all(terms[i + 1] <= terms[i] for i in range(12)))
ident = all(heron(t) ** 2 - 2 == (t * t - 2) ** 2 / (4 * t * t) for t in terms)
print("  identity x_(n+1)^2 - 2 = (x_n^2 - 2)^2 / (4 x_n^2) holds for n = 0..12:", ident)
print("  smallest term x_12 > 1:", terms[-1] > 1, "; digits of numerator of x_12:", len(str(terms[-1].numerator)))

print()
print("B. e_n = (1 + 1/n)^n, exact Fractions")
for n in [1, 2, 5, 10, 100, 1000]:
    e = (1 + Fraction(1, n)) ** n
    print(f"  n = {n:>4}: e_n = {float(e):.10f}")
vals = [(1 + Fraction(1, n)) ** n for n in range(1, 301)]
print("  e_n < e_(n+1) for n = 1..299:", all(vals[i] < vals[i + 1] for i in range(299)))
print("  all e_n < 3 for n = 1..300:", all(v < 3 for v in vals))

print()
print("C. The expansion used in the proof, for n = 10")
n = 10
lhs = (1 + Fraction(1, n)) ** n
rhs = sum(Fraction(comb(n, k), n ** k) for k in range(n + 1))
alt = Fraction(0)
for k in range(n + 1):
    prod = Fraction(1)
    for j in range(k):
        prod *= 1 - Fraction(j, n)
    alt += prod / factorial(k)
print("  binomial sum equals e_10:", lhs == rhs, "; sum of (1/k!) prod(1 - j/n) equals e_10:", lhs == alt)
print("  k! >= 2^(k-1) for k = 1..60:", all(factorial(k) >= 2 ** (k - 1) for k in range(1, 61)))
s = sum(Fraction(1, factorial(k)) for k in range(0, 40))
print(f"  sum of 1/k! for k = 0..39 = {float(s):.12f}  (< 3: {s < 3})")
