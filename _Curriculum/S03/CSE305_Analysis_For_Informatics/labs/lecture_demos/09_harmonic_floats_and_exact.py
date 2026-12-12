"""Lecture 3, sections 1 and 4: the harmonic sum in single precision, in exact Fractions, and in doubles.

Single precision is emulated by rounding every sum to a 32-bit float with struct (round to nearest even).
The sum of a float32 and a float32 fits exactly in a double here, so this equals a correctly rounded float32 add.
"""
import math
import struct
from decimal import Decimal, getcontext
from fractions import Fraction


def f32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


getcontext().prec = 40
LIMIT = 4_000_000
s32 = 0.0
exact = Decimal(0)
first_stall = None
at = {}
for k in range(1, LIMIT + 1):
    new = f32(s32 + f32(1.0 / k))
    if first_stall is None and new == s32:
        first_stall = k
        stall_sum = s32
    s32 = new
    exact += Decimal(1) / Decimal(k)
    if k in (1000, 100000, 1000000, 2097152, LIMIT):
        at[k] = (s32, exact)

print("A. sum of 1/k in single precision (float32, emulated) against a 40-digit Decimal sum")
print("        k | float32 sum | Decimal sum (6 places)")
for k, (a, b) in at.items():
    print(f"  {k:>7} | {a:11.6f} | {float(b):.6f}")
print(f"  first k with fl(s + 1/k) == s: {first_stall}, where s = {stall_sum:.6f}")
print(f"  float32 sum at k = 4000000 equals that s: {at[LIMIT][0] == stall_sum}")
bits = struct.unpack("I", struct.pack("f", stall_sum))[0]
print(f"  bit pattern of s: {bits:#010x}, last bit {bits & 1} ({'even' if bits % 2 == 0 else 'odd'})")

print()
print("B. Exact Fractions: H(2^k) >= 1 + k/2, and the block sums H(2^k) - H(2^(k-1))")
h = Fraction(1)
prev = Fraction(1)
ok = True
min_block = None
print("   k | 1 + k/2 | H(2^k) as decimal | block sum >= 1/2")
print("   0 |  1.0    | 1.000000          |")
n = 1
for k in range(1, 15):
    while n < 2 ** k:
        n += 1
        h += Fraction(1, n)
    block = h - prev
    prev = h
    ok = ok and h >= 1 + Fraction(k, 2) and block >= Fraction(1, 2)
    min_block = block if min_block is None else min(min_block, block)
    if k in (1, 2, 3, 5, 8, 11, 14):
        print(f"  {k:>2} | {1 + k / 2:7.1f} | {float(h):17.6f} | {block >= Fraction(1, 2)}")
print(f"  both inequalities hold for k = 1..14 (exact): {ok}; smallest block sum {float(min_block):.6f}")

print()
print("C. Doubles: H(n) against math.log(n), n = 10^j (measured; nothing about the logarithm is proved here)")
print("  n         | H(n)      | ln n      | H(n) - ln n")
for j in range(1, 7):
    n = 10 ** j
    hn = math.fsum(1.0 / k for k in range(1, n + 1))
    print(f"  10^{j}      | {hn:9.6f} | {math.log(n):9.6f} | {hn - math.log(n):.6f}")

print()
print("D. How many terms to reach m: guaranteed by H(2^k) >= 1 + k/2, and measured")
print("   m | guaranteed n = 2^(2m-2) | measured least n with H(n) >= m")
targets = [2, 3, 4, 5, 6, 8, 10]
found = {}
s = 0.0
k = 0
for m in targets:
    while s < m:
        k += 1
        s += 1.0 / k
    found[m] = k
for m in targets:
    print(f"  {m:>2} | {2 ** (2 * m - 2):>23} | {found[m]:>10}")
