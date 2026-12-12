"""Lecture 1, section 3: S = {q in Q : q > 0 and q*q < 2} has no least upper bound in Q.

One map f(x) = (2x + 2)/(x + 2) does both jobs:
  if x*x < 2 then f(x) is bigger than x and still in S;
  if x*x > 2 then f(x) is smaller than x and still an upper bound.
"""
from fractions import Fraction


def f(x):
    return (2 * x + 2) / (x + 2)


s, u = Fraction(1), Fraction(2)
print("k | s_k (in S)  | u_k (upper bound) | u_k - s_k")
for k in range(6):
    print(f"{k} | {str(s):>11} | {str(u):>17} | {float(u - s):.6f}")
    s2, u2 = f(s), f(u)
    assert s < s2 and s2 * s2 < 2                 # moved up, still in S
    assert u2 < u and u2 * u2 > 2                 # moved down, still above S
    assert s2 * s2 - 2 == 2 * (s * s - 2) / (s + 2) ** 2     # the identity used in the proof
    assert u2 * u2 - 2 == 2 * (u * u - 2) / (u + 2) ** 2
    assert u - u2 == (u * u - 2) / (u + 2)
    s, u = s2, u2

# 40 more steps: the claims keep holding.
for _ in range(40):
    s2, u2 = f(s), f(u)
    assert s < s2 and s2 * s2 < 2 and u2 < u and u2 * u2 > 2
    s, u = s2, u2
print("after 46 steps the gap u - s is", f"{float(u - s):.3e}", "and every assertion held")
