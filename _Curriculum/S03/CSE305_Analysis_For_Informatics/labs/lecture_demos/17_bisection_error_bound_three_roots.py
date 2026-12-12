"""Lecture 4, section 7: the exact error bound of bisection, and which root it finds.

p(x) = x^3 - 6x^2 + 8x - 1. Signs: p(0) = -1, p(1) = 2, p(2) = -1, p(4) = -1, p(5) = 14.
So p has a root in each of (0,1), (1,2), (4,5); a cubic has at most three roots, so exactly one in each.
p has no rational root (a rational root of a monic integer polynomial is an integer dividing -1, and p(1) = 2, p(-1) = -16),
so no rational midpoint gives p = 0 and the bisection below never stops early.
All arithmetic is exact (Fraction). Reference roots come from 400 further bisection steps (error at most 2^-400).
"""
from fractions import Fraction as F


def p(x):
    return x ** 3 - 6 * x ** 2 + 8 * x - 1


def bisect(f, a, b, n):
    """n steps; invariant: f(lo) and f(hi) have opposite signs. Returns (lo, hi, midpoint)."""
    lo, hi = F(a), F(b)
    flo_neg = f(lo) < 0
    for _ in range(n):
        m = (lo + hi) / 2
        if (f(m) < 0) == flo_neg:
            lo = m
        else:
            hi = m
    return lo, hi, (lo + hi) / 2


iso = {"r1 in (0,1)": (F(0), F(1)), "r2 in (1,2)": (F(1), F(2)), "r3 in (4,5)": (F(4), F(5))}
ref = {k: sum(bisect(p, a, b, 400)[:2]) / 2 for k, (a, b) in iso.items()}   # reference roots


def which(lo, hi):
    return [k for k, (a, b) in iso.items() if a < lo and hi < b][0]


print("A. Which root? 20 steps from different brackets with p(a), p(b) of opposite sign")
print("  bracket   | p(a)  | p(b)  | root found    | final bracket width | midpoint | bound (b-a)/2^21 | measured error")
n = 20
for a, b in ((0, 1), (0, 5), (-1, 5), (1, 4)):
    assert (p(F(a)) < 0) != (p(F(b)) < 0)
    lo, hi, mid = bisect(p, a, b, n)
    k = which(lo, hi)
    err = abs(mid - ref[k])
    bound = (F(b) - F(a)) / 2 ** (n + 1)
    print(f"  [{str(a):>2},{str(b):>4}] | {int(p(F(a))):>5} | {int(p(F(b))):>5} | {k} | {float(hi - lo):.3e}           | {float(mid):.7f} | {float(bound):.3e}        | {float(err):.3e}")

print()
print("B. Bound versus measured error on [0, 1] (root r1), n = 0..60")
ok = True
for n in range(61):
    lo, hi, mid = bisect(p, 0, 1, n)
    ok &= abs(mid - ref["r1 in (0,1)"]) <= F(1, 2 ** (n + 1))
print("  |midpoint - r1| <= 1/2^(n+1) for every n = 0..60:", ok)
for n in (5, 40):
    lo, hi, mid = bisect(p, 0, 1, n)
    e = abs(mid - ref["r1 in (0,1)"])
    print(f"  n = {n:>2}: bound {float(F(1, 2 ** (n + 1))):.3e}, measured error {float(e):.3e}")

print()
print("C. A small |f(midpoint)| says little about the error, and a large one says little too (n = 20, root 1/3, bracket [0,1])")
r = F(1, 3)
_, _, mid = bisect(lambda x: x - r, 0, 1, 20)
print(f"  midpoint after 20 steps: {float(mid):.9f}, error {float(abs(mid - r)):.3e}, bound {float(F(1, 2 ** 21)):.3e}")
for name, f in (("f(x) = 10^6 (x - 1/3)", lambda x: 10 ** 6 * (x - r)), ("f(x) = (x - 1/3)^3", lambda x: (x - r) ** 3)):
    print(f"  {name:<24}: |f(midpoint)| = {float(abs(f(mid))):.3e}")
