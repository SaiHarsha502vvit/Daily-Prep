"""Lecture 3, section 8: ratio and root values for three series, and the checks behind the proofs (finite ranges)."""
import math
from fractions import Fraction

series = (
    ("1/n    (diverges)", lambda n: 1.0 / n),
    ("1/n^2  (converges)", lambda n: 1.0 / (n * n)),
    ("n/2^n  (converges)", lambda n: n * 2.0 ** -n),
)
print("A. Ratio a_(n+1)/a_n and root a_n^(1/n), measured in doubles")
for name, a in series:
    print(f"  {name}")
    print("    n      | ratio       | n-th root")
    for n in (10, 100, 1000):
        root = math.exp(math.log(a(n)) / n)
        print(f"    {n:>6} | {a(n + 1) / a(n):11.6f} | {root:.6f}")

print()
print("B. Finite checks behind the proofs")
ok = all(Fraction(n + 1, 2 * n) < Fraction(3, 4) for n in range(3, 201))
print(f"  (n+1)/(2n) < 3/4 for n = 3..200: {ok}")
a = lambda n: Fraction(n, 2 ** n)
ok = all(a(n) <= a(3) * Fraction(3, 4) ** (n - 3) for n in range(3, 201))
print(f"  a_n <= a_3 (3/4)^(n-3) for n = 3..200 (a_n = n/2^n): {ok}")
bad = [n for n in range(2, 20001) if n ** (1.0 / n) > 1 + 3 / math.sqrt(n) + 1e-12]
print(f"  n^(1/n) <= 1 + 3/sqrt(n) for n = 2..20000 (float check, tolerance 1e-12): {not bad}")
print(f"  n^(1/n) at n = 20000 is {20000 ** (1 / 20000):.6f}; the bound is {1 + 3 / math.sqrt(20000):.6f}")

b = [(2.0 if n % 2 == 0 else 1.0) * 2.0 ** -n for n in range(1, 41)]
print("  a_n = 2^-n times 2 (n even) or 1 (n odd): ratios a_(n+1)/a_n for n = 1..6:",
      ", ".join(f"{b[n] / b[n - 1]:g}" for n in range(1, 7)))
print("  roots a_n^(1/n) for n = 10, 11, 40:", ", ".join(f"{b[n - 1] ** (1 / n):.4f}" for n in (10, 11, 40)))
