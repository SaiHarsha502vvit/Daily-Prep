# Homework 5: Graphs and Boolean algebra

> [Course Index](../README.md) | [Chapter 11](../11_Graph_Theory_Foundations.md) | [Chapter 12](../12_Boolean_Algebra_Circuits.md) | [Final exam](../exam/final_exam.md)

| | |
| --- | --- |
| **Points** | 40. From 20 points on the sheet counts as passed. |
| **Time** | 4 hours, by hand |
| **How to grade yourself** | Answer first, then compare line by line. "It is possible" needs an example. "It is impossible" needs a reason that covers every graph. |
| **Checked by** | [`check_sheets.py`](check_sheets.py): all small cases by listing |

## Exercise 1 ★ Which degrees are possible? (5 points)

Is there a simple graph with these degrees? Draw one or give a reason. (a) 3, 3, 2, 2. (b) 3, 3, 3, 3, 3. (c) 4, 1, 1, 1, 1. (d) 3, 3, 3, 1. (e) What does (d) show about the rule "the sum of the degrees is even"?

<details>
<summary>Solution and grading</summary>

(a) Yes: a square with one diagonal.
(b) No: the sum is 15, and it must be twice the number of edges.
(c) Yes: one vertex in the middle and four around it.
(d) No. There are 4 vertices. A vertex of degree 3 is joined to all others. Three vertices have degree 3, so the fourth is joined to all three and has degree 3, not 1.
(e) The sum 10 is even, but there is no such graph. An even sum is **necessary** and not **sufficient**.

**Grading:** 1 point each. For (d) "I could not draw it" gets 0.

</details>

## Exercise 2 ★★ A build plan (6 points)

A project has six tasks. An arrow means "must be finished before": A → C, B → C, C → D, B → E, D → F, E → F.

(a) Give one valid order. (b) How many valid orders are there? (c) Each task takes one day, and any number of tasks may run at the same time. How many days are needed, and why not fewer? (d) Somebody adds F → B. Give a certificate that no valid order exists.

<details>
<summary>Solution and grading</summary>

(a) For example A, B, C, D, E, F.
(b) A and B come before C, C before D, and F is last. Only the place of E is open: anywhere after B and before F.
*Order A B C D:* E after B, after C or after D, 3 ways. *Order B A C D:* E after B, A, C or D, 4 ways. Together **7**.
(c) **4** days: day 1 A and B, day 2 C and E, day 3 D, day 4 F. Not fewer, because A → C → D → F is a chain of 4 tasks, and no two tasks of a chain can run on the same day.
(d) A directed cycle: B → E → F → B. (Also B → C → D → F → B.) B would have to be finished before E, E before F, and F before B, so B before itself.

**Grading:** (a) 1, (b) 2, (c) 2: one for the plan, one for the chain. (d) 1. A vertex that is not on the cycle, such as A, must not be in the certificate.

</details>

## Exercise 3 ★★ Too many edges for a forest (5 points)

(a) Prove: a simple graph with n ≥ 3 vertices and at least n edges contains a cycle. You may use that a tree with m vertices has m − 1 edges.
(b) Is the converse true: does a graph with a cycle always have at least n edges?

<details>
<summary>Solution and grading</summary>

(a) Contrapositive: we show that a graph without a cycle has fewer than n edges. Let it have c connected pieces with n₁, …, n_c vertices. Each piece is connected and has no cycle, so it is a tree and has nᵢ − 1 edges. The total is (n₁ − 1) + … + (n_c − 1) = n − c. Since c ≥ 1, this is at most n − 1. ∎
(b) No. A triangle and two single vertices: 5 vertices, 3 edges, one cycle.

**Grading:** (a) 3.5: contrapositive 1, pieces are trees 1, sum 1, c ≥ 1 half a point. (b) 1.5. If you treat only connected graphs in (a), you lose 1.5 points.

</details>

## Exercise 4 ★★ A timetable (6 points)

Exams are vertices, and an edge means that a student takes both. Algorithms, Databases, Operating Systems, Networks and Security form a cycle in this order. Maths conflicts with all five.

(a) Give a timetable with 4 slots. (b) Prove that 3 slots are not enough. (c) The student who takes Security and Algorithms leaves the course, so this one edge disappears. How many slots are needed now?

<details>
<summary>Solution and grading</summary>

(a) Slot 1 Algorithms, Operating Systems. Slot 2 Databases, Networks. Slot 3 Security. Slot 4 Maths. Check all 10 edges: five on the cycle, five at Maths.
(b) Suppose 3 slots are enough. Maths has one of them, and no other exam may use it. So the five others use only 2 slots. But they form a cycle of length 5, and an odd cycle has no colouring with 2 colours: walking round, the slots alternate 1, 2, 1, 2, 1, and the last and the first are in conflict. ∎
(c) **3**. The five exams now form a path, and 2 slots are enough: Algorithms, Operating Systems and Security in one, Databases and Networks in the other. Maths needs a third. Fewer than 3 is impossible, because Maths, Algorithms and Databases are all in conflict with each other.

**Grading:** (a) 2, (b) 2, (c) 2 (1 for the timetable, 1 for the lower bound). "Every attempt with 3 slots failed" is no proof unless you tried *all* attempts.

</details>

## Exercise 5 ★★ An alarm (6 points)

The alarm is on if the door is open (D) and it is night (N) or no key is present (¬K): f = D ∧ (N ∨ ¬K).

(a) Write the truth table and the sum of products. (b) Simplify the sum of products with laws to an expression with at most 3 letters. (c) Build f with NAND gates only. Use at most 4.

<details>
<summary>Solution and grading</summary>

(a) If D = 0, f = 0 in all four rows. The rows with D = 1:

| D | N | K | f | minterm |
| --- | --- | --- | --- | --- |
| 1 | 0 | 0 | 1 | D·N̄·K̄ |
| 1 | 0 | 1 | 0 | |
| 1 | 1 | 0 | 1 | D·N·K̄ |
| 1 | 1 | 1 | 1 | D·N·K |

f = D·N̄·K̄ + D·N·K̄ + D·N·K.

(b) Use the middle term twice (idempotence, X = X + X): f = (D·N̄·K̄ + D·N·K̄) + (D·N·K̄ + D·N·K) = D·K̄·(N̄ + N) + D·N·(K̄ + K) = D·K̄ + D·N = D·(N + K̄).

(c) By De Morgan, X + Y = NAND(X̄, Ȳ). With X = D·N and Y = D·K̄: X̄ = NAND(D, N) and Ȳ = NAND(D, K̄). K̄ = NAND(K, K). So
f = NAND( NAND(D, N), NAND(D, NAND(K, K)) ): 4 gates.

**Grading:** 2 points each. In (b) the double use of a term needs its law. In (c) half of the points for a correct circuit with more gates.

</details>

## Exercise 6 ★★ Permissions in bits (6 points)

READ = 1, WRITE = 2, EXECUTE = 4, ADMIN = 8. A user has p = 7.

(a) Write p in binary. Calculate `p & ~WRITE`, `p | ADMIN` and `p ^ READ` in binary and decimal.
(b) A page needs READ and ADMIN. The code says `if ((p & (READ | ADMIN)) != 0)`. What happens for p = 7, and what is the correct test?
(c) Somebody removes WRITE with `p ^ WRITE`, "because it worked in the test". Prove that it is the same as `p & ~WRITE` if and only if the user has WRITE.

<details>
<summary>Solution and grading</summary>

(a) p = 0111. `p & ~WRITE` = 0101 = 5. `p | ADMIN` = 1111 = 15. `p ^ READ` = 0110 = 6.
(b) READ | ADMIN = 1001. 0111 & 1001 = 0001, not zero, so the page opens without ADMIN. Correct: `(p & needed) == needed`. Here 0001 ≠ 1001, so access is refused.
(c) Both expressions leave all other bits as they are: x ^ 0 = x and x & 1 = x. Look at the WRITE bit w. `p & ~WRITE` gives w & 0 = 0. `p ^ WRITE` gives w ^ 1 = 1 − w. They are equal exactly if 1 − w = 0, that is w = 1. ∎ If the user does not have WRITE, `^` grants it.

**Grading:** 2 points each. (c) 1 point for the WRITE bit, 1 for the other bits. The example p = 5 shows only that they *can* differ.

</details>

## Exercise 7 ★★★ The longest path (6 points)

Let G be a finite simple graph with at least one vertex, in which every vertex has degree at least k, with k ≥ 2.

(a) Take a longest path v₀, v₁, …, v_m (no repeated vertex). Show that all neighbours of v₀ are on this path.
(b) Conclude that G contains a cycle with at least k + 1 vertices.
(c) Where did you use that G is finite? Give an infinite graph with all degrees 2 and no cycle.

<details>
<summary>Solution and grading</summary>

(a) Suppose v₀ has a neighbour w that is not on the path. Then w, v₀, v₁, …, v_m is a path with one more vertex. That contradicts "longest". ∎
(b) v₀ has at least k neighbours, and all are among v₁, …, v_m. Let vⱼ be the neighbour with the largest index. The k neighbours have k different indices, all from 1 to j, so j ≥ k. Then v₀, v₁, …, vⱼ and back to v₀ is a cycle: neighbouring vertices on the path are joined, and vⱼ is joined to v₀. It has j + 1 ≥ k + 1 vertices. Since k + 1 ≥ 3, it is a real cycle. ∎
(c) In "take a longest path". In a finite graph a path has at most |V| vertices, so a longest one exists. Infinite example: the vertices are all integers, and n is joined to n + 1. Every degree is 2, there is no cycle, and no path is longest.

**Grading:** 2 points each. In (b) the choice of the neighbour with the *largest* index is worth 1 point. With an arbitrary neighbour you get a cycle but not its length.

</details>
