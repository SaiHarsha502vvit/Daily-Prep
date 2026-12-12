"""Lecture 4, section 4: D(x) = 1 for rational x and 0 otherwise, and h(x) = x * D(x).

Numbers of the form p + q*sqrt(2) with p, q rational are stored as pairs (p, q), exactly.
For q != 0 such a number is irrational (it equals a rational r only if sqrt(2) = (r - p)/q is rational, against Fact 1 of lecture 1).
So D(p + q sqrt 2) = 1 exactly when q = 0.
"""
from fractions import Fraction as F


def D(x):
    return 1 if x[1] == 0 else 0


def h(x):
    return x[0] * D(x)          # when D = 1 the number is (p, 0), and x * D = p


def show(x):
    p, q = x
    return f"{p}" if q == 0 else f"{p} + {q}*sqrt2"


for a in (F(1),):
    print(f"Around a = {a}: D(a) = {D((a, F(0)))}, h(a) = {h((a, F(0)))}")
    print("  n | rational path a + 1/n | D | h        | irrational path a + sqrt2/n | D | h")
    for n in (10, 1000):
        r, s = (a + F(1, n), F(0)), (a, F(1, n))
        print(f"  {n:>4} | {show(r):>21} | {D(r)} | {float(h(r)):.6f} | {show(s):>27} | {D(s)} | {float(h(s)):.6f}")
    print()
