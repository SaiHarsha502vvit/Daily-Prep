# Lab 2: Proof or finite check?

> [Course Index](../README.md) | [Chapter 03](../03_Proof_Techniques.md) | [Chapter 04](../04_Induction_Variants.md) | [Next lab](LAB3_Relations_And_Functions.md)

| | |
| --- | --- |
| **Goal** | See with your own programs what a finite check shows, where it stops, and how induction closes the gap. |
| **Outcomes tested** | Counterexamples, evidence and proof, the √n lemma, base cases and step, strong induction, loop invariants |
| **Time** | 2.5 hours |
| **You need** | Python 3. Chapters 03 and 04. |
| **Files** | [`lab2/lab2_student.py`](lab2/lab2_student.py) (you edit this), [`lab2/check_lab2.py`](lab2/check_lab2.py) |
| **Graded by** | `python check_lab2.py`, which must end with `RESULT: ALL PASS` |
| **Verified on** | Python 3.13, Windows 11 |

## The situation

Somebody shows you the formula n² + n + 41 and says: "It always gives a prime number. I tested the first 40 values."

**Predict:** do you believe it? What would it take to change your mind, in one direction or the other?

## Step 1: Forty successes

Run all commands of this lab in the folder `labs/lab2`.

Write `first_counterexample` and `is_prime`. For `is_prime` use the lemma of Chapter 03: a composite n has a divisor d with 1 < d **≤** √n.

```powershell
python -c "from lab2_student import *; f = lambda n: is_prime(n*n + n + 41); print(first_counterexample(f, range(40))); print(first_counterexample(f, range(100))); print(40*40 + 40 + 41, 41*41)"
```

Expected output:

```text
None
40
1681 1681
```

All 40 values worked, and the next one fails. You could have seen it without a computer: for n = 40 the sum is 40 · (40 + 1) + 41 = 41 · 41.

**Now the trap in your own code.** If you write `d * d < n` instead of `d * d <= n`, the function calls 4, 9, 25 and 49 prime. Try it once, and look at what the grader says. Every test with a product of two *different* primes would still pass.

## Step 2: Say what a check has shown

Write `verdict`. The rules fit in three lines:

| What happened | Verdict | Why |
| --- | --- | --- |
| a counterexample was found | refuted | one failure is enough against "for all" |
| the domain is finite and every case was examined | proved | there are no other cases |
| anything else | evidence only | the unexamined cases may fail |

**Predict** the verdicts: (a) a truth table with all 8 rows; (b) 7 of the 8 rows; (c) one million natural numbers; (d) a domain with no elements and no checks.

```powershell
python -c "from lab2_student import *; print(verdict(8, 8, None), '|', verdict(8, 7, None), '|', verdict(None, 10**6, None), '|', verdict(0, 0, None))"
```

Expected output:

```text
proved | evidence only | evidence only | proved
```

## Step 3: How far does an induction reach?

A direct check proves P(n) for a few n: the **bases**. A step "P(n − back) ⇒ P(n)", proved for all n ≥ step_from, carries the truth further. `proved_numbers` calculates what you have really proved.

**Predict** the output of these four calls. The last one is the horse proof of Chapter 04: the step from one horse to two is broken, so it holds only from n = 3 on.

```powershell
python -c "from lab2_student import *; print(proved_numbers({1}, 1, 2, 8)); print(proved_numbers({0}, 2, 2, 9)); print(proved_numbers({12, 13, 14, 15}, 4, 16, 24)); print(proved_numbers({1}, 1, 3, 8))"
```

Expected output:

```text
[1, 2, 3, 4, 5, 6, 7, 8]
[0, 2, 4, 6, 8]
[12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24]
[1]
```

A step that reaches back two needs two bases. A single missing arrow stops the whole chain.

## Step 4: Programs that follow their proofs

Write `stamps`, `sum_trace` and `binary_search`.

- `stamps` is the induction proof turned into code: base cases become direct answers, the hypothesis becomes a recursive call.
- `sum_trace` records the invariant "total is the sum of the first i elements" **at every test** of the loop condition. For `[4, 1, 7]` that is `[(0, 0), (1, 4), (2, 5), (3, 12)]`: four tests for three elements, and the last pair is the result. For `[]` it is `[(0, 0)]`.

```powershell
python check_lab2.py
```

## Questions for your notes

1. The grader compares `is_prime` with a slow test for −5 to 1499. Is your function proved correct for all n?
2. `binary_search` is tested on arrays with up to 39 elements and all targets. What covers an array with a million elements?
3. Why does a test for `stamps(n)` with n up to 299 not prove the claim "every n ≥ 12 can be paid"?

<details>
<summary>Answers</summary>

1. No. The grader gives evidence for these numbers. The proof is the lemma in Chapter 03, plus the check that your loop really tries every d with d · d ≤ n.
2. The induction in Chapter 04: if the function is right for all shorter ranges, it is right for this range, because the target can only be in the half that is kept. The tests look for slips in your code, such as `hi = mid`.
3. The numbers from 300 on were not examined. The induction proof covers them: the step works for every k ≥ 15.

</details>

## How this lab was tested

`python ../verify_course.py labs` checks the empty starter (fails), the reference below (passes) and the wrong versions in `lab2/mutants/` (each fails). Among them: `d * d < n`, a `verdict` that calls a million cases a proof, a `first_counterexample` that overlooks 0, and a `sum_trace` that forgets the last test.

## Reference solution

<details>
<summary>Open it only after your own attempt</summary>

```python
# reference solution
def first_counterexample(predicate, numbers):
    for n in numbers:
        if not predicate(n):
            return n
    return None


def verdict(domain_size, checked, counterexample):
    if counterexample is not None:
        return "refuted"
    if domain_size is not None and checked >= domain_size:
        return "proved"
    return "evidence only"


def is_prime(n):
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True


def proved_numbers(bases, back, step_from, limit):
    proved = set()
    for n in range(min(bases, default=limit + 1), limit + 1):
        if n in bases or (n >= step_from and n - back in proved):
            proved.add(n)
    return sorted(proved)


def stamps(n):
    if n >= 16:
        a, b = stamps(n - 4)
        return (a + 1, b)
    for b in range(n // 5 + 1):
        if (n - 5 * b) % 4 == 0:
            return ((n - 5 * b) // 4, b)
    return None


def sum_trace(arr):
    i, total, trace = 0, 0, []
    while True:
        trace.append((i, total))
        if i >= len(arr):
            return trace
        total += arr[i]
        i += 1


def binary_search(arr, target):
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        value = arr[mid]
        if value == target:
            return mid
        if value < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
```

**Why `first_counterexample` uses `is not None` thinking.** The counterexample may be 0 or False, and both count as false in an `if`. That is why `verdict` compares with `None` and does not write `if counterexample:`.

**Why `stamps` ends.** Every call has an argument smaller by 4, and below 16 there is no call. For n ≥ 16 the recursive call gets n − 4 ≥ 12, where a solution exists by the hypothesis, so unpacking `a, b` cannot fail.

</details>
