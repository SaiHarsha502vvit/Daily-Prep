# Chapter 04 — Mathematical Induction

> **Course:** CSE101 Discrete Mathematics · **Unit:** 1 (Logic & Proof) · **Week:** 4
> **Prerequisites:** [Chapter 03 — Proof Techniques](03_Proof_Techniques.md)
> **Reading time:** ~3 hours · **Lab time:** ~3 hours

---

| | |
| --- | --- |
| **Why this matters** | A loop runs for arrays of every length, and you can only test some. Induction is the argument that covers all lengths with two steps of work. |
| **What you can do afterwards** | (1) prove a formula by ordinary induction; (2) recognise when you need strong induction and prove why it is allowed; (3) prove a property of trees by structural induction; (4) state and prove a loop invariant, including what follows when the loop ends; (5) find the broken step in a false induction |
| **You need** | [Chapter 02](02_Predicate_Logic_Quantifiers.md): ∀n P(n). [Chapter 03](03_Proof_Techniques.md): direct proof. |
| **Time and route** | About 4 hours reading, 4 hours practice. Core: sections 1–3 and 6. Section 4 is needed for trees and recursion. |
| **Verified on** | Formulas and the stamp table recomputed with Python 3.13 ([`check_claims.py`](labs/audit/check_claims.py)). Graded practice: [Lab 2](labs/LAB2_Proof_Or_Finite_Check.md). |

## Before you start

- **P(n) is a sentence,** not a number. "1 + … + n = n(n+1)/2" is P(n); the sum itself is not.
- **Proving an implication.** For the step you assume P(k) and derive P(k+1). You do not claim that P(k) is true.

## The big picture

You want P(n) for every n from some start on. The base case gives you the first one. The step gives you permission to go from any one to the next. Together they reach every n, and neither is enough alone.

```mermaid
flowchart LR
    B["Base: P(1) is proved"] -->|"step with k = 1"| P2["P(2)"]
    P2 -->|"step with k = 2"| P3["P(3)"]
    P3 -->|"step with k = 3"| P4["P(4)"]
    P4 -->|"and so on"| N["P(n) for every n"]
```

**How to read this diagram.** All arrows are the same proof, used with different k. Check the first arrow with special care: the horse proof works for every arrow except the one from 1 to 2.

---

## Why You're Here

Mathematical induction is the most-used proof technique in computer science. Every recursive algorithm's correctness, every loop invariant proof, every "this property is preserved by every operation" argument relies on it.

Most students learn induction as a TEMPLATE: "show base case, show inductive step, done." This works for textbook problems but FAILS in real engineering, because they don't understand WHY induction works. When the proof gets tricky (strong induction, structural induction), the template breaks and they're stuck.

This chapter teaches induction as a domino chain — a mechanism — so you can apply it to novel problems, including recursive data structures and program correctness.

---

## 1. The Domino Analogy — The Mechanism

You set up an infinite row of dominoes. To make them all fall:

1. **Base case:** Push the first domino over.
2. **Inductive step:** Ensure that if any domino k falls, it knocks over domino k+1.

If both conditions hold, ALL the dominoes fall.

**Why?** Push the first → it falls. Because domino 1 fell, domino 2 falls (by the inductive step). Because domino 2 fell, domino 3 falls. And so on, forever. Every specific domino n eventually falls because there's an unbroken chain from the first to the nth.

Mathematical induction is the mathematical formalization of this.

### The formal principle

To prove `∀n ≥ n₀. P(n)`:

1. **Base case:** Prove P(n₀).
2. **Inductive step:** Prove `∀k ≥ n₀. (P(k) → P(k+1))`.

If both hold, you've established P(n) for every n ≥ n₀.

**Why this works as a proof principle:** It's actually an AXIOM of the natural numbers (Peano axiom). The natural numbers ARE the set obtained by starting at 0 and repeatedly applying "successor." If you reach every natural number by starting at the first one and taking steps, then a property that holds at the start and survives every step holds everywhere you can get to.

---

## 2. Weak Induction — The Standard Template

"Weak" induction means the inductive step assumes P(k) — only the IMMEDIATELY PRECEDING case — to prove P(k+1).

### 2.1 Worked example: Sum of first n positive integers

**Claim:** For all n ≥ 1, 1 + 2 + ... + n = n(n+1)/2.

**Proof by induction on n.**

**Base case (n = 1):** The left side is just 1. The right side is 1(1+1)/2 = 1. Both equal 1. ✓

**Inductive step:** Assume the claim holds for some k ≥ 1 (the **inductive hypothesis**):
```
1 + 2 + ... + k = k(k+1)/2
```

Show it holds for k+1:
```
1 + 2 + ... + k + (k+1) = ?
```

Using the inductive hypothesis:
```
1 + 2 + ... + k + (k+1) = k(k+1)/2 + (k+1)
                       = (k+1) [k/2 + 1]
                       = (k+1)(k+2)/2
```

That's exactly the formula at n = k+1. ✓

By induction, the claim holds for all n ≥ 1. ∎

### 2.2 The structure to MEMORIZE (then forget)

Every weak-induction proof has this skeleton:

```
CLAIM: For all n ≥ n₀, P(n).

PROOF by induction.

BASE CASE: Verify P(n₀) directly.

INDUCTIVE STEP:
  Assume P(k) holds for arbitrary k ≥ n₀ (inductive hypothesis).
  We must show P(k+1) holds.
  [Algebra/reasoning using the inductive hypothesis.]
  Therefore P(k+1) holds.

CONCLUSION: By induction, P(n) holds for all n ≥ n₀. ∎
```

Memorize this until you don't have to think about it. Then start applying it to non-trivial problems where the algebra matters more than the structure.

### 2.3 In code: induction for loop invariants

Consider a loop:

```javascript
function sum(arr) {
  let total = 0;
  for (let i = 0; i < arr.length; i++) {
    total = total + arr[i];
  }
  return total;
}
```

**Invariant claim:** Each time the loop condition `i < arr.length` is tested, `total` is the sum of the first i elements, arr[0] + … + arr[i-1].

Why "the first i elements" and not "up to arr[i]"? Because this version also says something before the first iteration, and it covers the empty array.

| moment (arr = [4, 1, 7]) | i | elements added so far | total |
|---|---|---|---|
| before the first test | 0 | none | 0 |
| after one iteration | 1 | 4 | 4 |
| after two iterations | 2 | 4, 1 | 5 |
| after three iterations | 3 | 4, 1, 7 | 12 |

**Base:** before the first test i = 0 and total = 0, the sum of no elements. ✓

**Inductive step:** suppose the invariant holds at a test with i = k, and the loop body runs. Then total becomes (arr[0] + … + arr[k-1]) + arr[k], and i becomes k + 1. That is the invariant for i = k + 1. ✓

**What follows at the end:** the loop stops when i = arr.length (i grows by 1 each time, so it gets there: that is the termination argument). The invariant then says that total is the sum of the first arr.length elements, so of all of them. For an empty array the loop body never runs and the answer is 0, which is right.

Every "this loop is correct" argument is induction over iteration count. The inductive hypothesis is your **loop invariant**.

---

## 3. Strong Induction — Assuming All Previous Cases

In some proofs, P(k+1) doesn't follow from P(k) alone. You need to assume P(j) for all j ≤ k. This is **strong induction**.

### 3.1 The mechanism

To prove `∀n ≥ n₀. P(n)`:

1. **Base cases:** Prove P(n₀), P(n₀+1), …, P(m). How many you need depends on how far back the step reaches. Often one is enough, and then m = n₀.
2. **Inductive step:** Prove that for every k ≥ **m** (the last base case): if P(n₀), P(n₀+1), …, P(k) all hold, then P(k+1) holds.

The two parts must meet. In the next example the base cases are 12, 13, 14, 15, so m = 15, and the step is proved for k ≥ 15.

The strong inductive hypothesis is more powerful — you can use ANY previous case, not just the one right before.

### 3.2 Worked example: every integer ≥ 12 cents can be made with 4¢ and 5¢ stamps

**Claim:** For every n ≥ 12, there exist non-negative integers a, b such that 4a + 5b = n.

**Strong induction proof.**

**Base cases:**
- n = 12: 4(3) + 5(0) = 12. ✓
- n = 13: 4(2) + 5(1) = 13. ✓
- n = 14: 4(1) + 5(2) = 14. ✓
- n = 15: 4(0) + 5(3) = 15. ✓

**Inductive step:** Assume the claim holds for all integers from 12 up to some k ≥ 15. Show it holds for k+1.

Consider k - 3 ≥ 12 (since k ≥ 15). By the inductive hypothesis, there exist a, b ≥ 0 such that k - 3 = 4a + 5b.

Then:
```
k + 1 = (k - 3) + 4 = 4a + 5b + 4 = 4(a + 1) + 5b
```

So with a+1 and b stamps, we make k+1. ✓

By strong induction, the claim holds for all n ≥ 12. ∎

### 3.3 Why we needed FOUR base cases

To make k + 1 cents we used the solution for k − 3 cents and added one 4¢ stamp. From k + 1 that is **four** steps back: 16 uses 12, 17 uses 13, 18 uses 14, 19 uses 15, 20 uses 16, and so on.

If our base cases only covered n = 12, then when proving n = 13, 14, 15, the step would have to use 9, 10 and 11, which are below 12. (And 11 cents cannot be made at all.) We needed enough base cases to "feed" the inductive step until it could lift off on its own.

**Lesson:** strong induction often needs MULTIPLE base cases. Count how far back your inductive step reaches and prove that many bases.

### 3.4 Why may we assume all earlier cases? A proof

Strong induction looks like cheating: we assume more. It is ordinary induction applied to a different statement.

1. Let Q(n) be the statement "P(j) holds for every j with n₀ ≤ j ≤ n".
2. *Base:* Q(m) says P(n₀), …, P(m). The base cases proved exactly these.
3. *Step:* let k ≥ m and assume Q(k), so P(n₀), …, P(k) hold. The strong step gives P(k+1). Together with Q(k) this is Q(k+1).
4. By ordinary induction, started at m, Q(n) holds for all n ≥ m. And Q(n) contains P(n), and also P(n₀), …, P(m). So P(n) holds for all n ≥ n₀. ∎

So both principles prove the same theorems. Strong induction saves you from inventing Q.

### 3.5 When strong induction is the natural choice

Reach for it when:
- The inductive step naturally references different "previous" cases depending on the value (e.g., Fibonacci where F(n) = F(n-1) + F(n-2))
- Divide-and-conquer algorithms where merge-sort's correctness uses the hypothesis on n/2, not n-1
- Number-theoretic claims about prime factorization

---

## 4. Structural Induction — Induction on Recursive Data

When you have a recursively-defined structure (trees, lists, expressions), you can use induction over the **structure** itself, not over numbers.

### 4.1 The mechanism

For a recursively defined set of structures:
1. **Base case:** Prove P holds for the "atomic" (smallest) structures.
2. **Inductive step:** Prove that if P holds for the substructures, P holds for the whole.

### 4.2 Worked example: binary tree height bound

**Recursive definition of the trees we use here** (every inner node has exactly two children; such trees are called *full*):
- Atomic: a single leaf is a binary tree of height 0.
- Recursive: if L and R are binary trees, then `Node(L, R)` is a binary tree whose height is 1 + max(height(L), height(R)).

**Claim:** A binary tree of height h has at most 2^(h+1) - 1 nodes.

**Proof by structural induction.**

**Base case:** A leaf has height 0 and contains 1 node. 2^(0+1) - 1 = 1. ✓

**Inductive step:** Consider Node(L, R) where L has height h_L and R has height h_R. By inductive hypothesis:
- L has at most 2^(h_L + 1) - 1 nodes
- R has at most 2^(h_R + 1) - 1 nodes

The total nodes in Node(L, R):
```
1 + nodes(L) + nodes(R)
≤ 1 + (2^(h_L + 1) - 1) + (2^(h_R + 1) - 1)
= 2^(h_L + 1) + 2^(h_R + 1) - 1
```

The height of Node(L, R) is h = 1 + max(h_L, h_R), so h_L ≤ h - 1 and h_R ≤ h - 1.

Therefore:
```
2^(h_L + 1) ≤ 2^h
2^(h_R + 1) ≤ 2^h
```

So:
```
1 + nodes(L) + nodes(R) ≤ 2^h + 2^h - 1 = 2^(h+1) - 1
```

That's exactly the bound for height h. ✓

By structural induction, every binary tree of height h has at most 2^(h+1) - 1 nodes. ∎

### 4.3 Where structural induction lives in code

Every recursive function's correctness proof is structural induction:
- Tree traversal: base = leaf (or null), inductive = combine left + right subtree results
- List processing: base = empty list, inductive = head + recursive call on tail
- Expression evaluation: base = literal, inductive = combine subexpressions

When you write a recursive function and want to prove it correct, structural induction is your tool.

---

## 5. When Induction Fails — The Off-by-One Trap

Induction's mechanism is bulletproof IF you prove the base case AND the inductive step correctly. Most failures come from a subtle bug in the inductive step.

### 5.1 The classic horses fallacy

**Claim:** All horses are the same color.

**"Proof":**
- Base: 1 horse. It has the same color as itself. ✓
- Inductive step: Suppose any group of k horses are the same color. Take a group of k+1 horses. Remove one — the remaining k are same color (hypothesis). Put it back, remove a different one — those k are same color too. Since both subgroups share horses, all k+1 horses are the same color.

The conclusion is wrong, because horses come in many colors. So the proof has a bug. WHERE?

**The bug:** the inductive step from k = 1 to k = 2.

When k = 1, the group has 2 horses. The "two subgroups of 1 horse" each contain a SINGLE horse, and these singletons DON'T OVERLAP (no shared horse). The argument "both subgroups share horses, so they're the same color" requires the subgroups to overlap. For k ≥ 2, the subgroups overlap in k-1 horses, so transitivity works. For k = 1, no overlap — the argument breaks at this boundary.

**Lesson:** Always verify the inductive step holds at the boundary cases. A common bug pattern: "this step works for k ≥ 2" but the base is k = 1, leaving k = 1 → k = 2 unproven.

### 5.2 The base case must MATCH

A common error: prove a base case that's not the one you need.

**Bad:** "Claim: for all n ≥ 5, 2ⁿ > n². Proof: base case n = 1: 2 = 2 > 1 = 1². ✓ Inductive step: ..."

But we only need n ≥ 5, and the base case should be at n = 5: 2⁵ = 32 > 25 = 5² ✓. Verifying at n = 1 doesn't address the actual claim range.

This bug is sneaky: the proof "looks" right because the structure is correct. Always match base cases to the actual quantifier range.

### 5.3 The inductive step must be GENERAL

The inductive step must hold for an ARBITRARY k in the range. If your proof depends on a specific k (or only a finite set), it's not general.

**Bad:** "Inductive step: for k = 3, P(3) → P(4) holds because ... [specific argument]. So P(n) holds for all n ≥ 3."

NO — you proved one specific step. You need to prove the step for ARBITRARY k ≥ 3 simultaneously. A general algebraic manipulation that works for all k, not a calculation for k = 3.

---

## 6. Induction in Algorithm Correctness

Every recursive algorithm's correctness is a structural-induction proof.

### 6.1 Binary search correctness

```javascript
function bsearch(arr, target, lo, hi) {
  if (lo > hi) return -1;
  const mid = Math.floor((lo + hi) / 2);
  if (arr[mid] === target) return mid;
  if (arr[mid] < target) return bsearch(arr, target, mid + 1, hi);
  return bsearch(arr, target, lo, mid - 1);
}
```

**Precondition:** `arr` is sorted in increasing order. Without it the claim is false: `bsearch([3, 1, 2], 3, 0, 2)` looks at 1, goes right, looks at 2, goes right, and returns -1, although 3 is there.

**Claim:** If `target` is in `arr` within range [lo, hi], `bsearch` returns an index where `arr[index] === target`. Otherwise it returns -1.

**Proof by strong induction on the range size `hi - lo + 1`.**

**Base (range size 0, i.e., lo > hi):** Empty range. Target can't be there. Return -1. ✓

**Inductive step:** Assume correctness for all range sizes smaller than n. Consider a range of size n.

Compute mid. Three cases:
1. `arr[mid] === target`: return mid. Correct.
2. `arr[mid] < target`: because `arr` is sorted, everything at or left of mid is at most arr[mid], so smaller than target. Target (if present) must be in [mid+1, hi], a range of size n - (mid - lo + 1) < n. By IH, the recursive call is correct.
3. `arr[mid] > target`: similar reasoning for [lo, mid-1], range size < n. Correct by IH.

The cases exhaust all possibilities. ✓

By strong induction, bsearch is correct on all ranges. ∎

This proof structure is the SAME as the textbook structural induction proof. Algorithm correctness = induction.

### 6.2 Merge sort termination + correctness

For merge sort, you'd prove:
- **Termination:** The recursion always reaches the base case (array of size ≤ 1).
- **Correctness:** The result is sorted **and** holds the same elements as before, each as often as before. (A function that overwrites the array with zeros also produces a sorted array.)

Both use strong induction on the array size. Termination because each recursive call is on a strictly smaller array. Correctness because merge of two sorted halves is sorted (a small lemma), combined with the inductive hypothesis on the halves.

This is why "prove your algorithm is correct" is a sensible interview question — the answer is always an induction proof on the recursive structure.

---

## Section Challenge

> **Part 1:** Prove by induction that 1³ + 2³ + 3³ + ... + n³ = (n(n+1)/2)². (Note: the right side is the SQUARE of the sum 1 + 2 + ... + n.)
>
> **Part 2:** Find the bug in this "proof" that every group of n people has the same age:
>
> "Proof: Base: 1 person has the same age as themselves. Inductive step: assume any group of k people have the same age. Take a group of k+1 people. Order them by age. The first k have the same age (hypothesis). The last k also have the same age (hypothesis). Therefore all k+1 have the same age. ∎"

<details>
<summary>Answers with full derivations</summary>

```
═══════════════════════════════════════════════════════════
PART 1: Sum of cubes equals square of the sum

CLAIM: For all n ≥ 1, 1³ + 2³ + ... + n³ = (n(n+1)/2)².

PROOF by induction on n.

BASE (n = 1):
  Left:  1³ = 1
  Right: (1(1+1)/2)² = 1² = 1
  Equal. ✓

INDUCTIVE STEP:
  Assume 1³ + 2³ + ... + k³ = (k(k+1)/2)² for some k ≥ 1.
  Show 1³ + 2³ + ... + k³ + (k+1)³ = ((k+1)(k+2)/2)².

  Add (k+1)³ to both sides of the hypothesis:
    Left side of claim at k+1:
    1³ + 2³ + ... + k³ + (k+1)³ = (k(k+1)/2)² + (k+1)³

  Factor (k+1)² from the right:
    = (k+1)² · [k²/4 + (k+1)]
    = (k+1)² · [(k² + 4(k+1)) / 4]
    = (k+1)² · [(k² + 4k + 4) / 4]
    = (k+1)² · [(k+2)² / 4]
    = ((k+1)(k+2)/2)²

  That's the right-hand side of the claim at n = k+1. ✓

CONCLUSION: By induction, the formula holds for all n ≥ 1. ∎

INTUITION:
  This is a remarkable identity: the sum of the first n cubes equals
  the SQUARE of the sum of the first n positive integers. Often stated
  as:    1³ + 2³ + ... + n³ = (1 + 2 + ... + n)²

  Both sides equal (n(n+1)/2)².

═══════════════════════════════════════════════════════════
PART 2: The "all people same age" fallacy

THE STRUCTURE:
  Base: 1 person, one age. ✓
  Inductive step claims: "Order the k+1 people. First k same age (hypothesis).
                          Last k same age (hypothesis). So all same age."

THE BUG: Same as the horses fallacy.

The inductive step argues that the "first k" and "last k" subgroups must
overlap, so transitivity gives "all k+1 same age." This argument WORKS
for k ≥ 2 (because then the overlap contains at least k-1 ≥ 1 people).

But for k = 1, the inductive step goes from 1 person to 2 people:
  - "First 1 person same age as themselves": true, there is only 1 person.
  - "Last 1 person same age as themselves": true for the same reason.
  - "Both subgroups share people" — FALSE. The first 1 person and the
    last 1 person are DIFFERENT people in a group of 2.

The transitivity argument requires the subgroups to SHARE at least one
person. For k = 1 → k+1 = 2, no sharing → no transitivity → the
inductive step fails.

Since the inductive step fails at k = 1, the chain BREAKS THERE. The
proof has a gap from 1 to 2, so it doesn't establish the universal claim.

THE LIFE LESSON:
  When verifying an inductive proof:
  1. Verify the base case is the SMALLEST claim you need.
  2. Verify the inductive step at the boundary — does it actually work for k = 1?
  3. If the inductive step has any "WLOG" or "by symmetry" claim, check
     the symmetry actually holds.

THIS BUG IN PRODUCTION:
  Real algorithm correctness proofs often hide this bug:

  "The greedy choice is optimal. Proof: assume it is optimal for k items, then
  for k + 1 items ..."

  Check the step on the smallest instances by hand: from 0 to 1 item, from 1
  to 2. If the step silently needs "there are two items to compare", it says
  nothing about an instance with one.
```

</details>

---

## Practice Problems

1. Prove by induction: 2 + 4 + 6 + ... + 2n = n(n+1).
2. Prove by induction: for all n ≥ 1, n < 2ⁿ.
3. Prove by induction: 1 + 2 + 4 + ... + 2ⁿ = 2^(n+1) - 1.
4. Prove by strong induction: every integer n ≥ 2 has a prime factorization. (Note: this is the existence half of the Fundamental Theorem of Arithmetic.)
5. A *perfect* binary tree is a full binary tree in which all leaves have the same depth. Prove that a perfect binary tree of height h has EXACTLY 2^(h+1) - 1 nodes. Then show with one example that "full" alone is not enough.

<details>
<summary>Worked answers</summary>

**1.** *Base* n = 1: 2 = 1 · 2. ✓ *Step:* assume 2 + 4 + … + 2k = k(k + 1). Add 2(k + 1): k(k + 1) + 2(k + 1) = (k + 1)(k + 2). ✓ ∎

**2.** *Base* n = 1: 1 < 2. ✓ *Step:* assume k < 2ᵏ with k ≥ 1. Then k + 1 ≤ k + k = 2k < 2 · 2ᵏ = 2^(k+1). (The first step uses k ≥ 1.) ✓ ∎

**3.** *Base* n = 0: 1 = 2¹ − 1. ✓ *Step:* assume 1 + 2 + … + 2ᵏ = 2^(k+1) − 1. Add 2^(k+1): 2 · 2^(k+1) − 1 = 2^(k+2) − 1. ✓ ∎

**4.** P(n): n is a product of one or more primes. *Base* n = 2: 2 is prime. ✓ *Strong step:* let n ≥ 3 and assume P(j) for all j with 2 ≤ j < n. If n is prime, we are done. If not, n = a · b with 2 ≤ a, b < n. By the hypothesis a and b are products of primes, so n is too. ✓ ∎ (Ordinary induction gets stuck here: knowing a factorisation of n − 1 says nothing about n.)

**5.** *Base* h = 0: one node, 2¹ − 1 = 1. ✓ *Step:* a perfect tree of height h + 1 is a root with two perfect trees of height h: all leaves at the same depth means both subtrees have all their leaves at depth h. So it has 1 + 2 · (2^(h+1) − 1) = 2^(h+2) − 1 nodes. ✓ ∎ *Full is not enough:* a root whose left child is a leaf and whose right child has two leaves is full, has height 2, and has 5 nodes, not 7.

</details>

---

## Practice: change one assumption

Try each one before you open the answer. Each answer names the step that earns the credit.

**Problem 4.1** **Predict first:** from which n on is n! > 2ⁿ? Prove it. **Then start the induction at n = 1** and say what breaks.

<details>
<summary>Worked answer</summary>

n = 1, 2, 3 give 1 < 2, 2 < 4, 6 < 8. n = 4 gives 24 > 16. *Claim for n ≥ 4. Base:* 24 > 16 ✓. *Step:* assume k! > 2ᵏ with k ≥ 4. Then (k+1)! = (k+1) · k! > (k+1) · 2ᵏ ≥ 2 · 2ᵏ = 2ᵏ⁺¹. ✓ ∎ *Start at 1:* the step is fine for every k ≥ 1, but the base is false: 1 > 2. Nothing is proved. *Credit:* the base at 4, and the remark that a correct step alone proves nothing.

</details>

**Problem 4.2** **Change the stamps:** 3 cents and 5 cents. From which amount on can you make everything? Prove it with strong induction.

<details>
<summary>Worked answer</summary>

7 cannot be made: 7 − 5 = 2 and 7 − 0 = 7 are not multiples of 3. *Claim:* every n ≥ 8 can. *Base cases:* 8 = 3 + 5, 9 = 3 · 3, 10 = 5 + 5. *Step:* let k ≥ 10 and assume it for 8, …, k. Then k + 1 − 3 = k − 2 ≥ 8, so k − 2 can be made; add one 3-cent stamp. ∎ *Credit:* three base cases, because the step reaches back three.

</details>

---

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| In the step we assume what we want to prove. | We assume P(k) for one arbitrary k and prove P(k+1). The claim is ∀n P(n). |
| The base case is a formality. | "n = n + 1" survives the step (add 1 on both sides) and fails at every base. |
| Strong induction proves more than ordinary induction. | Both prove the same theorems. Strong induction lets you use all earlier cases without extra words. |
| A loop invariant is true because the loop ends correctly. | The other way round: the invariant plus the stop condition gives the result. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Base case** | the first value(s), proved directly |
| **Inductive hypothesis** | the assumption P(k), or P(n₀) … P(k) in strong induction |
| **Inductive step** | the proof of P(k+1) from the hypothesis |
| **Structural induction** | induction along the way an object is built |
| **Loop invariant** | a statement that is true at every test of the loop condition |
| **Termination** | the separate proof that the loop stops |

## Self-test

Answer first, then open the answers.

1. P(n) is proved for n = 5, and the step for every k ≥ 5. For which n is P(n) proved?
2. The step proves P(k+2) from P(k). Which base cases do you need for all n ≥ 0?
3. What is wrong with the base case "for n = 1 the formula looks right"?
4. Why can the stamp proof not start at 11?
5. A loop has the invariant "total is the sum of the first i elements" and stops with i = n. What follows?
6. A function keeps its invariant but never ends. Is it correct?

<details>
<summary>Answers with reasons</summary>

1. For every n ≥ 5. Nothing is said about n < 5.
2. Two: P(0) and P(1). With P(0) alone you reach only the even numbers.
3. It must be calculated: left side 1, right side 1·2/2 = 1.
4. 11 cannot be made from 4 and 5. And the step needs four neighbouring base cases: 12, 13, 14, 15.
5. total is the sum of the first n elements, so of all of them.
6. Only partly: if it ended, the result would be right. Termination needs its own argument, for example a quantity that shrinks.

</details>

**The chapter on one page.**

- Write P(n) as a full sentence.
- Base: calculate.
- Step: "Let k ≥ n₀ and assume P(k)." Mark the place where you use it.
- Check the step for the smallest k by hand.

---

## Connections

- **Chapter 09 — Pigeonhole:** existence proofs sometimes use induction; sometimes pigeonhole is cleaner.
- **Chapter 10 — Recurrences:** unrolling a recurrence suggests a formula; induction proves it.
- `03_Algorithms/A1_Correctness_Proofs.md` — loop invariants are weak induction in disguise.
- `03_Algorithms/03a_Recursion_Internals.md` — every recursive algorithm's correctness is a structural induction proof.
- `02_Data_Structures/A1_DS_Correctness_Invariants.md` — preserving DS invariants under every operation is an induction over operation sequences.

**Next:** [Chapter 05 Sets & Operations](05_Sets_Operations.md)

---

> [< Previous: 03 Proof Techniques](03_Proof_Techniques.md) | [Course Index](README.md) | [Next → 05 Sets & Operations](05_Sets_Operations.md)
