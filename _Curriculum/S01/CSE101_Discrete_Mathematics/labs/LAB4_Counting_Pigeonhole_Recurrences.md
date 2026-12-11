# Lab 4: Counting, collisions and recurrences

> [Course Index](../README.md) | [Chapter 08](../08_Counting_Combinatorics.md) | [Chapter 09](../09_Pigeonhole_Principle.md) | [Chapter 10](../10_Recurrence_Relations.md) | [Next lab](LAB5_Graphs_And_Boolean_Functions.md)

| | |
| --- | --- |
| **Goal** | Turn counting arguments into code, and compare every formula with a complete list for small numbers. |
| **Outcomes tested** | Four counting formulas, three collision questions with constructions, exact probability, the monotone subsequence proof, work per level, running time and returned value |
| **Time** | 3 hours |
| **You need** | Python 3. Chapters 08 to 10. |
| **Files** | [`lab4/lab4_student.py`](lab4/lab4_student.py) (you edit this), [`lab4/check_lab4.py`](lab4/check_lab4.py) |
| **Graded by** | `python check_lab4.py`, which must end with `RESULT: ALL PASS` |
| **Verified on** | Python 3.13, Windows 11 |

## The situation

300 devices want an address, and there are 256. Your manager asks: "How many will collide, at least?" One colleague says 2, another 44, a third 45.

**Predict:** who is right?

All three, each for a different question ([Chapter 09](../09_Pigeonhole_Principle.md#one-english-question-three-mathematical-questions)). Try it small. Here are 5 devices on 3 addresses, in all essentially different ways:

| devices per address | fullest | arrive at a used address | share an address |
| --- | --- | --- | --- |
| 5, 0, 0 | 5 | 4 | 5 |
| 4, 1, 0 | 4 | 3 | 4 |
| 3, 2, 0 | 3 | 3 | 5 |
| 3, 1, 1 | 3 | 2 | **3** |
| 2, 2, 1 | **2** | **2** | 4 |
| smallest value | **2** | **2** | **3** |

The minimum of the last column is in another row than the minimum of the first. So your `construction` needs to know which of the three it should reach.

## Step 1: Counting

Run all commands of this lab in the folder `labs/lab4`.

Write `choose` and `count_choices`.

```powershell
python -c "from lab4_student import *; print([choose(5, k) for k in range(-1, 7)]); print([count_choices(3, 2, o, r) for o in (True, False) for r in (True, False)])"
```

Expected output:

```text
[0, 1, 5, 10, 10, 5, 1, 0]
[9, 6, 6, 3]
```

Check the second line by listing: from {a, b, c} choose 2. Lists with repetition 9, without 6; selections with repetition aa, ab, ac, bb, bc, cc: 6, without ab, ac, bc: 3.

**The edge case:** how many ways are there to choose 0 things from 0 kinds? One: take nothing. Formulas must give 1 there.

## Step 2: Collisions

Write `collision_minima`, `construction` and `shared_birthday`. What if there are fewer devices than addresses? **Predict** `collision_minima(3, 5)` and `collision_minima(0, 5)`.

```powershell
python -c "from lab4_student import *; print(collision_minima(300, 256), collision_minima(5, 3), collision_minima(3, 5), collision_minima(0, 5)); print([construction(5, 3, w) for w in range(3)]); print(shared_birthday(3, 4), float(shared_birthday(23, 365)))"
```

Expected output (the order inside your lists may differ):

```text
(2, 44, 45) (2, 2, 3) (1, 0, 0) (0, 0, 0)
[[2, 2, 1], [2, 2, 1], [3, 1, 1]]
5/8 0.5072972343239854
```

Check 5/8 by hand: three people, four days. All different: 4 · 3 · 2 = 24 of 64. So 1 − 24/64 = 40/64 = 5/8.

## Step 3: The proof as an algorithm

`monotone` must find an increasing or decreasing subsequence of length n + 1 in any n² + 1 different numbers. The proof tells you how: give every position the label "length of the longest increasing subsequence starting here". Either a label is large enough, or n + 1 positions have the same label, and they decrease.

```powershell
python -c "from lab4_student import *; print(monotone([3, 5, 1, 4, 2]), monotone([10, 1, 2, 3, 9]))"
```

Expected output (other correct answers are possible):

```text
[5, 4, 2] [1, 2, 3, 9]
```

## Step 4: Time is not value

Write `level_work` and `running_time_and_value`. For the second one, n can be 10¹⁸. **Predict:** roughly how many calls does the plain recursion make for n = 2²⁰, a number above one million?

```powershell
python -c "from lab4_student import *; print(level_work(1, 2, 1, 8), level_work(2, 2, 1, 8), level_work(4, 2, 1, 8)); print(running_time_and_value(2**20))"
```

Expected output:

```text
[8, 4, 2, 1] [8, 8, 8, 8] [8, 16, 32, 64]
(35421, 4154701)
```

35,421 calls, and a returned value of more than four million. The two numbers answer different questions. If you had read "+ n" as n units of work, you would have been wrong by a factor of more than 100.

```powershell
python check_lab4.py
```

## Questions for your notes

1. The grader compares `collision_minima` with every distribution of up to 9 devices on up to 5 addresses. What is missing for (300, 256)?
2. Your `monotone` passes for all 120 orders of 5 numbers. Is the theorem proved for n = 2? For n = 3?
3. Why must `shared_birthday` use fractions and not floating point numbers for this grader?

<details>
<summary>Answers</summary>

1. The proof in Chapter 09 for all m and k. Trying all distributions of 300 devices is not possible. The constructions can still be checked for 300 and 256, and the grader does it. A construction shows "not more than"; only the proof shows "not less than".
2. For n = 2 yes, if the numbers are different: only their order matters, and all 120 orders were tried. For n = 3 you would need all 10! = 3,628,800 orders of 10 numbers. That is possible on a computer. For n = 4 it is 17! ≈ 3.6 · 10¹⁴, and for all n only the proof helps.
3. It compares with an exact count. 24/64 can be stored exactly as a floating point number, 1/3 cannot.

</details>

## How this lab was tested

`python ../verify_course.py labs` checks the empty starter (fails), the reference below (passes) and the wrong versions in `lab4/mutants/` (each fails): ⌊m/k⌋ for ⌈m/k⌉, one construction for all three questions, n units of work for "+ n", and others.

## Reference solution

<details>
<summary>Open it only after your own attempt</summary>

```python
# reference solution
from fractions import Fraction


def choose(n, k):
    if k < 0 or k > n:
        return 0
    result = 1
    for i in range(1, k + 1):
        result = result * (n - k + i) // i
    return result


def count_choices(n, k, order, repetition):
    if order and repetition:
        return n ** k
    if order:
        result = 1
        for i in range(k):
            result *= max(0, n - i)
        return result
    if repetition:
        return choose(n + k - 1, k) if k > 0 else 1
    return choose(n, k)


def collision_minima(m, k):
    return (-(-m // k), max(0, m - k), m - k + 1 if m > k else 0)


def construction(m, k, which):
    if which == 2 and m > k:
        return [m - k + 1] + [1] * (k - 1)
    return [m // k + (1 if i < m % k else 0) for i in range(k)]


def shared_birthday(n, days):
    different = Fraction(1)
    for i in range(n):
        different *= Fraction(max(0, days - i), days)
    return 1 - different


def monotone(seq):
    size, n = len(seq), 1
    while (n + 1) * (n + 1) + 1 <= size:
        n += 1
    label, after = [1] * size, [None] * size
    for i in range(size - 1, -1, -1):
        for j in range(i + 1, size):
            if seq[j] > seq[i] and label[j] + 1 > label[i]:
                label[i], after[i] = label[j] + 1, j
    for i in range(size):
        if label[i] >= n + 1:
            run = []
            while i is not None:
                run.append(seq[i])
                i = after[i]
            return run
    boxes = {}
    for i in range(size):
        boxes.setdefault(label[i], []).append(seq[i])
    return max(boxes.values(), key=len)


def level_work(a, b, d, n):
    work, calls = [], 1
    while n > 1:
        work.append(calls * n ** d)
        calls, n = calls * a, n // b
    return work + [calls]


def running_time_and_value(n, known=None):
    known = {} if known is None else known
    if n <= 1:
        return (1, 1)
    if n not in known:
        calls1, value1 = running_time_and_value(n // 2, known)
        calls2, value2 = running_time_and_value(n // 4, known)
        known[n] = (1 + calls1 + calls2, value1 + value2 + n)
    return known[n]
```

**Why `choose` can divide at every step.** After step i the result is C(n − k + i, i), which is a whole number. If you divide first and multiply later, you lose remainders.

**Why the decreasing part works.** Two positions i < j with the same label cannot have seq[i] < seq[j]: then label[i] would be at least label[j] + 1. That is step 4 of the proof.

**Why few subproblems are enough.** ⌊⌊n/2⌋/2⌋ = ⌊n/4⌋, so all arguments are of the form ⌊n/2ⁱ⌋. For 10¹⁸ there are only about 60 of them.

</details>
