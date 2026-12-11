# Homework 1: Logic and quantifiers

> [Course Index](../README.md) | [Chapter 01](../01_Propositional_Logic.md) | [Chapter 02](../02_Predicate_Logic_Quantifiers.md) | [Next sheet](SHEET2_Proof_And_Induction.md)

| | |
| --- | --- |
| **Points** | 40. From 20 points on the sheet counts as passed. |
| **Time** | 3 hours, by hand. Use [Lab 1](../labs/LAB1_Truth_Tables_And_Quantifiers.md) afterwards to check, not before. |
| **How to grade yourself** | Write your answer first. Open the solution. Give points line by line with the *Grading* note. A correct result without a reason gets at most a third of the points. |
| **Checked by** | [`check_sheets.py`](check_sheets.py): tables, counterexamples and numbers |

## Exercise 1 ★ Translate an access rule (5 points)

L = "you are logged in", A = "you are an admin", S = "you see the report". Write as formulas:

(a) You see the report **only if** you are logged in.
(b) **Unless** you are an admin, you do not see the report.
(c) Being logged in as an admin **is enough** to see the report.
(d) You see the report **exactly when** you are logged in and an admin.
(e) Which of (a), (b), (c) follow from (d)?

<details>
<summary>Solution and grading</summary>

(a) S → L. (b) ¬A → ¬S, which is the same as S → A. (c) (L ∧ A) → S. (d) S ↔ (L ∧ A).

(e) All three. From (d): if S, then L and A, which gives (a) and (b). If L and A, then S, which gives (c). In fact (a), (b) and (c) together say the same as (d).

**Grading:** 1 point each. L → S for (a) gets 0: that is the converse, "if you are logged in, you see the report". "Only if" puts the condition *after* the arrow.

</details>

## Exercise 2 ★ A chain of implications (5 points)

(a) Show with a truth table that ((P → Q) ∧ (Q → R)) → (P → R) is a tautology.
(b) Is (P → R) → ((P → Q) ∧ (Q → R)) one as well?

<details>
<summary>Solution and grading</summary>

(a)

| P | Q | R | P → Q | Q → R | both | P → R | whole formula |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F | F | F | T | T | T | T | T |
| F | F | T | T | T | T | T | T |
| F | T | F | T | F | F | T | T |
| F | T | T | T | T | T | T | T |
| T | F | F | F | T | F | F | T |
| T | F | T | F | T | F | T | T |
| T | T | F | T | F | F | F | T |
| T | T | T | T | T | T | T | T |

All 8 rows are true.

(b) No. P = F, Q = T, R = F: P → R is true, but Q → R is false. So the formula is true → false, false.

**Grading:** (a) 3 points: 8 rows 1, the column "both" 1, conclusion 1. (b) 2 points for one complete row. "It is the converse, so it is false" gets 0: a converse *can* be true; you need a row.

</details>

## Exercise 3 ★★ Reading code backwards (6 points)

```java
boolean granted = false;
if (isAdmin) granted = true;
if (isOwner) granted = true;
// nothing else changes 'granted'
```

Decide for each conclusion whether it is guaranteed, and say **which fact about the code** you use.

(a) Not granted, so the user is not the owner.
(b) Granted and not admin, so the user is the owner.
(c) Granted, so the user is an admin.
(d) Now a colleague adds a third `if` for paying customers. Which of your answers change?
(e) Instead of (d), another part of the program may set `granted = false` later. Which answers change?

<details>
<summary>Solution and grading</summary>

With A, O, G the code gives two facts. *Rule:* (A ∨ O) → G. *Only way:* G → (A ∨ O), because of the comment.

(a) Guaranteed. Contrapositive of O → G, which follows from the **rule**.
(b) Guaranteed. G → (A ∨ O), and ¬A leaves O. This uses the **only way** fact.
(c) Not guaranteed. Countermodel: owner, not admin, granted.
(d) The new fact is G → (A ∨ O ∨ C). (b) is no longer guaranteed: a paying customer who is neither admin nor owner. (a) stays, because the rule still holds.
(e) Now the rule is broken: an owner may end with granted = false. (a) is no longer guaranteed. (b) stays: whoever has access got it through one of the two lines. (c) is not guaranteed in either case.

**Grading:** (a), (b), (c) 1 point each with the fact named, half a point without. (d) 1.5, (e) 1.5. The central idea is that (a) depends on the rule and (b) on "only way". An answer that uses "it is the only way" for (a) gets 0 for (a).

</details>

## Exercise 4 ★★ Laws, one per line (6 points)

(a) Simplify (P ∧ Q) ∨ (P ∧ ¬Q).
(b) Show by laws that ¬(P → (Q ∨ P)) is a contradiction.
(c) Show that (P ∨ Q) ∧ (P → R) ∧ (Q → R) entails R. Is it equivalent to R?

<details>
<summary>Solution and grading</summary>

(a) (P ∧ Q) ∨ (P ∧ ¬Q) ≡ P ∧ (Q ∨ ¬Q) [distributivity] ≡ P ∧ T [excluded middle] ≡ P [identity].

(b) P → (Q ∨ P) ≡ ¬P ∨ (Q ∨ P) [implication] ≡ (¬P ∨ P) ∨ Q [associativity, commutativity] ≡ T ∨ Q ≡ T. So its negation is F.

(c) Take a row in which all three assumptions hold. P ∨ Q holds, so P or Q. *Case P:* with P → R we get R. *Case Q:* with Q → R we get R. In both cases R. Not equivalent: P = F, Q = F, R = T makes R true and P ∨ Q false.

**Grading:** 2 points each. In (a) and (b) each step needs its law; a missing name costs half a point once. In (c) 1 point for the two cases, 1 for the row. This is proof by cases, written in logic.

</details>

## Exercise 5 ★★ Tests and developers (6 points)

W(d, t) means "developer d wrote test t". Write with quantifiers, then negate, and say the negation in plain words.

(a) Every test was written by some developer.
(b) Some developer wrote all tests.
(c) No developer wrote all tests.

<details>
<summary>Solution and grading</summary>

| | formula | negation | in words |
| --- | --- | --- | --- |
| (a) | ∀t ∃d W(d, t) | ∃t ∀d ¬W(d, t) | there is a test that nobody wrote |
| (b) | ∃d ∀t W(d, t) | ∀d ∃t ¬W(d, t) | every developer has a test that they did not write |
| (c) | ¬∃d ∀t W(d, t) | ∃d ∀t W(d, t) | some developer wrote all tests |

(c) is the negation of (b), so its own negation is (b) again.

**Grading:** 1 point per formula, 1 per negation with words. For (c) the formula ∀d ∃t ¬W(d, t) is equivalent and gets full points. "No developer wrote any test" is ∀d ∀t ¬W(d, t), a much stronger claim: 0 points.

</details>

## Exercise 6 ★★ One table, four claims (6 points)

On {1, 2, 3} let R = {(1, 2), (2, 2), (3, 1)}. Are these true? Give a witness or a counterexample.

(a) ∀x ∃y R(x, y)  (b) ∃y ∀x R(x, y)  (c) ∃x ∀y R(x, y)  (d) ∀y ∃x R(x, y)
(e) Change **one** pair of R so that (b) becomes true.

<details>
<summary>Solution and grading</summary>

(a) True: 1 → 2, 2 → 2, 3 → 1. (b) False: y = 1 misses x = 1, y = 2 misses x = 3, y = 3 misses x = 1. (c) False: no x has three pairs; x = 1 has only y = 2, x = 2 only 2, x = 3 only 1. (d) False: nothing points to y = 3.
(e) Replace (3, 1) by (3, 2). Then y = 2 works for every x.

**Grading:** (a) to (d) 1 point each, (e) 2 points. To refute an ∃ you must exclude *every* candidate; excluding one gives half a point.

</details>

## Exercise 7 ★★★ What "and" does to ∃, and what NULL does to ∀ (6 points)

(a) Prove: if ∃x (P(x) ∧ Q(x)), then (∃x P(x)) ∧ (∃x Q(x)).
(b) Refute the other direction.
(c) A table has three salaries: 1200, 900 and NULL. How many rows do these conditions select: `salary > 1000`, `NOT (salary > 1000)`, `(salary > 1000) IS NOT TRUE`? Which one belongs inside `NOT EXISTS (...)`, if the question is "is every salary known and above 1000?"

<details>
<summary>Solution and grading</summary>

(a) Let a be an element with P(a) ∧ Q(a). Then P(a), so ∃x P(x). And Q(a), so ∃x Q(x). Both together give the claim. ∎
(b) Integers, P = "even", Q = "odd". There is an even number and there is an odd one, but none is both. The two ∃ may have different witnesses.
(c) 1, 1 and 2. For NULL the comparison gives *unknown*, and NOT unknown is unknown, so the row is in neither of the first two results. The third condition selects 900 and NULL: exactly the rows that break the claim. So `NOT EXISTS (SELECT … WHERE (salary > 1000) IS NOT TRUE)`.

**Grading:** 2 points each. (a) must name the element a. (c) 1 point for 1, 1, 2 and 1 for the choice with its reason. A `CASE` expression that does the same is fine, because SQL Server does not have `IS NOT TRUE`.

</details>
