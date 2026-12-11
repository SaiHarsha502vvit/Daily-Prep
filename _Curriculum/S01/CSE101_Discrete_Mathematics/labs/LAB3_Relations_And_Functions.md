# Lab 3: Relations, comparators and functions

> [Course Index](../README.md) | [Chapter 06](../06_Relations_Properties.md) | [Chapter 07](../07_Functions_Properties.md) | [Next lab](LAB4_Counting_Pigeonhole_Recurrences.md)

| | |
| --- | --- |
| **Goal** | Build a checker that finds the exact pair or triple that breaks a relation, an `equals` or a comparator. |
| **Outcomes tested** | The four properties with counterexamples, transitive closure, equivalence classes, comparator contract, injective, surjective, inverse, composition, preimage |
| **Time** | 3 hours |
| **You need** | Python 3 with sets and dicts. Java 8 or later for the demonstration (optional). |
| **Files** | [`lab3/lab3_student.py`](lab3/lab3_student.py) (you edit this), [`lab3/check_lab3.py`](lab3/check_lab3.py), [`lab3/NearIntDemo.java`](lab3/NearIntDemo.java) |
| **Graded by** | `python check_lab3.py`, which must end with `RESULT: ALL PASS` |
| **Verified on** | Python 3.13 and Java 1.8.0, Windows 11 |

## The situation

A class `NearInt` calls two numbers equal if they differ by at most 1. Somebody puts 1, 2 and 3 into a `HashSet`.

**Predict:** how many elements does the set have afterwards? Does the order of insertion matter?

```powershell
javac -encoding UTF-8 NearIntDemo.java; java NearIntDemo
```

Expected output:

```text
inserted 1, 2, 3: size 2 [1, 3]
inserted 2, 1, 3: size 1 [2]
broken, login first:  [fix login]
broken, icon first:   [fix login, new icon]
by priority:          [fix login, new icon]
with tie-break:       [fix login, fix payment, new icon]
subtracting salaries: -2147483648  Integer.compare: 1
```

Look at the first two lines. The same numbers give a set of size 2 or of size 1. Nothing crashed. The reason is one missing triple: 1 ~ 2 and 2 ~ 3, but not 1 ~ 3. Your program will find such triples.

The other lines belong to Step 3. Delete the `.class` files when you are done.

## Step 1: Find the violation

Run all commands of this lab in the folder `labs/lab3`.

Write `violation`. It returns the *reason* for a "no". Use the definitions literally:

| Property | Says | So a violation is |
| --- | --- | --- |
| reflexive | every a has (a, a) | an a without (a, a) |
| symmetric | (a, b) ⇒ (b, a) | a pair whose mirror is missing |
| antisymmetric | (a, b) and (b, a) ⇒ a = b | two different elements related both ways |
| transitive | (a, b) and (b, c) ⇒ (a, c) | two steps without the shortcut |

```powershell
python -c "from lab3_student import *; near = {(a, b) for a in (1,2,3) for b in (1,2,3) if abs(a-b) <= 1}; print([violation(near, {1,2,3}, p) for p in ('reflexive', 'symmetric', 'transitive')]); print([violation(set(), {1}, p) for p in ('reflexive', 'symmetric', 'transitive')])"
```

Expected output (your triple may be (3, 2, 1) instead):

```text
[None, None, (1, 2, 3)]
[(1,), None, None]
```

The empty relation is symmetric and transitive, because there is no pair that could break the rule. It is not reflexive on {1}.

## Step 2: Closure and classes

Write `transitive_closure` and `classes`. **Predict** the closure of {(1, 2), (2, 3), (3, 1)} before you run it. How many pairs?

```powershell
python -c "from lab3_student import *; print(len(transitive_closure({(1,2),(2,3),(3,1)}))); same = {(a, b) for a in range(1, 8) for b in range(1, 8) if a % 3 == b % 3}; print(sorted(map(sorted, classes(same, set(range(1, 8))))))"
```

Expected output:

```text
9
[[1, 4, 7], [2, 5], [3, 6]]
```

One round of adding shortcuts is not enough for long chains. Repeat until nothing is new.

## Step 3: Test a comparator

Write `comparator_violation`. Then use it on the broken comparator of Chapter 06:

```powershell
python -c "from lab3_student import *; rank = {'HIGH': 2, 'MEDIUM': 1, 'LOW': 0}; broken = lambda x, y: -1 if rank[x] > rank[y] else 0; fixed = lambda x, y: rank[y] - rank[x]; print(comparator_violation(broken, list(rank))); print(comparator_violation(fixed, list(rank)))"
```

Expected output (another valid example is fine, such as `('tie', 'MEDIUM', 'HIGH', 'MEDIUM')`):

```text
('sign', 'HIGH', 'MEDIUM')
None
```

Now compare with the Java output above. With `broken`, the second element disappears or not, depending on the order. With `byPriority`, "fix payment" disappears *although the comparator keeps its contract*: both tasks have the same priority, and a `TreeSet` takes a tie for "the same element". Only `withTieBreak` keeps all three. So "passes this checker" means "good for sorting", not "good for every TreeSet".

(`fixed` subtracts small numbers, which is safe here. The last Java line shows what subtraction does with large ones.)

## Step 4: Functions

Write the remaining five functions and run the grader.

```powershell
python check_lab3.py
```

**Predict:** `inverse({1: 'a', 2: 'b'}, {'a', 'b', 'c'})`. The function is injective. Is there an inverse?

## Questions for your notes

1. The grader looks at all 512 relations on {1, 2, 3}. Why 512?
2. Is it a proof that your `violation` is correct for relations on 10 elements?
3. Why does `preimage` always return something, while `inverse` may return None?

<details>
<summary>Answers</summary>

1. There are 3 · 3 = 9 pairs, and each is in the relation or not: 2⁹ = 512.
2. No. It is a complete check for 3 elements. For 10 elements you need an argument: your code runs through all pairs or triples and tests the definition. Transitivity speaks about three elements at a time, so it is good that the test domain has at least three.
3. The preimage is a *set* of inputs. It may be empty or have several members. The inverse function must give exactly one input for every output, and that works only for bijections. So the answer to the prediction is None: 'c' has no input.

</details>

## How this lab was tested

`python ../verify_course.py labs` checks the empty starter (fails), the reference below (passes) and the wrong versions in `lab3/mutants/` (each fails): a closure with only one round, "antisymmetric" understood as "not symmetric", an inverse that forgets the unreached outputs, and others. The Java program was compiled and run on Java 1.8.0.

## Reference solution

<details>
<summary>Open it only after your own attempt</summary>

```python
# reference solution
def violation(relation, domain, prop):
    if prop == "reflexive":
        for a in domain:
            if (a, a) not in relation:
                return (a,)
    for a, b in relation:
        if prop == "symmetric" and (b, a) not in relation:
            return (a, b)
        if prop == "antisymmetric" and a != b and (b, a) in relation:
            return (a, b)
        if prop == "transitive":
            for c, d in relation:
                if b == c and (a, d) not in relation:
                    return (a, b, d)
    return None


def transitive_closure(relation):
    closure = set(relation)
    while True:
        new = {(a, d) for a, b in closure for c, d in closure if b == c} - closure
        if not new:
            return closure
        closure |= new


def classes(relation, domain):
    for prop in ("reflexive", "symmetric", "transitive"):
        bad = violation(relation, domain, prop)
        if bad is not None:
            raise ValueError("not %s: %r" % (prop, bad))
    return {frozenset(x for x in domain if (x, a) in relation) for a in domain}


def comparator_violation(cmp, items):
    def sign(x):
        return (x > 0) - (x < 0)
    for a in items:
        for b in items:
            if sign(cmp(a, b)) != -sign(cmp(b, a)):
                return ("sign", a, b)
    for a in items:
        for b in items:
            for c in items:
                if cmp(a, b) > 0 and cmp(b, c) > 0 and not cmp(a, c) > 0:
                    return ("transitive", a, b, c)
                if cmp(a, b) == 0 and sign(cmp(a, c)) != sign(cmp(b, c)):
                    return ("tie", a, b, c)
    return None


def is_injective(f):
    return len(set(f.values())) == len(f)


def is_surjective(f, codomain):
    return set(f.values()) == set(codomain)


def inverse(f, codomain):
    if not (is_injective(f) and is_surjective(f, codomain)):
        return None
    return {b: a for a, b in f.items()}


def compose(g, f):
    return {x: g[f[x]] for x in f}


def preimage(f, outputs):
    return {x for x in f if f[x] in outputs}
```

**Why the closure is the *smallest* one.** Every pair we add is forced: any transitive relation that contains (a, b) and (b, d) must contain (a, d). So we never add a pair that some transitive relation around R could avoid. When nothing is new, the result is transitive. The loop ends, because there are only finitely many pairs.

**Why the sign check alone finds a == b cases.** For a = b it says sign(x) = −sign(x), so cmp(a, a) must be 0.

</details>
