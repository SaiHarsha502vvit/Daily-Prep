# Homework 3: Sets, relations, functions

> [Course Index](../README.md) | [Chapter 05](../05_Sets_Operations.md) | [Chapter 06](../06_Relations_Properties.md) | [Chapter 07](../07_Functions_Properties.md) | [Next sheet](SHEET4_Counting_Pigeonhole_Recurrences.md)

| | |
| --- | --- |
| **Points** | 40. From 20 points on the sheet counts as passed. |
| **Time** | 4 hours, by hand |
| **How to grade yourself** | Answer first, then compare line by line with the *Grading* notes. |
| **Checked by** | [`check_sheets.py`](check_sheets.py): all numbers, and every claim on all small examples |

## Exercise 1 ★ Warm-up (5 points)

A = {1, 2, 3, 4}, B = {3, 4, 5}. Give (a) A ∪ B and A ∩ B, (b) A \ B and B \ A, (c) P(A ∩ B), (d) |A × B| and |P(A × B)|, (e) Is {3, 4} an element of A? Of P(A)?

<details>
<summary>Solution and grading</summary>

(a) {1, 2, 3, 4, 5} and {3, 4}. (b) {1, 2} and {5}. (c) {∅, {3}, {4}, {3, 4}}. (d) 12 and 2¹² = 4,096. (e) Not of A: the elements of A are numbers. Yes of P(A): {3, 4} is a subset of A.

**Grading:** 1 point each. In (c) a missing ∅ costs the point.

</details>

## Exercise 2 ★★ Cancelling a union (6 points)

(a) Prove: A ⊆ B if and only if A ∩ B = A.
(b) Refute: if A ∪ B = A ∪ C, then B = C.
(c) Prove: if A ∪ B = A ∪ C **and** A ∩ B = A ∩ C, then B = C.

<details>
<summary>Solution and grading</summary>

(a) *⇒:* let A ⊆ B. A ∩ B ⊆ A always holds. Let x ∈ A. Then x ∈ B, so x ∈ A ∩ B. Hence A ⊆ A ∩ B, and both are equal. *⇐:* let A ∩ B = A and x ∈ A. Then x ∈ A ∩ B, so x ∈ B. ∎
(b) A = {1}, B = {1}, C = ∅. Both unions are {1}, but B ≠ C.
(c) Let x ∈ B. *Case x ∈ A:* x ∈ A ∩ B = A ∩ C, so x ∈ C. *Case x ∉ A:* x ∈ A ∪ B = A ∪ C, and x is not in A, so x ∈ C. So B ⊆ C. The assumptions do not change if B and C are swapped, so also C ⊆ B. ∎

**Grading:** 2 points each. (a) needs both directions. In (c) the last sentence is a correct use of symmetry and needs its reason.

</details>

## Exercise 3 ★★ A survey (5 points)

Of 130 students, 70 know Java, 50 Python, 40 SQL. 20 know Java and Python, 15 Java and SQL, 10 Python and SQL. 5 know all three. How many know (a) none, (b) exactly one, (c) exactly two?

<details>
<summary>Solution and grading</summary>

(a) At least one: 70 + 50 + 40 − 20 − 15 − 10 + 5 = 120. None: **10**.
(c) "Java and Python" contains the 5 who know all three. Exactly these two: 15. In the same way 10 and 5. Together **30**.
(b) 120 − 30 − 5 = **85**. Check: only Java 70 − 15 − 10 − 5 = 40, only Python 50 − 15 − 5 − 5 = 25, only SQL 40 − 10 − 5 − 5 = 20, sum 85 ✓.

**Grading:** (a) 2, (b) 1.5, (c) 1.5. 45 for (c) means that the people in the middle were counted three times.

</details>

## Exercise 4 ★★ Same value, same group (6 points)

(a) On {1, …, 6} let a ~ b mean "a and b have the same number of divisors". Give the classes.
(b) Let f : A → B be any function, and let a ~ b mean f(a) = f(b). Prove that ~ is an equivalence relation.
(c) Now let a ≈ b mean |f(a) − f(b)| ≤ 1 for a function f into the integers. Which property can fail? Example.

<details>
<summary>Solution and grading</summary>

(a) 1 has one divisor; 2, 3, 5 have two; 4 has three; 6 has four. Classes {1}, {2, 3, 5}, {4}, {6}.
(b) *Reflexive:* f(a) = f(a). *Symmetric:* f(a) = f(b) gives f(b) = f(a). *Transitive:* f(a) = f(b) and f(b) = f(c) give f(a) = f(c). ∎ The relation takes over the properties of "=" on B.
(c) Transitivity. f(x) = x, elements 1, 2, 3: 1 ≈ 2, 2 ≈ 3, but not 1 ≈ 3.

**Grading:** 2 points each. (b) is why "group by a key" always works, in SQL and in code: the key is f.

</details>

## Exercise 5 ★★ A comparator that never says "equal" (6 points)

A `Meeting` has the fields `int start` and `long id`.

```java
Comparator<Meeting> byStart = (a, b) -> a.start < b.start ? -1 : 1;
```

(a) Which rule of the comparator contract does it break? Give the smallest counterexample. (b) A `TreeSet<Meeting>` with this comparator contains the meeting m. What does `set.contains(m)` return, and why? (c) Write a correct comparator for the TreeSet, if two meetings may start at the same time. Meetings have a unique `id`.

<details>
<summary>Solution and grading</summary>

(a) Opposite signs. Take b = a: compare(a, a) = 1, and sign(1) ≠ −sign(1). (Also two different meetings with the same start: both calls return 1.)
(b) `false`. The search compares m with elements of the tree and needs the answer 0 to say "found". This comparator never returns 0. The same reason lets you add m a second time.
(c) `Comparator.comparingInt((Meeting m) -> m.start).thenComparingLong(m -> m.id)`. It returns 0 only for the same id.

**Grading:** 2 points each. (c) without the tie-break gets 1 point: a second meeting at 9:00 would be dropped.

</details>

## Exercise 6 ★★ As many integers as natural numbers (6 points)

Let f : {0, 1, 2, …} → ℤ with f(n) = n/2 for even n and f(n) = −(n + 1)/2 for odd n.

(a) Calculate f(0), …, f(6). (b) Prove that f is injective. (c) Prove that f is surjective. (d) What does this say about the two sets? Could the same happen with finite sets, where one is a proper subset of the other?

<details>
<summary>Solution and grading</summary>

(a) 0, −1, 1, −2, 2, −3, 3.
(b) Let f(m) = f(n). For even numbers f gives a value ≥ 0, for odd numbers a value ≤ −1. So m and n are both even or both odd. *Both even:* m/2 = n/2, so m = n. *Both odd:* (m + 1)/2 = (n + 1)/2, so m = n. ∎
(c) Let z be an integer. *If z ≥ 0:* n = 2z is even, and f(2z) = z. *If z < 0:* n = −2z − 1 is odd and at least 1, and f(n) = −(−2z − 1 + 1)/2 = z. ∎
(d) There is a bijection, so both have the same size, although {0, 1, 2, …} is a proper part of ℤ. For finite sets this is impossible: a proper subset has fewer elements, and a bijection needs equally many (Chapter 07).

**Grading:** (a) 1, (b) 2 (1 without the even/odd step), (c) 2, (d) 1.

</details>

## Exercise 7 ★★★ There and back (6 points)

Let f : A → B and X ⊆ A. Write f(X) for the set of all f(x) with x ∈ X.

(a) Prove X ⊆ f⁻¹(f(X)). (b) Give an example in which they are not equal. (c) Prove: if f is injective, they are equal for every X. (d) Prove the converse: if they are equal for every X ⊆ A, then f is injective.

<details>
<summary>Solution and grading</summary>

(a) Let x ∈ X. Then f(x) ∈ f(X), so x ∈ f⁻¹(f(X)) by the definition of the preimage.
(b) A = {1, 2}, f(1) = f(2) = a, X = {1}. f(X) = {a} and f⁻¹({a}) = {1, 2}.
(c) Let y ∈ f⁻¹(f(X)). Then f(y) ∈ f(X), so f(y) = f(x) for some x ∈ X. f is injective, so y = x ∈ X. With (a) both sets are equal. ∎
(d) Let f(a) = f(b). Take X = {a}. Then f(b) = f(a) ∈ f(X), so b ∈ f⁻¹(f(X)) = X = {a}. So b = a. ∎

**Grading:** (a) 1, (b) 1, (c) 2, (d) 2. In (d) the idea is the choice X = {a}. Here f⁻¹ is the preimage; whoever applies an "inverse function" in (a) gets 0 there.

</details>
