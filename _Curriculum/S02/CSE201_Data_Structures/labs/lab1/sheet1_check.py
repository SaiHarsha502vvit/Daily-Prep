"""Checks every number that Exercise Sheet 1 states by computing it.  Usage: python sheet1_check.py"""
import math
from shrink_threshold import cycle_cost


def ex1():
    n = 100
    a = sum(1 for _ in range(0, n, 3))                         # for (i = 0; i < n; i += 3)
    b = sum(1 for i in range(n) for _ in range(i, n))          # for i, for j = i .. n-1
    c, j = 0, 1
    while j < n:                                               # for (j = 1; j < n; j *= 2)
        c += 1
        j *= 2
    print("Ex1  n=100: step-3 loop %d, triangle loop %d, doubling loop %d" % (a, b, c))
    s = sum(1000 // i for i in range(1, 1001))
    print("Ex1d n=1000: sum of floor(n/i) = %d  (n ln n = %.0f, n H_n = %.0f)" % (s, 1000 * math.log(1000), 1000 * sum(1 / i for i in range(1, 1001))))


def ex2():
    f = lambda n: 5 * n * n - 20 * n + 100
    lower = all(f(n) >= 4 * n * n for n in range(0, 200001))
    upper = all(f(n) <= 6 * n * n for n in range(10, 200001))
    below10 = [n for n in range(1, 10) if f(n) > 6 * n * n]
    print("Ex2  4n^2 <= f(n) for all n in 0..200000: %s;  f(n) <= 6n^2 for n in 10..200000: %s;  fails for n<10: %s" % (lower, upper, below10))


def make(a, b, g):
    memo = {}
    def T(n):
        if n == 1:
            return 1
        if n not in memo:
            memo[n] = a * T(n // b) + g(n)
        return memo[n]
    return T


def ex3():
    print("Ex3  ratios T(n)/g(n) at the largest n shown")
    Ta = make(3, 3, lambda n: n)
    print("   (a) 3T(n/3)+n   n=3^12: T/(n log2 n) = %.4f   (1/log2(3) = %.4f)" % (Ta(3 ** 12) / (3 ** 12 * 12 * math.log2(3)), 1 / math.log2(3)))
    print("   (a) exact T(3^12) = %d, n log3 n + n = %d" % (Ta(3 ** 12), 3 ** 12 * 12 + 3 ** 12))
    Tb = make(8, 2, lambda n: n * n)
    print("   (b) 8T(n/2)+n^2 n=2^16: T/n^3 = %.4f   exact T(2^16) = %d, 2n^3 - n^2 = %d" % (Tb(2 ** 16) / 2 ** 48, Tb(2 ** 16), 2 * 2 ** 48 - 2 ** 32))
    Tc = make(2, 4, lambda n: math.isqrt(n))
    print("   (c) 2T(n/4)+sqrt(n) n=4^12: T/(sqrt(n) log4 n) = %.4f   exact T = %d, sqrt(n)(k+1) = %d" % (Tc(4 ** 12) / (2 ** 12 * 12), Tc(4 ** 12), 2 ** 12 * 13))


def ex4():
    worst_copy, worst_total = 0.0, 0.0
    for n in list(range(1, 3000)) + [10 ** 4, 10 ** 5, 10 ** 6]:
        cap, size, copies = 4, 0, 0
        for _ in range(n):
            if size == cap:
                copies += size
                cap *= 3
            size += 1
        worst_copy = max(worst_copy, copies / n)
        worst_total = max(worst_total, (n + copies) / n)
    print("Ex4  tripling from capacity 4, n = 1..2999, 10^4, 10^5, 10^6: max copies/n = %.4f (bound 1.5), max (n+copies)/n = %.4f (bound 2.5)" % (worst_copy, worst_total))


def ex5():
    t = 1 / 3
    print("Ex5  threshold t=1/3: simulated %.2f copies/op, predicted (t+1/2)/(2(1/2-t)) = %.2f" % (cycle_cost(t), (t + 0.5) / (2 * (0.5 - t))))


class Ring:
    def __init__(self, cap, head, size):
        self.cap, self.head, self.size = cap, head, size
        self.data = [None] * cap
        for i in range(size):
            self.data[(head + i) % cap] = "e%d" % i

    def slots(self):
        return [(self.head + i) % self.cap for i in range(self.size)]


def ex6():
    r = Ring(16, 13, 7)
    print("Ex6  cap 16, head 13, size 7: slots %s, next free slot %d" % (r.slots(), (r.head + r.size) % r.cap))
    r.head = (r.head - 1 + r.cap) % r.cap; r.size += 1
    r.head = (r.head - 1 + r.cap) % r.cap; r.size += 1
    r.head = (r.head - 1 + r.cap) % r.cap; r.size += 1
    r.head = (r.head - 1 + r.cap) % r.cap; r.size += 1
    print("     after four addFirst: head %d, size %d, slots %s, next free slot %d" % (r.head, r.size, r.slots(), (r.head + r.size) % r.cap))
    # resize of a full, wrapped buffer: cap 8, head 5, size 8 -> physical order vs logical order
    cap, head, size = 8, 5, 8
    physical = list(range(cap))                   # slot s holds the element whose logical index is (s - head) mod cap
    logical = [(head + i) % cap for i in range(size)]
    print("     full wrapped buffer cap 8 head 5: logical order lists slots %s; copying the physical order instead would give slots %s" % (logical, physical))


def ex7():
    n = 1000
    hops = sum(range(n))                           # enqueue k (0-based) walks k nodes
    print("Ex7  n=1000 enqueues on a head-only singly linked queue: %d hops (n(n-1)/2 = %d)" % (hops, n * (n - 1) // 2))


def ex8():
    in_, out, moves, order = [], [], 0, []
    def enq(x): in_.append(x)
    def deq():
        nonlocal moves
        if not out:
            while in_:
                out.append(in_.pop()); moves += 1
        return out.pop()
    for x in (1, 2, 3): enq(x)
    order += [deq(), deq()]
    for x in (4, 5): enq(x)
    order += [deq(), deq(), deq()]
    print("Ex8  dequeue order %s, total moves %d" % (order, moves))


def ex9():
    events, window = 10 ** 7, 10 ** 6
    drops = events - window
    print("Ex9a ArrayList-as-queue: %d drops x %d moves = %d moves (%.2e)" % (drops, window - 1, drops * (window - 1), drops * (window - 1)))
    n, hits = 10 ** 5, 10 ** 6
    print("Ex9b move-to-front, array: average shift %.1f per hit, %d hits = %.2e moves; sentinel list: 6 pointer writes per hit = %d" % ((n - 1) / 2, hits, hits * (n - 1) / 2, 6 * hits))


def ex10():
    flips = 0
    value = 0
    bits = [0] * 32
    for _ in range(1000):
        i = 0
        while bits[i] == 1:
            bits[i] = 0; flips += 1; i += 1
        bits[i] = 1; flips += 1
    print("Ex10 1000 increments of a binary counter from 0: %d bit flips (2n - popcount(n) = %d)" % (flips, 2 * 1000 - bin(1000).count("1")))


if __name__ == "__main__":
    for f in (ex1, ex2, ex3, ex4, ex5, ex6, ex7, ex8, ex9, ex10):
        f()
