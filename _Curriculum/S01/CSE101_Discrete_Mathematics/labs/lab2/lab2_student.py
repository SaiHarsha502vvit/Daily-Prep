"""Lab 2: proof or finite check? Replace every 'raise NotImplementedError'."""


def first_counterexample(predicate, numbers):
    """The first n in numbers for which predicate(n) is false, or None."""
    raise NotImplementedError


def verdict(domain_size, checked, counterexample):
    """What does a check of a claim 'for all x in the domain' show?

    domain_size: the number of cases the claim speaks about, or None if there are infinitely many
    checked: the number of different cases that were examined
    counterexample: a case in which the claim fails, or None
    Return 'refuted', 'proved' or 'evidence only'.
    """
    raise NotImplementedError


def is_prime(n):
    """Trial division as in Chapter 03. Use as few divisions as the lemma allows. Works for every integer n."""
    raise NotImplementedError


def proved_numbers(bases, back, step_from, limit):
    """Which numbers does an induction reach?

    bases: the set of n for which P(n) was proved directly
    back: the step proves P(n) from P(n - back)
    step_from: the step was proved for n >= step_from only
    Return the sorted list of all n <= limit for which P(n) is proved.
    """
    raise NotImplementedError


def stamps(n):
    """(a, b) with 4a + 5b = n and a, b >= 0, built the way the proof in Chapter 04 builds it; None if there is none.

    For n >= 16: use the solution for n - 4 and add one 4-cent stamp. Handle the smaller n directly.
    """
    raise NotImplementedError


def sum_trace(arr):
    """Run the summing loop of Chapter 04. Return the list of (i, total) at every test of the loop condition."""
    raise NotImplementedError


def binary_search(arr, target):
    """An index i with arr[i] == target, or -1. arr is sorted. The loop may run at most floor(log2(len)) + 1 times.

    The grader passes an array that has only len(arr) and arr[i]. It allows two looks arr[i] in each round of the loop.
    """
    raise NotImplementedError
