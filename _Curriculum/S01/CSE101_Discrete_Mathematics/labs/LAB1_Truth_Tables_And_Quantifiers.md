# Lab 1: Truth tables, entailment and quantifiers

> [Course Index](../README.md) | [Chapter 01](../01_Propositional_Logic.md) | [Chapter 02](../02_Predicate_Logic_Quantifiers.md) | [Next lab](LAB2_Proof_Or_Finite_Check.md)

| | |
| --- | --- |
| **Goal** | Write a small program that decides whether a conclusion follows from some assumptions, and shows you the situation in which it does not. |
| **Outcomes tested** | Truth tables, equivalence, contrapositive and converse, ∀ and ∃ with witnesses, empty domains, order of quantifiers |
| **Time** | 2 hours |
| **You need** | Python 3 and functions, lists, tuples. No packages. |
| **Files** | [`lab1/lab1_student.py`](lab1/lab1_student.py) (you edit this), [`lab1/check_lab1.py`](lab1/check_lab1.py) |
| **Graded by** | `python check_lab1.py`, which must end with `RESULT: ALL PASS` |
| **Verified on** | Python 3.13, Windows 11 |

## The situation

Your team has the rule "if a user is an admin, access is allowed". Two people argue:

- Ana: "Access was denied, so this user is not an admin."
- Ben: "Access was allowed, so this user is an admin."

**Predict before you go on:** who is right, if the rule is the only thing you know?

There are only four situations. Write them down and cross out those in which the rule is broken:

| admin | access | rule "admin → access" | Ana: "no access → not admin" | Ben: "access → admin" |
| --- | --- | --- | --- | --- |
| no | no | kept | true | true |
| no | yes | kept | true | **false** |
| yes | no | **broken, cross out** | | |
| yes | yes | kept | true | true |

Ana is right in every situation that is left. Ben is wrong in one: somebody who is not an admin got in for another reason. That situation is a **countermodel**.

"Does the conclusion hold in every situation in which all assumptions hold?" is called **entailment**. It is the main function of this lab, and everything else is a special case or a help for it.

## Step 1: Implication and the table

Write `implies` and `truth_table`. Then try them in the folder `labs/lab1`:

```powershell
python -c "from lab1_student import *; [print(r, v) for r, v in truth_table(lambda p, q: implies(p, q) and implies(not p, q), 2)]"
```

Expected output:

```text
(False, False) False
(False, True) True
(True, False) False
(True, True) True
```

**Check:** compare the last column with q. They agree in all 4 rows, so (P → Q) ∧ (¬P → Q) is equivalent to Q. In words: if Q follows from P and also from not P, then Q holds anyway.

## Step 2: Entailment

Write `classify`, `entails` and `equivalent`. **Predict first** what these four lines print:

```powershell
python -c "from lab1_student import *; rule = lambda adm, acc: implies(adm, acc); only = lambda adm, acc: implies(acc, adm); contra = lambda adm, acc: implies(not acc, not adm); conv = only; print(entails([rule], contra, 2)); print(entails([only], contra, 2)); print(entails([rule], conv, 2)); print(entails([rule, only], conv, 2))"
```

Expected output:

```text
(True, None)
(False, (True, False))
(False, (False, True))
(True, None)
```

Read the second line slowly. The assumption is "**only** admins get access". The countermodel is admin = True, access = False: an admin who was refused. So "this is the only way to get access" does not give you Ana's conclusion. What gives it is the rule itself.

## Step 3: Quantifiers

Write the last four functions. **Predict:** what should `for_all([], even)` return? And `exists([], even)`?

```powershell
python -c "from lab1_student import *; even = lambda x: x % 2 == 0; print(for_all([], even), exists([], even)); print(for_all([2, 4, 5, 7], even), exists([1, 3, 8], even)); le = lambda x, y: x <= y; print(forall_exists(range(3), range(3), le), exists_forall(range(3), range(3), le)); eq = lambda x, y: x == y; print(forall_exists(range(3), range(3), eq), exists_forall(range(3), range(3), eq))"
```

Expected output:

```text
(True, None) (False, None)
(False, 5) (True, 8)
True True
True False
```

## Step 4: Let the grader look for the case you forgot

```powershell
python check_lab1.py
```

It tries every function of two letters and every relation between small sets. If a check fails, it names one case. Work through that case by hand first, and then change the code.

## Is this a proof?

`entails` looks at all 2ⁿ rows. There are no others. So the answer `(True, None)` is a proof, if the program is correct. `for_all(range(1000), p)` is a proof for the numbers 0 to 999 and for no other number. [Lab 2](LAB2_Proof_Or_Finite_Check.md) is about this difference.

## Questions for your notes

1. Why does `entails([], f, n)` say whether f is a tautology?
2. Suppose the assumptions contradict each other. What does `entails` return, for every conclusion?
3. How many rows does `entails` look at for 30 letters? How long would that take at one million rows per second?

<details>
<summary>Answers</summary>

1. With no assumptions, every row satisfies "all assumptions". So the conclusion must hold in every row, and that is the definition of a tautology.
2. `(True, None)`. No row satisfies all assumptions, so there is no countermodel. From a contradiction everything follows. In practice: contradictory requirements "prove" any behaviour correct, so check that at least one situation satisfies them all.
3. 2³⁰ = 1,073,741,824 rows, about 18 minutes. With 40 letters it is 12.7 days. This growth is the reason for the laws of logic and for SAT solvers (Chapter 12).

</details>

## How this lab was tested

`python ../verify_course.py labs` checks that the empty starter fails, that the reference below passes, and that each file in `lab1/mutants/` fails. These are plausible wrong solutions, for example `implies` written as "p and q", or an entailment that returns the first broken row of an assumption.

## Reference solution

<details>
<summary>Open it only after your own attempt</summary>

```python
# reference solution
from itertools import product


def implies(p, q):
    return (not p) or q


def truth_table(f, n):
    return [(row, f(*row)) for row in product((False, True), repeat=n)]


def classify(f, n):
    values = [v for _, v in truth_table(f, n)]
    if all(values):
        return "tautology"
    return "contingency" if any(values) else "contradiction"


def entails(assumptions, conclusion, n):
    for row in product((False, True), repeat=n):
        if all(a(*row) for a in assumptions) and not conclusion(*row):
            return (False, row)
    return (True, None)


def equivalent(f, g, n):
    for row in product((False, True), repeat=n):
        if bool(f(*row)) != bool(g(*row)):
            return (False, row)
    return (True, None)


def for_all(domain, predicate):
    for x in domain:
        if not predicate(x):
            return (False, x)
    return (True, None)


def exists(domain, predicate):
    for x in domain:
        if predicate(x):
            return (True, x)
    return (False, None)


def forall_exists(xs, ys, related):
    return all(any(related(x, y) for y in ys) for x in xs)


def exists_forall(xs, ys, related):
    return any(all(related(x, y) for x in xs) for y in ys)
```

**Why it is correct.** `entails` returns `False` only together with a row that satisfies all assumptions and breaks the conclusion, so a `False` can be checked by hand. It returns `True` only after every row was tried. In `forall_exists` the search for y starts again for each x, so y may depend on x. In `exists_forall` one y is fixed first and must survive all x.

</details>
