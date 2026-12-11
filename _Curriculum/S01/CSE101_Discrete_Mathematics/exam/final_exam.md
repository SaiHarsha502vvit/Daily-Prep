# Final exam: Discrete Mathematics

> [Course Index](../README.md) | [Proof portfolio](../portfolio/README.md) | [Homework](../exercises/SHEET1_Logic_And_Quantifiers.md)

| | |
| --- | --- |
| **Time** | 120 minutes |
| **Points** | 100. You pass with 50. |
| **Allowed** | Pen, paper, one handwritten page of notes, a simple calculator |
| **Not allowed** | Computer, course pages, other people |
| **Checked by** | [`check_exam.py`](check_exam.py): the numbers and the finite claims in the model answers |

Give a reason for every answer. An answer without a reason gets at most one third of its points. If you need a theorem of the course, use it by name. The points tell you the time: about one minute per point, and 20 minutes to read and check.

| Question | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Topic | Logic | Quantifiers | Proof | Induction | Relations, functions | Counting, pigeonhole | Recurrences | Graphs, Boolean |
| Points | 12 | 12 | 14 | 16 | 14 | 14 | 8 | 10 |

## Question 1: Logic (12 points)

D = "the deployment starts", T = "all tests pass", R = "a reviewer has approved".

(a) (4) Write as a formula: "The deployment starts only if all tests pass and a reviewer has approved." Then write the contrapositive, without a negation in front of a bracket.

(b) (4) You know only the statement in (a). Decide for each conclusion whether it must be true: (i) All tests pass and a reviewer has approved, so the deployment starts. (ii) A test fails, so the deployment does not start.

(c) (4) Show with laws, one per line, that P → (Q → R) and (P ∧ Q) → R are equivalent.

## Question 2: Quantifiers (12 points)

O(u, r) means "user u can open room r".

(a) (4) Write with quantifiers: "Every room can be opened by at least one user." Negate it so that the negation stands directly in front of O, and say the negation in words.

(b) (4) Prove: if one user can open all rooms, then every room can be opened by at least one user.

(c) (4) Show with two users and two rooms that the converse of (b) is false.

## Question 3: Proof (14 points)

(a) (5) Prove for all integers n: if 3n + 5 is even, then n is odd.

(b) (4) Prove: there are no integers x and y with 6x + 9y = 100.

(c) (5) Find the first wrong step and explain it with concrete numbers.

> Claim: 5n = 0 for every integer n ≥ 0. Proof by strong induction. *Base:* 5 · 0 = 0. *Step:* let k ≥ 0 and assume 5j = 0 for all j with 0 ≤ j ≤ k. Write k + 1 = i + j with 0 ≤ i ≤ k and 0 ≤ j ≤ k. Then 5(k + 1) = 5i + 5j = 0 + 0 = 0. ∎

## Question 4: Induction (16 points)

(a) (7) Prove for all n ≥ 1: 1·2 + 2·3 + … + n(n + 1) = n(n + 1)(n + 2)/3.

(b) (9) `power` is called with e ≥ 0. Ignore overflow. Write B and E for the values of b and e at the start.

```java
long power(long b, int e) {
    long r = 1;
    while (e > 0) {
        if (e % 2 == 1) r = r * b;
        b = b * b;
        e = e / 2;
    }
    return r;
}
```

State an invariant that connects r, b, e, B and E. Prove it. Conclude that the result is Bᴱ, and say why the loop ends.

## Question 5: Relations and functions (14 points)

(a) (6) On the positive integers let a ~ b mean: a/b = 2ᵏ for some integer k (k may be negative or 0). Prove that ~ is an equivalence relation. Give the classes on {1, …, 8}.

(b) (3) Now k must be at least 0. Which one of the three properties is lost? Give a counterexample.

(c) (5) f : ℤ → ℤ with f(n) = n + 1 for even n and f(n) = n − 1 for odd n. Calculate f(f(n)), and conclude that f is a bijection. What is the inverse of f?

## Question 6: Counting and pigeonhole (14 points)

(a) (6) A code has 3 letters from A to F and then 2 digits. How many codes (i) exist, (ii) have three different letters, (iii) contain the letter A at least once?

(b) (4) 500 requests go to 120 servers. How many requests must the busiest server get at least? Prove it, and show that the number cannot be improved.

(c) (4) 50 people are in a room. Is it certain that two have the same birthday (365 days)? Write the probability of a shared birthday as a formula, and name the two assumptions behind it. How many people make it certain?

## Question 7: Recurrences (8 points)

(a) (4) T(1) = 1 and T(n) = 2 · T(n/2) + n² for n = 2, 4, 8, …. Write down the work per level for n = 8 and the sum. Which level dominates, and what is the order of growth?

(b) (4) a₀ = 2, a₁ = 4 and aₙ = 4aₙ₋₁ − 3aₙ₋₂ for n ≥ 2. Find a formula and test it with a₂.

## Question 8: Graphs and Boolean algebra (10 points)

(a) (5) A finite graph has exactly two vertices of odd degree. Prove that there is a path between these two.

(b) (2) Is the graph with the edges AB, BC, CD, DE, EB bipartite? Give a certificate. Then add the edge BD and answer again.

(c) (3) f(A, B) = 1 exactly if A = B. Write the sum of products. Then show that f = NOT (A XOR B).

---

# Model answers and grading

Open a question only when you have finished the whole exam.

<details>
<summary>Question 1 (12 points)</summary>

(a) D → (T ∧ R). Contrapositive: ¬(T ∧ R) → ¬D, and with De Morgan (¬T ∨ ¬R) → ¬D.

(b) (i) Not guaranteed. That is the converse. D = false, T = R = true satisfies the statement: everything is ready, but nobody has started the deployment. (ii) Must be true. ¬T gives ¬T ∨ ¬R, and the contrapositive gives ¬D.

(c) P → (Q → R) ≡ ¬P ∨ (¬Q ∨ R) [implication, twice] ≡ (¬P ∨ ¬Q) ∨ R [associativity] ≡ ¬(P ∧ Q) ∨ R [De Morgan] ≡ (P ∧ Q) → R [implication].

**Grading:** (a) 2 for the formula, 2 for the contrapositive. (T ∧ R) → D gets 0 of 2, but follow-up points are possible. (b) 2 each: 1 for the decision, 1 for the row or the reason. (c) 1 per step with its law. A correct truth table with 8 rows instead of laws gets 2.

</details>

<details>
<summary>Question 2 (12 points)</summary>

(a) ∀r ∃u O(u, r). Negation: ∃r ∀u ¬O(u, r). In words: there is a room that no user can open.

(b) Let u₀ be a user who can open all rooms. Let r be any room. Then O(u₀, r). So for r there is a user who can open it, namely u₀. Since r was arbitrary, ∀r ∃u O(u, r). ∎

(c) User 1 can open only room 1, and user 2 only room 2. Every room can be opened by somebody. But user 1 cannot open room 2, and user 2 cannot open room 1, so nobody can open all rooms.

**Grading:** (a) 1.5 formula, 1.5 negation, 1 words. ∃u ∀r O(u, r) gets 0 for the formula. (b) 2 for fixing u₀ **before** r, 2 for the conclusion. (c) 2 for the example, 2 for checking both users.

</details>

<details>
<summary>Question 3 (14 points)</summary>

(a) Contrapositive: if n is even, then 3n + 5 is odd. Let n = 2k with an integer k. Then 3n + 5 = 6k + 5 = 2(3k + 2) + 1, and this is odd. ∎

(b) Suppose there are such integers. Then 100 = 6x + 9y = 3(2x + 3y), so 3 divides 100. But 100 = 3 · 33 + 1. Contradiction. ∎

(c) The sentence "Write k + 1 = i + j with 0 ≤ i ≤ k and 0 ≤ j ≤ k" is wrong for k = 0. Then k + 1 = 1 and i = j = 0, but 0 + 0 is not 1. For k ≥ 1 such numbers exist, for example k + 1 = k + 1 with i = k and j = 1. But the step from 0 to 1 is missing, so nothing after 0 is proved. Indeed 5 · 1 = 5.

**Grading:** (a) frame 2, calculation 2, conclusion 1. Whoever assumes "n is odd" proves the converse and gets at most 1. (b) 1 for the assumption, 2 for the factor 3, 1 for the contradiction. Trying some values of x and y gets 0. (c) 2 for the place, 3 for k = 0 with numbers. "The claim is false, so the proof is wrong" gets 0.

</details>

<details>
<summary>Question 4 (16 points)</summary>

(a) *Base* n = 1: left 1 · 2 = 2, right 1 · 2 · 3/3 = 2. ✓ *Step:* let k ≥ 1 and assume 1·2 + … + k(k + 1) = k(k + 1)(k + 2)/3. Adding (k + 1)(k + 2) gives

k(k + 1)(k + 2)/3 + (k + 1)(k + 2) = (k + 1)(k + 2)(k/3 + 1) = (k + 1)(k + 2)(k + 3)/3.

This is the formula for k + 1. ∎

(b) *Invariant,* at every test of the loop condition: **r · bᵉ = Bᴱ and e ≥ 0.**

*At the start:* r = 1, b = B, e = E, so 1 · Bᴱ = Bᴱ, and E ≥ 0. ✓
*One iteration:* let the invariant hold with r, b and e > 0. Write r′, b′, e′ for the values afterwards. b′ = b².
Case e even, e = 2m: r′ = r and e′ = m. So r′ · b′ᵉ′ = r · (b²)ᵐ = r · b²ᵐ = r · bᵉ = Bᴱ.
Case e odd, e = 2m + 1: r′ = r · b and e′ = m. So r′ · b′ᵉ′ = r · b · b²ᵐ = r · bᵉ = Bᴱ.
In both cases e′ = m ≥ 0. ✓
*End:* for e > 0 we have 0 ≤ ⌊e/2⌋ < e. So e gets smaller in each iteration and cannot go below 0, and the loop ends. Then e > 0 is false and e ≥ 0 holds, so e = 0. The invariant says r · b⁰ = r = Bᴱ. ∎

**Grading:** (a) base 1, hypothesis 1, use of the hypothesis 2, algebra 2, conclusion 1. (b) invariant 3, start 1, both cases 3, termination 1, conclusion 1. "r = Bᴱ" is not an invariant, because it is true only at the end: 0 of 3. An invariant without e ≥ 0 loses half a point.

</details>

<details>
<summary>Question 5 (14 points)</summary>

(a) *Reflexive:* a/a = 1 = 2⁰. *Symmetric:* if a/b = 2ᵏ, then b/a = 2⁻ᵏ, and −k is an integer. *Transitive:* if a/b = 2ᵏ and b/c = 2ᵐ, then a/c = (a/b)(b/c) = 2ᵏ⁺ᵐ. ∎ Classes: {1, 2, 4, 8}, {3, 6}, {5}, {7}.

(b) Symmetry. 2/1 = 2¹ is allowed, but 1/2 = 2⁻¹ is not. (Reflexive stays with k = 0, and transitive stays because k + m ≥ 0.)

(c) If n is even, n + 1 is odd, so f(f(n)) = (n + 1) − 1 = n. If n is odd, n − 1 is even, so f(f(n)) = (n − 1) + 1 = n. So f(f(n)) = n for all n.
*Injective:* f(a) = f(b) gives f(f(a)) = f(f(b)), so a = b. *Surjective:* for any m, the input f(m) gives f(f(m)) = m. So f is a bijection, and f is its own inverse. ∎

**Grading:** (a) 1.5 per property, 1.5 for the classes. (b) 1 for the property, 2 for the example. (c) f(f(n)) 2, bijection 2, inverse 1.

</details>

<details>
<summary>Question 6 (14 points)</summary>

(a) (i) 6³ · 10² = **21,600**. (ii) 6 · 5 · 4 · 100 = **12,000**. (iii) Codes without A: 5³ · 100 = 12,500. So 21,600 − 12,500 = **9,100**.

(b) If every server had at most 4 requests, there would be at most 480. So some server gets at least **5**. This cannot be improved: 20 servers with 5 and 100 servers with 4 requests are 100 + 400 = 500 requests, and no server has more than 5.

(c) Not certain: 50 people can have 50 different birthdays, because 50 ≤ 365. The probability is 1 − (365 · 364 · … · 316)/365⁵⁰, about 97 %. It assumes that all days are equally likely and that the birthdays are independent of each other. It is certain with **366** people: more people than days.

**Grading:** (a) 2 each. For (iii) 3 · 6² · 100 = 10,800 counts codes with several A more than once and gets 0.5. (b) bound 2, construction 2. (c) 1 each for "not certain", formula, assumptions, 366.

</details>

<details>
<summary>Question 7 (8 points)</summary>

(a) Level 0: 64. Level 1: 2 · 4² = 32. Level 2: 4 · 2² = 16. Level 3: 8 calls of size 1, work 8. Sum **120**. The top level dominates: each level has half of the work of the level above. So the sum is less than 2n², and T(n) is Θ(n²).

(b) r² = 4r − 3 gives r = 1 or r = 3. So aₙ = α + β · 3ⁿ with α + β = 2 and α + 3β = 4. Then β = 1 and α = 1: **aₙ = 3ⁿ + 1**. Test: 4 · 4 − 3 · 2 = 10 and 3² + 1 = 10 ✓.

**Grading:** (a) levels 2, dominating level 1, order 1. (b) roots 1.5, constants 1.5, test 1.

</details>

<details>
<summary>Question 8 (10 points)</summary>

(a) Let u and v be the two odd vertices. Let K be the connected component that contains u. K is itself a graph, and every vertex has the same degree in K as in the whole graph. By the handshake theorem the sum of the degrees in K is even. If v were not in K, u would be the only odd vertex in K, and the sum would be odd. Contradiction. So v is in K, and there is a path from u to v. ∎

(b) Yes. Certificate: the groups {B, D} and {A, C, E}. Each of the five edges goes from one group to the other. With BD the answer is no. Certificate: the cycle B, C, D, B of length 3, an odd cycle.

(c) f = A·B + Ā·B̄. Compare all four rows:

| A | B | A·B + Ā·B̄ | A XOR B | NOT (A XOR B) |
| --- | --- | --- | --- | --- |
| 0 | 0 | 1 | 0 | 1 |
| 0 | 1 | 0 | 1 | 0 |
| 1 | 0 | 0 | 1 | 0 |
| 1 | 1 | 1 | 0 | 1 |

Columns 3 and 5 agree. These are all possible inputs, so this is a proof.

**Grading:** (a) component 2, handshake theorem applied **to the component** 2, conclusion 1. (b) 1 for the groups, 1 for the odd cycle. "Yes" or "no" without a certificate gets 0. The cycle B, C, D, E, B has length 4 and shows nothing against bipartite. (c) sum of products 1, table 2.

</details>

## What your result means

| Points | Next step |
| --- | --- |
| 85 to 100 | Go on to [Data Structures](../../../S02/CSE201_Data_Structures/README.md). |
| 50 to 84 | Passed. Find your two weakest questions and repeat the chapters and one homework exercise for each. |
| below 50 | Repeat the chapters of all questions in which you have less than half of the points. Write the exam again after two weeks. |

| Question | Chapters | Homework | Lab |
| --- | --- | --- | --- |
| 1, 2 | [01](../01_Propositional_Logic.md), [02](../02_Predicate_Logic_Quantifiers.md) | [Sheet 1](../exercises/SHEET1_Logic_And_Quantifiers.md) | [Lab 1](../labs/LAB1_Truth_Tables_And_Quantifiers.md) |
| 3, 4 | [03](../03_Proof_Techniques.md), [04](../04_Induction_Variants.md) | [Sheet 2](../exercises/SHEET2_Proof_And_Induction.md) | [Lab 2](../labs/LAB2_Proof_Or_Finite_Check.md) |
| 5 | [05](../05_Sets_Operations.md), [06](../06_Relations_Properties.md), [07](../07_Functions_Properties.md) | [Sheet 3](../exercises/SHEET3_Sets_Relations_Functions.md) | [Lab 3](../labs/LAB3_Relations_And_Functions.md) |
| 6, 7 | [08](../08_Counting_Combinatorics.md), [09](../09_Pigeonhole_Principle.md), [10](../10_Recurrence_Relations.md) | [Sheet 4](../exercises/SHEET4_Counting_Pigeonhole_Recurrences.md) | [Lab 4](../labs/LAB4_Counting_Pigeonhole_Recurrences.md) |
| 8 | [11](../11_Graph_Theory_Foundations.md), [12](../12_Boolean_Algebra_Circuits.md) | [Sheet 5](../exercises/SHEET5_Graphs_And_Boolean_Algebra.md) | [Lab 5](../labs/LAB5_Graphs_And_Boolean_Functions.md) |
