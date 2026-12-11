"""Lab 4: counting, pigeonhole, recurrences. Replace every 'raise NotImplementedError'. Do not import itertools or math.comb:
the point is to build the counts yourself.
"""
from fractions import Fraction


def choose(n, k):
    """C(n, k) with Pascal's identity or the product formula, in whole numbers. 0 if k < 0 or k > n."""
    raise NotImplementedError


def count_choices(n, k, order, repetition):
    """How many ways to choose k things out of n kinds? order and repetition are Booleans. n, k >= 0."""
    raise NotImplementedError


def collision_minima(m, k):
    """m devices on k >= 1 addresses, m >= 0. The smallest possible value of each of these, over all distributions:

    (devices on the fullest address, devices that arrive at a used address, devices that share their address)
    """
    raise NotImplementedError


def construction(m, k, which):
    """A list of k numbers (devices per address, sum m) that reaches the minimum number 'which' (0, 1 or 2) of collision_minima."""
    raise NotImplementedError


def shared_birthday(n, days):
    """The exact probability, as a Fraction, that at least two of n people share one of the equally likely days."""
    raise NotImplementedError


def monotone(seq):
    """seq holds n*n + 1 or more different numbers, n >= 1. Return a list: an increasing or a decreasing subsequence
    with at least n + 1 members. Follow the proof in Chapter 09: give every position a label."""
    raise NotImplementedError


def level_work(a, b, d, n):
    """T(n) = a*T(n/b) + n**d with T(1) = 1, n a power of b. The list of the total work on level 0, 1, ..., log_b(n)."""
    raise NotImplementedError


def running_time_and_value(n):
    """For   def h(n): return 1 if n <= 1 else h(n // 2) + h(n // 4) + n
    return (number of calls of h, value h(n)). n may be as large as 10**18, so do not repeat subproblems."""
    raise NotImplementedError
