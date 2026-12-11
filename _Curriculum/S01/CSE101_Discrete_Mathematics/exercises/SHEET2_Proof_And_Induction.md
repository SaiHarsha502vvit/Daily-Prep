# Homework 2: Proof techniques and induction

> [Course Index](../README.md) | [Chapter 03](../03_Proof_Techniques.md) | [Chapter 04](../04_Induction_Variants.md) | [Next sheet](SHEET3_Sets_Relations_Functions.md)

| | |
| --- | --- |
| **Points** | 40. From 20 points on the sheet counts as passed. |
| **Time** | 4 hours, by hand |
| **How to grade yourself** | Answer first, then compare line by line. A line without a reason earns nothing, even if it is true. |
| **Checked by** | [`check_sheets.py`](check_sheets.py): the numbers and finite claims. The proofs were checked by reading. |

## Exercise 1 ★ A first direct proof (5 points)

Prove: the sum of an even and an odd integer is odd. Then say what is wrong with this proof: "Let the even number be 2k and the odd one 2k + 1. The sum is 4k + 1, which is odd."

<details>
<summary>Solution and grading</summary>

Let a be even and b odd. There are integers j and k with a = 2j and b = 2k + 1. Then a + b = 2j + 2k + 1 = 2(j + k) + 1. j + k is an integer, so a + b is odd. ∎

The faulty proof uses the same k for both numbers. So it treats only pairs of neighbours such as 4 and 5. The pair 4 and 9 is not covered.

**Grading:** 3 points for the proof: two different letters 1, calculation 1, back to the definition 1. 2 points for the error.

</details>

## Exercise 2 ★★ From squares to roots (6 points)

(a) Prove: if n² is divisible by 3, then n is divisible by 3.
(b) Use (a) to prove that √3 is irrational.

<details>
<summary>Solution and grading</summary>

(a) Contrapositive: if n is not divisible by 3, then n² is not. *Case n = 3k + 1:* n² = 9k² + 6k + 1 = 3(3k² + 2k) + 1. *Case n = 3k + 2:* n² = 9k² + 12k + 4 = 3(3k² + 4k + 1) + 1. In both cases n² leaves remainder 1. There are no other cases. ∎

(b) Assume √3 = p/q with integers p, q, q ≠ 0, in lowest terms. Then p² = 3q². So 3 divides p², and by (a) 3 divides p: p = 3m. Put in: 9m² = 3q², so q² = 3m². So 3 divides q², and by (a) also q. Then p and q have the common factor 3, against "lowest terms". ∎

**Grading:** (a) 3 points: contrapositive stated 1, each case 1. (b) 3 points: lowest terms 1, 3 divides p 1, 3 divides q and the contradiction 1. Check: would your proof also "show" that √9 is irrational? If yes, look for the mistake.

</details>

## Exercise 3 ★★ A proof with a hole (5 points)

"Claim: x² ≥ x for every real number x. Proof: divide both sides by x. We get x ≥ 1, and for large numbers this is true."

(a) Give a counterexample. (b) Name two mistakes in the proof. (c) Prove the claim for all *integers* x.

<details>
<summary>Solution and grading</summary>

(a) x = 1/2: 1/4 < 1/2.
(b) Dividing by x is not allowed for x = 0, and for negative x it turns the inequality around. And "for large numbers" is not "for every number": the proof looks at some x only. (Also possible: it starts from the claim and not from something known.)
(c) *Case x ≤ 0:* x² ≥ 0 ≥ x. *Case x ≥ 1:* multiply x ≥ 1 by x, which is positive: x² ≥ x. An integer is ≤ 0 or ≥ 1, so these are all cases. ∎

**Grading:** (a) 1, (b) 2, (c) 2. In (c) you must say why there are no other cases. That sentence is what fails for real numbers.

</details>

## Exercise 4 ★★ Ten successes (6 points)

"n² − n + 11 is a prime number for every n ≥ 1."

(a) Calculate the values for n = 1 to 10. (b) What have you shown after that? (c) Find a counterexample without trying numbers one after another, and say how you found it. (d) Show: for every integer c ≥ 2, n² − n + c is not prime for some n ≥ 1.

<details>
<summary>Solution and grading</summary>

(a) 11, 13, 17, 23, 31, 41, 53, 67, 83, 101. All are prime.
(b) The claim for n = 1, …, 10, and nothing about n = 11.
(c) Choose n so that every term has a common factor: n = 11 gives 121 − 11 + 11 = 121 = 11 · 11.
(d) n = c gives c² − c + c = c² = c · c, and c ≥ 2, so it is not prime. ∎

**Grading:** (a) 1, (b) 2, (c) 1.5, (d) 1.5. For (b) "it is probably true" gets 0.

</details>

## Exercise 5 ★★ A sum of squares (6 points)

Prove by induction for all n ≥ 1: 1² + 2² + … + n² = n(n + 1)(2n + 1)/6.

<details>
<summary>Solution and grading</summary>

*Base* n = 1: left 1, right 1 · 2 · 3/6 = 1. ✓
*Step:* let k ≥ 1 and assume 1² + … + k² = k(k + 1)(2k + 1)/6. Add (k + 1)²:

k(k + 1)(2k + 1)/6 + (k + 1)² = (k + 1) · [k(2k + 1) + 6(k + 1)]/6 = (k + 1)(2k² + 7k + 6)/6 = (k + 1)(k + 2)(2k + 3)/6.

This is the formula for n = k + 1, because 2(k + 1) + 1 = 2k + 3. ✓ ∎

**Grading:** base with both sides calculated 1, hypothesis written down with its k 1, hypothesis *used* in a marked place 2, algebra 1, comparison with the formula for k + 1 1. "Assume it is true for all k" gets 0 for the hypothesis: that is the claim itself.

</details>

## Exercise 6 ★★★ Powers of two (6 points)

Prove by strong induction: every integer n ≥ 1 is a sum of *different* powers of 2 (1 = 2⁰, 2, 4, 8, …).

<details>
<summary>Solution and grading</summary>

*Base* n = 1: 1 = 2⁰. ✓
*Step:* let n ≥ 2 and assume the claim for all j with 1 ≤ j < n. Let 2ᵏ be the largest power of 2 with 2ᵏ ≤ n. If n = 2ᵏ, we are done. Otherwise let r = n − 2ᵏ. Then 1 ≤ r < n, so r is a sum of different powers of 2 by the hypothesis.
*Is 2ᵏ new in this sum?* Since 2ᵏ is the largest, n < 2ᵏ⁺¹, so r < 2ᵏ⁺¹ − 2ᵏ = 2ᵏ. So every power in the sum for r is smaller than 2ᵏ. Adding 2ᵏ gives a sum of different powers for n. ✓ ∎

Example: 13 = 8 + 5, 5 = 4 + 1, so 13 = 8 + 4 + 1.

**Grading:** base 1, strong hypothesis 1, choice of the largest power 1, r in the allowed range 1, **different** powers 2. Without the last argument you have proved a weaker statement (1 + 1 + … + 1 would do).

</details>

## Exercise 7 ★★★ The largest element (6 points)

```java
int max(int[] a) {          // a has at least one element
    int m = a[0];
    int i = 1;
    while (i < a.length) {
        if (a[i] > m) m = a[i];
        i = i + 1;
    }
    return m;
}
```

(a) State an invariant that holds at every test of `i < a.length`. (b) Prove it. (c) Conclude that the result is right, including that the loop ends. (d) Which step fails if the array may be empty?

<details>
<summary>Solution and grading</summary>

(a) "1 ≤ i ≤ a.length, and m is the largest of a[0], …, a[i−1]."
(b) *First test:* i = 1 ≤ a.length, and m = a[0] is the largest of one element. ✓ *One iteration:* let it hold at a test with i < a.length. If a[i] > m, the new m = a[i] is larger than all earlier elements. If not, m is at least a[i] and still the largest. So m is the largest of a[0], …, a[i]. Then i grows by 1, and i ≤ a.length again. ✓
(c) i grows by 1 in each iteration and a.length does not change, so the loop ends. Then i < a.length is false, and with i ≤ a.length we get i = a.length. The invariant says: m is the largest of a[0], …, a[a.length−1], of all elements. ∎
(d) The start: a[0] does not exist, and Java throws an exception. Also the claim itself has no meaning: an empty array has no largest element.

**Grading:** (a) 2 (1 if i is missing from the invariant), (b) 2, (c) 1 with termination, half without, (d) 1. "m is the maximum" as an invariant gets 0: before the last iteration it may be false.

</details>
