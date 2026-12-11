# Homework 4: Counting, pigeonhole, recurrences

> [Course Index](../README.md) | [Chapter 08](../08_Counting_Combinatorics.md) | [Chapter 09](../09_Pigeonhole_Principle.md) | [Chapter 10](../10_Recurrence_Relations.md) | [Next sheet](SHEET5_Graphs_And_Boolean_Algebra.md)

| | |
| --- | --- |
| **Points** | 40. From 20 points on the sheet counts as passed. |
| **Time** | 4 hours, by hand. A calculator is allowed. |
| **How to grade yourself** | Answer first, then compare line by line. For each count, write down what is counted: lists or selections, with or without repetition. |
| **Checked by** | [`check_sheets.py`](check_sheets.py): every number, most of them by listing all cases |

## Exercise 1 ★ PIN codes (5 points)

A PIN has 4 digits from 0 to 9. How many PINs (a) exist, (b) have four different digits, (c) have at least one repeated digit, (d) contain exactly one 7, (e) have digits that increase strictly from left to right, like 0259?

<details>
<summary>Solution and grading</summary>

(a) Lists with repetition: 10⁴ = **10,000**.
(b) Lists without repetition: 10 · 9 · 8 · 7 = **5,040**.
(c) The opposite of (b): 10,000 − 5,040 = **4,960**.
(d) Choose the place of the 7 (4 ways). The other three places each have 9 digits: 4 · 9³ = **2,916**.
(e) Choose 4 different digits. There is exactly one way to put them in increasing order. So this counts selections: C(10, 4) = **210**.

**Grading:** 1 point each. In (d) the answer 4 · 10³ allows more 7s and gets 0. In (e) half a point for the idea "a selection, not a list" without the number.

</details>

## Exercise 2 ★★ A count that is too large (6 points)

A team of 4 is chosen from 7 developers and 5 testers.

(a) How many teams are possible? (b) How many have at least one tester? (c) How many have exactly two testers?
(d) Somebody solves (b) like this: "Choose one tester, 5 ways. Then choose any 3 of the other 11 people. That is 5 · C(11, 3)." Calculate the result, and explain how often this method counts a team with 2 testers.

<details>
<summary>Solution and grading</summary>

(a) C(12, 4) = **495**.
(b) Without testers there are C(7, 4) = 35 teams. So 495 − 35 = **460**.
(c) C(5, 2) · C(7, 2) = 10 · 21 = **210**.
(d) 5 · 165 = **825**, more than all teams together. Take a team with the testers Tina and Tom. The method finds it once with Tina as "the one tester" and Tom among the other three, and once the other way round. So this team is counted twice. A team with k testers is counted k times.

Check: there are 175, 210, 70 and 5 teams with 1, 2, 3 and 4 testers. 1 · 175 + 2 · 210 + 3 · 70 + 4 · 5 = 825, and 175 + 210 + 70 + 5 = 460.

**Grading:** (a) 1, (b) 1.5, (c) 1.5, (d) 2. For (d) you must name one team and the two ways to reach it. "It counts too much" gets half a point.

</details>

## Exercise 3 ★★ Equal machines on servers (5 points)

(a) 10 identical virtual machines are placed on 4 different servers. Only the number per server matters. How many placements are there? (b) How many, if every server gets at least one? (c) Now the machines are different. How many placements are there, and why is the answer not 10! times the answer of (a)?

<details>
<summary>Solution and grading</summary>

(a) Stars and bars: 10 stars, 3 bars, C(13, 3) = **286**.
(b) Put one machine on every server first. 6 machines are left: C(9, 3) = **84**.
(c) Each of the 10 machines chooses one of 4 servers: 4¹⁰ = **1,048,576**. The order of the machines *within* a server does not matter. For the placement 10, 0, 0, 0 there is only one way, not 10!. Different placements correspond to different numbers of ways, so no single factor works.

**Grading:** (a) 1.5, (b) 1.5, (c) 2: one for 4¹⁰, one for a placement that has fewer than 10! ways.

</details>

## Exercise 4 ★★ One question, three answers (6 points)

100 jobs start during a day. Each job starts in one of 24 one-hour slots.

(a) "How many jobs collide at least?" Write three precise questions that this sentence may mean, as in [Chapter 09](../09_Pigeonhole_Principle.md#one-english-question-three-mathematical-questions).
(b) Answer each one and prove that the number cannot be smaller.
(c) Give a distribution that reaches each number. Does one distribution reach all three?

<details>
<summary>Solution and grading</summary>

(a) 1. How many jobs does the fullest slot have at least? 2. How many jobs start in a slot that already has a job? 3. How many jobs share their slot with another job?

(b) 1. If every slot had at most 4 jobs, there would be at most 96. So some slot has at least **5**.
2. Each slot has at most one first job, so there are at most 24 first jobs. At least 100 − 24 = **76** jobs come later.
3. Let s be the number of slots with exactly one job. If s = 24, there would be only 24 jobs. So s ≤ 23, and at least 100 − 23 = **77** jobs are not alone.

(c) Questions 1 and 2: 4 slots with 5 jobs and 20 slots with 4 jobs. The sum is 20 + 80 = 100, the fullest has 5, and all 24 slots are used, so 76 come later. Question 3: one slot with 77 jobs and 23 slots with one job. No distribution reaches all three: for 77 we need 23 slots with one job, and then the last slot has 77 jobs and not 5.

**Grading:** (a) 1.5, (b) 3, (c) 1.5. A bound without a construction shows only "at least". A construction without the bound shows only "possible".

</details>

## Exercise 5 ★★ Short checksums (6 points)

A program gives each file a checksum with 8 bits. Treat the checksums as independent, with all 256 values equally likely. There are 10 files.

(a) What is the probability that two of the files have the same checksum? (b) You have one special file among the 10. What is the probability that one of the other 9 has the same checksum as *this* file? (c) How many files make a repeated checksum certain? (d) With how many files does the probability in (a) pass 50 % for the first time?

<details>
<summary>Solution and grading</summary>

(a) 1 − (256 · 255 · … · 247)/256¹⁰ ≈ **16.3 %**.
(b) Each of the 9 files misses the value with probability 255/256: 1 − (255/256)⁹ ≈ **3.5 %**.
(c) **257**: more files than values. With 256 files, each value may occur once.
(d) **20** files: ≈ 53.3 %. With 19 files it is still below 50 %.

In (a) any of the 45 pairs may agree, in (b) only 9 pairs count. That is why (a) is so much larger.

**Grading:** (a) 2, (b) 2, (c) 1, (d) 1. Whoever mixes up (a) and (b) gets 1 point for both together. (c) is a statement about certainty and does not need a probability.

</details>

## Exercise 6 ★★ A block with a round sum (6 points)

A list has n integers, for example n daily sales figures.

(a) Take n = 5 and the list 3, 1, 4, 1, 5. Write the sums of the first 0, 1, 2, 3, 4 and 5 elements and their remainders when divided by 5. Find a block of neighbouring elements whose sum is divisible by 5.
(b) Prove: every list of n ≥ 1 integers has a non-empty block of neighbouring elements whose sum is divisible by n.
(c) Show that a list with n − 1 elements need not have such a block (n ≥ 2).

<details>
<summary>Solution and grading</summary>

(a) The sums are 0, 3, 4, 8, 9, 14. The remainders are **0, 3, 4, 3, 4, 4**. Remainder 3 occurs after 1 element and after 3 elements. So the block between them, elements 2 and 3, has the sum 8 − 3 = 5: the block 1, 4. (Also 4, 1 with sum 5 from the two sums 4 and 9, and the block 5.)

(b) *Objects:* the n + 1 sums s₀ = 0, s₁, …, sₙ, where sᵢ is the sum of the first i elements. *Boxes:* the n possible remainders 0, 1, …, n − 1. There are more sums than remainders, so two sums sᵢ and sⱼ with i < j have the same remainder. Then sⱼ − sᵢ is divisible by n. And sⱼ − sᵢ is the sum of the elements i + 1, …, j. This block is not empty, because i < j. ∎

(c) Take n − 1 ones. Every block has a sum from 1 to n − 1, and none of these numbers is divisible by n.

**Grading:** (a) 1.5. (b) 3.5: the sums as objects 1, the remainders as boxes 1, s₀ included half a point, conclusion about the block 1. Without s₀ you have only n objects for n boxes, and the proof has a hole. (c) 1.

</details>

## Exercise 7 ★★★ Three calls and one sequence (6 points)

(a) T(1) = 1 and T(n) = 3 · T(n/2) + n for n = 2, 4, 8, …. Write the work per level for n = 8 and add it up.
(b) Prove by induction: T(2ᵏ) = 3ᵏ⁺¹ − 2ᵏ⁺¹ for all k ≥ 0. Give the order of growth as a power of n.
(c) a₀ = 1, a₁ = 4 and aₙ = 5aₙ₋₁ − 6aₙ₋₂ for n ≥ 2. Find a formula for aₙ and test it with a₃.

<details>
<summary>Solution and grading</summary>

(a) Level 0: 1 call of size 8, work 8. Level 1: 3 · 4 = 12. Level 2: 9 · 2 = 18. Level 3: 27 calls of size 1, work 27. Sum **65**.

(b) *Base* k = 0: 3 − 2 = 1 = T(1). ✓ *Step:* let k ≥ 1 and T(2ᵏ⁻¹) = 3ᵏ − 2ᵏ. Then T(2ᵏ) = 3(3ᵏ − 2ᵏ) + 2ᵏ = 3ᵏ⁺¹ − 2 · 2ᵏ = 3ᵏ⁺¹ − 2ᵏ⁺¹. ✓ ∎ For k = 3: 81 − 16 = 65, as in (a).
With k = log₂ n we have 3ᵏ = n^(log₂ 3). So T(n) = 3 · n^(log₂ 3) − 2n, which is Θ(n^(log₂ 3)), about n^1.585.

(c) Characteristic equation r² = 5r − 6, so r = 2 or r = 3. Then aₙ = α · 2ⁿ + β · 3ⁿ. From a₀: α + β = 1. From a₁: 2α + 3β = 4. So β = 2, α = −1, and **aₙ = 2 · 3ⁿ − 2ⁿ**. Recurrence: a₂ = 20 − 6 = 14, a₃ = 70 − 24 = 46. Formula: 2 · 27 − 8 = 46 ✓.

**Grading:** 2 points each. In (b) 1 point for the induction, 1 for the order. "Θ(n log n)" is the result for two calls and gets 0 for the order.

</details>
