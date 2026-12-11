# Proof portfolio: ten proofs of your own

> [Course Index](../README.md) | [Chapter 03](../03_Proof_Techniques.md) | [Chapter 04](../04_Induction_Variants.md) | [Final exam](../exam/final_exam.md)

| | |
| --- | --- |
| **What you hand in** | One file, `my_portfolio.md`, with ten numbered proofs, and a short reflection |
| **Time** | About 20 hours, best spread over weeks 5 to 16 |
| **Points** | 10 per proof, 100 in total. You pass with 60 points if no proof has fewer than 4 and at least three claims come from computer science. |
| **Rules** | You may use every definition and theorem of the course by name. Do not look the proof up. If somebody helped you, write down with which step. |
| **Tool** | [`test_claims.py`](test_claims.py) looks for counterexamples in small cases. It does not prove anything. |

You have read many proofs by now. Writing one is a different skill: nobody tells you the next line. The claims below are not proved anywhere else in this course. (For 2b, Chapter 04 gives the plan, but not the proof.)

## Work in this order for each claim

1. Write the claim with its quantifiers. What is given? What must be shown?
2. Test it on two or three small cases by hand. This often shows you why it is true.
3. Choose the method and write its frame: what you assume, and what you must reach.
4. Fill in the steps. Give a reason for each one.
5. Put it away for a day. Then read each line and ask: "From which earlier line does this follow?"
6. Change one assumption. Does the claim still hold? Write one sentence about it.

## The ten slots

Choose **one** claim per slot. Claims with (CS) come from computer science. You need at least three of them.

| Slot | Method | Choose one |
| --- | --- | --- |
| 1 | Weak induction | **1a.** 7 divides 8ⁿ − 1 for every n ≥ 0. **1b.** 2ⁿ ≥ n² for every n ≥ 4. |
| 2 | Strong induction | **2a.** A bar of chocolate has n ≥ 1 squares, arranged in a rectangle. One break cuts one piece along a line into two rectangles. However you break, you need exactly n − 1 breaks to get n single squares. **2b (CS).** Merge sort returns the elements in sorted order, for every array length. You may assume that `merge` is correct for two sorted inputs. |
| 3 | Structural induction | **3a (CS).** A non-empty binary tree in which every node has 0 or 2 children has one more leaf than it has inner nodes. **3b (CS).** Swapping the left and right child of every node does not change the height of a binary tree. |
| 4 | Contradiction | **4a.** log₂ 3 is irrational. **4b (CS).** Locks are numbered, and each thread requests locks only in increasing order. Then there is no circle of threads in which each waits for a lock that the next one holds. |
| 5 | Contradiction | **5a.** There are no positive integers x and y with x² − y² = 1. **5b (CS).** In a graph with positive edge weights, a shortest path from s to t visits no vertex twice. |
| 6 | Contrapositive | **6a.** For integers x and y: if x² · (y + 3) is even, then x is even or y is odd. **6b.** For positive real numbers: if x · y > 100, then x > 10 or y > 10. |
| 7 | Contrapositive | **7a (CS).** A class keeps the Java contract "equal objects have equal hash codes". If two objects have different hash codes, they are not equal. Say also why the converse is not guaranteed. **7b.** If A ∩ C is not a subset of B ∩ C, then A is not a subset of B. |
| 8 | Direct proof | **8a.** If a divides b and a divides c, then a divides b·x + c·y for all integers x and y. **8b (CS).** An array with n elements stores a heap, and the parent of index i is ⌊(i − 1)/2⌋ for 1 ≤ i < n. Then an index i with 1 ≤ i < n has the parent j exactly if i = 2j + 1 or i = 2j + 2. |
| 9 | Counterexample | Refute, and then repair the claim and prove or explain the repaired version. **9a (CS).** "Always taking the largest coin that fits gives the smallest number of coins, for every set of coins that contains 1." **9b.** "If a divides b·c, then a divides b or a divides c." |
| 10 | Counterexample | Refute and repair. **10a (CS).** "If server A has a higher success rate than server B on weekdays and also on weekends, then it has a higher rate overall." **10b.** "A graph in which every vertex has degree at least 2 is connected." |

Before you prove your claim, you can ask the tool to search for a counterexample:

```powershell
python test_claims.py 1b 9a
```

Expected output:

```text
1b   no counterexample in 197 cases. Evidence only, not a proof.
9a   refuted. Counterexample: coins (1, 3, 4), amount 6: greedy uses 3 coins, 2 are enough
```

The tool gives away the counterexamples for slots 9 and 10. Search for your own first.

## Rubric: ten points per proof

| Points | What is judged | Full points | No points |
| --- | --- | --- | --- |
| 1 | **The claim** | All variables have a domain and a quantifier. | "Show: 2ⁿ ≥ n²", with no word about n |
| 2 | **The frame** | The method is named, and the assumption and the goal fit this method. | The assumption is the claim itself, or the goal belongs to the converse. |
| 3 | **The steps** | Each line follows from a definition, an assumption or an earlier line, and says from which. | Gaps filled with "clearly" |
| 2 | **The key step** | The place where the proof could fail is visible. It is different for each method, see below. | The place is missing, or passed over in silence. |
| 1 | **The end** | All cases are covered, and the last line is the claim. | It stops after the calculation. |
| 1 | **The limit** | One sentence shows what happens if an assumption is changed. | Missing |

A proof that proves a different claim gets at most 3 points, however well it is written.

In slots 9 and 10, the last two points (the end and the limit) are for the repaired claim and its reason. A refutation without a repair gets at most 8 points.

**The key step for each method:**

| Method | Ask here |
| --- | --- |
| Induction | Where is the hypothesis used? Is its argument in the allowed range? Are there enough base cases? |
| Structural induction | Is every way to build an object covered? |
| Contradiction | Which two statements exclude each other? Was the negation formed correctly? |
| Contrapositive | Are both sides negated **and** swapped? |
| Direct proof | Where does the definition turn into an equation, and where back? |
| Counterexample | Does the example satisfy **all** assumptions, and was the conclusion calculated? |

## What a complete proof must contain

Open the line of your claim only after you have written your proof. These are checklists, not proofs.

<details>
<summary>Slots 1 to 4</summary>

- **1a** Base n = 0: 8⁰ − 1 = 0, and 7 divides 0. Step: 8ᵏ⁺¹ − 1 is written with 8ᵏ − 1, for example 8(8ᵏ − 1) + 7.
- **1b** Base n = 4 (not 0: for n = 3 the claim is false). Step: 2 · 2ᵏ ≥ 2k², and then a reason for 2k² ≥ (k + 1)². The reason must use k ≥ 4, or at least k ≥ 3.
- **2a** Base n = 1: no break is needed, 0 = 1 − 1. Step for n ≥ 2: look at the **first** break, whatever it is. It gives pieces with i and n − i squares, and both numbers are at least 1 and smaller than n. So the hypothesis applies to both. Total: 1 + (i − 1) + (n − i − 1).
- **2b** Bases: length 0 and 1. Step for n ≥ 2: both halves are **shorter than n**, which is why the hypothesis applies. "Sorted" also means that no element is lost or added.
- **3a** Base: one node is a leaf, so 1 = 0 + 1. Step: a root with two such trees. Leaves l₁ + l₂, inner nodes i₁ + i₂ + 1.
- **3b** Base: the empty tree or the single node, according to your definition of height. Step: height = 1 + max(left, right), max does not change when its arguments are swapped, and the hypothesis is used for **both** subtrees.
- **4a** log₂ 3 = p/q with integers and q ≥ 1. Since log₂ 3 > 0, also p ≥ 1. Then 2ᵖ = 3^q, one side is even, the other is odd.
- **4b** Suppose there is such a circle T₁, …, T_m. Tᵢ waits for a lock that Tᵢ₊₁ holds. Tᵢ₊₁ requested that lock before the one it waits for now. So the number of the lock waited for grows along the circle, and at the end a number is larger than itself.

</details>

<details>
<summary>Slots 5 to 8</summary>

- **5a** (x − y)(x + y) = 1, and x + y ≥ 2. Both factors are integers, so x + y divides 1. The limit: with y = 0 there is a solution, x = 1.
- **5b** Suppose a shortest path visits v twice. Cut out the part between the two visits. The rest is still a walk from s to t, and it is shorter because the part has at least one edge, and its weight is positive. The limit: with negative weights it is false.
- **6a** The negation of "x is even **or** y is odd" is "x is odd **and** y is even". Then x² is odd and y + 3 is odd, and a product of odd numbers is odd. The limit: with y + 2 instead of y + 3 the claim is false, for example x = 1, y = 2.
- **6b** Negation of "x > 10 or y > 10" is "x ≤ 10 **and** y ≤ 10". The step x · y ≤ 10 · y needs y > 0. The limit: x = y = −11.
- **7a** The contract is ∀a ∀b (a.equals(b) → same hash), and the claim is its contrapositive. The converse "same hash → equal" fails for `"Aa"` and `"BB"` in Java.
- **7b** Contrapositive: if A ⊆ B, then A ∩ C ⊆ B ∩ C. Take x in A ∩ C.
- **8a** b = a·m and c = a·n with two different letters. Then b·x + c·y = a(mx + ny).
- **8b** Both directions. 2j + 1 and 2j + 2 have the parent j. And if ⌊(i − 1)/2⌋ = j, then j ≤ (i − 1)/2 < j + 1, so i is 2j + 1 or 2j + 2. The limit: a child index can be n or larger. Then this child does not exist.

</details>

<details>
<summary>Slots 9 and 10</summary>

- **9a** A counterexample with both numbers of coins calculated. A repair, for example: "for coins where each value divides the next larger one, the greedy choice is optimal", with the idea of the proof: a best solution never contains enough small coins to replace them by one larger coin.
- **9b** For example a = 4, b = c = 2. Repair: a is a prime number (Euclid's lemma), or a and b have no common divisor greater than 1. You may quote this lemma.
- **10a** Numbers for both servers on both kinds of days, and the totals. The reason: the weights are different. Repair: both servers have the same number of requests on weekdays and the same number on weekends.
- **10b** For example two triangles. Repair: in a simple graph with n vertices, degree at least (n − 1)/2 everywhere is enough. Reason: two vertices without an edge between them have together at least n − 1 neighbours among the other n − 2 vertices, so they have a common one (pigeonhole).

</details>

## Two graded examples

Read both before you start. Grade the second one yourself before you open the answer.

### Example 1: ten points

> **Claim (CS).** Let h be an array with n ≥ 1 elements such that h[⌊(i − 1)/2⌋] ≥ h[i] for every i with 1 ≤ i < n. Then h[0] ≥ h[i] for every i with 0 ≤ i < n.
>
> **Proof** by strong induction on i.
> *Base i = 0:* h[0] ≥ h[0].
> *Step:* let 1 ≤ i < n, and assume h[0] ≥ h[j] for all j with 0 ≤ j < i. Let p = ⌊(i − 1)/2⌋. Since i ≥ 1, we have p ≥ 0. And p ≤ (i − 1)/2 < i. So 0 ≤ p < i, and the hypothesis gives h[0] ≥ h[p]. The assumption about h gives h[p] ≥ h[i]. Together h[0] ≥ h[i], because ≥ is transitive. ∎
>
> **Limit:** n ≥ 1 is needed, because otherwise there is no h[0]. The claim says nothing about the second largest element: it may be h[1] or h[2].

*Grading:* claim 1, frame 2 (strong induction, range of j written down), steps 3, key step 2 (**p < i and p ≥ 0 are checked**, so the hypothesis may be used), end 1, limit 1.

### Example 2: grade it yourself

> **Claim.** If n² is divisible by 4, then n is even.
>
> **Proof.** Let n be even. Then n = 2k. So n² = 4k², and this is divisible by 4. Clearly the claim follows. ∎

<details>
<summary>The grade</summary>

**2 of 10.** The proof starts with "n is even" and reaches "n² is divisible by 4". That is the **converse** of the claim. It is a correct proof of another statement, so it can get at most 3 points. The claim has no domain for n (0 of 1), the frame is wrong (0 of 2), the steps are correct for the converse (2 of 3), the key step is missing (0), the end is "clearly" (0), and the sentence about a changed assumption is missing (0).

*A repair by contrapositive:* let n be an odd integer, n = 2k + 1. Then n² = 4k² + 4k + 1 = 4(k² + k) + 1. This leaves remainder 1 when divided by 4, so n² is not divisible by 4. ∎

</details>

## Reflection

Write half a page at the end: which proof took longest, and at which step were you stuck? Which of your first versions had an error, and how did you find it? For one claim, what did the computer search show, and what did only the proof show?

## After you have graded yourself

You are a mild judge of your own proofs, because you know what you meant. Give two of them to somebody else, together with the rubric. If the other person gives at least 2 points fewer, read the difference line by line and improve the proof.
