# Chapter 10 — Recurrence Relations

> [< Previous: 09 Pigeonhole Principle](09_Pigeonhole_Principle.md) | [Course Index](README.md) | [Next → 11 Graph Theory Foundations](11_Graph_Theory_Foundations.md)

---

| | |
| --- | --- |
| **Why this matters** | A recursive function describes its own running time: the time for n is the time for the smaller calls plus some work. Solving that equation tells you whether it finishes today. |
| **What you can do afterwards** | (1) read a recurrence off a recursive function, for its running time and for its result; (2) solve it by unrolling and prove the solution by induction; (3) explain the three cases of the Master Theorem by the work per level; (4) solve linear recurrences with the characteristic equation, also with a double root; (5) say why dynamic programming helps |
| **You need** | [Chapter 04](04_Induction_Variants.md): induction. Logarithms: 2ᵏ = n ⇔ k = log₂ n. Θ and O as "same growth" and "at most this growth". |
| **Time and route** | About 4 hours reading, 5 hours practice. Core: method 1, the level table of method 2, the table of common recurrences. Deep dives: the proof of the Master Theorem, method 3. |
| **Verified on** | Call counts and values recomputed by running the recurrences with Python 3.13 ([`check_claims.py`](labs/audit/check_claims.py)). Graded practice: [Lab 4](labs/LAB4_Counting_Pigeonhole_Recurrences.md). |

## Before you start

- **Induction** turns a guessed formula into a proved one ([Chapter 04](04_Induction_Variants.md)).
- **Geometric sum.** 1 + r + … + rᴸ = (rᴸ⁺¹ − 1)/(r − 1) for r ≠ 1. For 0 < r < 1 it stays below 1/(1 − r).
- **Logarithm.** log₂ n says how often you can halve n until you reach 1: 8 → 4 → 2 → 1, three times.

## The big picture

Draw the calls as a tree. The top does the work for n, the next level for the smaller pieces, down to the base cases. Add up the work level by level. Either the top dominates, or the bottom, or all levels cost the same.

```mermaid
flowchart LR
    C["Recursive code"] -->|"count one call"| R["Recurrence with base case"]
    R -->|"unroll or add levels"| G["Guess a formula"]
    G -->|"induction"| P["Proved solution"]
    R -->|"form aT of n/b plus f"| M["Master Theorem"]
    M --> P
```

**How to read this diagram.** The middle path works for every recurrence in this chapter. The Master Theorem is a shortcut for one family. In both cases the first arrow is where most mistakes happen: count what one call does, not what it returns.

---

## The Problem Recurrences Solve

You're analyzing a recursive function:

```java
void mergeSort(int[] arr, int left, int right) {
    if (left >= right) return;          // base case: O(1)
    int mid = left + (right - left) / 2;
    mergeSort(arr, left, mid);          // recurse on left half
    mergeSort(arr, mid+1, right);       // recurse on right half
    merge(arr, left, mid, right);       // merge two halves: O(n)
}
```

"How long does this take?" You immediately know:
- It splits n into 2 halves: 2 subproblems of size n/2.
- It does O(n) work to merge.

This gives you: **T(n) = 2T(n/2) + n**

That's a **recurrence relation** — a formula that defines T(n) in terms of T at smaller inputs. To get an explicit formula or a bound (like T(n) = O(n log n)), you need to SOLVE it.

(For odd n the halves have sizes ⌊n/2⌋ and ⌈n/2⌉. In this chapter we solve recurrences with n/2 for n = 1, 2, 4, 8, … . Rounding does not change the Θ-results below.)

Every recursive algorithm has a recurrence. Solving recurrences is how you prove complexity bounds from first principles.

---

## Definition: Recurrence Relation

A **recurrence relation** for a sequence a₀, a₁, a₂, ... defines aₙ in terms of earlier values:

- **Base case(s):** explicit values for small n (e.g., a₀ = 1, a₁ = 1).
- **Recurrence step:** formula expressing aₙ from aₙ₋₁, aₙ₋₂, ..., a₀.

**Canonical example — Fibonacci:**
- F(0) = 0, F(1) = 1
- F(n) = F(n-1) + F(n-2) for n ≥ 2

Sequence: 0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, ...

This is simple to define but hard to evaluate without a closed-form solution or memoization.

---

## Method 1: Telescoping (Substitution / Unrolling)

**Idea:** Repeatedly substitute the recurrence into itself until you see a pattern, then sum it up.

### Example: T(n) = T(n-1) + 1, T(1) = 1

This models: "each step does 1 unit of work, reducing the problem by 1."

**Unroll:**
```
T(n) = T(n-1) + 1
     = (T(n-2) + 1) + 1  = T(n-2) + 2
     = (T(n-3) + 1) + 2  = T(n-3) + 3
     ...
     = T(n-k) + k
```

Stop when n-k = 1, i.e., k = n-1:
```
T(n) = T(1) + (n-1) = 1 + n - 1 = n
```

**T(n) = Θ(n)** — a linear-cost recursive algorithm.

**Is "..." a proof?** Unrolling *finds* the formula. Induction *proves* it, and it takes two lines. Claim: T(n) = n. *Base:* T(1) = 1. ✓ *Step:* if T(k) = k, then T(k+1) = T(k) + 1 = k + 1. ✓ ∎ Do this every time: a wrong pattern in the dots shows up in the step.

---

### Example: T(n) = T(n-1) + n, T(1) = 1

**Unroll:**
```
T(n) = T(n-1) + n
     = T(n-2) + (n-1) + n
     = T(n-3) + (n-2) + (n-1) + n
     ...
     = T(1) + 2 + 3 + ... + n
     = 1 + (2 + 3 + ... + n)
     = 1 + (n(n+1)/2 - 1)       [sum formula from Ch04]
     = n(n+1)/2
```

**T(n) = Θ(n²)** — this is the worst case for quicksort (the pivot is always the smallest or largest element).

---

### Example: Binary Search — T(n) = T(n/2) + 1, T(1) = 1

**Unroll:**
```
T(n)     = T(n/2) + 1
T(n/2)   = T(n/4) + 1
T(n/4)   = T(n/8) + 1
...
T(n/2ᵏ⁻¹) = T(n/2ᵏ) + 1
```

Adding the k lines gives T(n) = T(n/2ᵏ) + k. Let n be a power of 2, and stop when n/2ᵏ = 1, i.e., k = log₂ n:
```
T(n) = T(1) + log₂ n = 1 + log₂ n
```

**T(n) = Θ(log n)** — the worst case of binary search. For n = 8: 8 → 4 → 2 → 1, that is 3 halvings, and T(8) = 4.

---

## Method 2: The Master Theorem

For divide-and-conquer recurrences of the form:

**T(n) = aT(n/b) + f(n)**

where a ≥ 1 is the number of subproblems, b > 1 says how much smaller they are, and f(n) is the work done in one call apart from its recursive calls.

### First see it: the work on each level

Draw all calls of T(n) = aT(n/b) + f(n) as a tree and add up **level by level**. Level 0 is the first call, level 1 its a subproblems, and so on. On level i there are aⁱ calls, each of size n/bⁱ. Here are three recurrences for n = 8, all with halving and one unit of work per element, and only the number of subproblems differs:

| level | size | a = 1: calls × work | a = 2: calls × work | a = 4: calls × work |
|---|---|---|---|---|
| 0 | 8 | 1 × 8 = **8** | 1 × 8 = **8** | 1 × 8 = **8** |
| 1 | 4 | 1 × 4 = **4** | 2 × 4 = **8** | 4 × 4 = **16** |
| 2 | 2 | 1 × 2 = **2** | 4 × 2 = **8** | 16 × 2 = **32** |
| 3 | 1 | 1 × 1 = **1** | 8 × 1 = **8** | 64 × 1 = **64** |
| total | | 15, less than 2 · 8 | 32 = 8 · (3 + 1) | 120, less than 2 · 64 |
| which level matters | | the top one | all the same | the bottom one |
| result | | Θ(n) | Θ(n log n) | Θ(n²) |

These are the three cases of the theorem. Level by level the work shrinks, stays the same, or grows.

**The proof for f(n) = nᵈ and n a power of b.** Level i costs aⁱ · (n/bⁱ)ᵈ = nᵈ · rⁱ with **r = a/bᵈ**. There are levels 0 to L = log_b n. So T(n) = nᵈ · (1 + r + r² + … + rᴸ) (the last level uses T(1) = 1).

- *r < 1:* the sum lies between 1 and 1/(1 − r), a constant. T(n) = Θ(nᵈ). The top dominates.
- *r = 1:* the sum has L + 1 terms, all 1. T(n) = nᵈ · (log_b n + 1) = Θ(nᵈ log n).
- *r > 1:* the sum lies between rᴸ and rᴸ · r/(r − 1), so it is Θ(rᴸ). And nᵈ · rᴸ = nᵈ · aᴸ / (bᴸ)ᵈ = aᴸ, because bᴸ = n. The number of leaves is aᴸ = a^(log_b n) = n^(log_b a). T(n) = Θ(n^(log_b a)). The leaves dominate. ∎

And r < 1, = 1, > 1 mean the same as d > log_b a, d = log_b a, d < log_b a. That is the comparison in the general theorem:

### The theorem

Let c = log_b(a) (the "critical exponent").

| Case | Condition | Solution |
|------|-----------|----------|
| 1 (the leaves dominate) | f(n) = O(n^(c−ε)) for some ε > 0 | T(n) = Θ(nᶜ) |
| 2 (all levels equal) | f(n) = Θ(nᶜ logᵏ n) for some k ≥ 0 | T(n) = Θ(nᶜ logᵏ⁺¹ n) |
| 3 (the top dominates) | f(n) = Ω(n^(c+ε)) for some ε > 0, and regularity: a · f(n/b) ≤ q · f(n) for some q < 1 and all large n | T(n) = Θ(f(n)) |

**The intuition:**
- c = log_b(a) measures "how fast the number of subproblems grows relative to how much smaller they get."
- If f(n) is small compared to nᶜ: the subproblems dominate → T = Θ(nᶜ).
- If they balance: T = Θ(nᶜ log n).
- If f(n) is large: the top-level work dominates → T = Θ(f(n)).

### Applying the Master Theorem: Merge Sort

**T(n) = 2T(n/2) + n**

a = 2, b = 2, f(n) = n.

c = log_b(a) = log₂(2) = 1.

f(n) = n = n¹ = Θ(nᶜ · log⁰ n) → Case 2 (k=0).

**T(n) = Θ(n log n)** ✓

### Applying the Master Theorem: Strassen's Algorithm

**T(n) = 7T(n/2) + O(n²)**

a = 7, b = 2, f(n) = n².

c = log₂(7) ≈ 2.807.

f(n) = n² = O(n^(2.807 - 0.807)) → Case 1 (f is smaller than nᶜ).

**T(n) = Θ(n^log₂7) ≈ Θ(n^2.807)** — why Strassen beats O(n³) naive matrix multiply.

### When Master Theorem Doesn't Apply

T(n) = 2T(n/2) + n/log n: here nᶜ = n. f(n) is smaller than n, but not by a factor nᵋ: n/log n grows faster than n^(1−ε) for every ε > 0. So Case 1 does not apply, and Case 2 does not either. (Adding up the levels gives Θ(n log log n).)

T(n) = T(n-1) + n: this is not of the form aT(n/b) + f(n). Use telescoping instead.

---

## Method 3: Characteristic Equation (Linear Homogeneous Recurrences)

For recurrences of the form:

**aₙ = c₁aₙ₋₁ + c₂aₙ₋₂ + ... + cₖaₙ₋ₖ** (constant coefficients, cₖ ≠ 0, and no "+f(n)" term → homogeneous)

**Step 1:** Try aₙ = rⁿ with r ≠ 0.

**Step 2:** Substitute to get the **characteristic equation:**

rⁿ = c₁rⁿ⁻¹ + c₂rⁿ⁻² + ... + cₖrⁿ⁻ᵏ

Divide by rⁿ⁻ᵏ:

rᵏ = c₁rᵏ⁻¹ + c₂rᵏ⁻² + ... + cₖ (the characteristic polynomial)

**Step 3:** Find roots r₁, r₂, ..., rₖ.

**Step 4:** If the k roots are all **different**, the general solution is aₙ = A₁r₁ⁿ + A₂r₂ⁿ + ... + Aₖrₖⁿ. (Equal roots need a change, see below. We prove the case k = 2. The case k > 2 is stated here without a proof.)

**Step 5:** Use base cases to solve for A₁, ..., Aₖ.

**Why this gives every solution (for k = 2, roots r₁ ≠ r₂).**

1. r₁ⁿ and r₂ⁿ satisfy the recurrence: that is the characteristic equation multiplied by rⁿ⁻².
2. So does A₁r₁ⁿ + A₂r₂ⁿ: put it in and sort by A₁ and A₂.
3. We can always match the start values: A₁ + A₂ = a₀ and A₁r₁ + A₂r₂ = a₁ give A₂ = (a₁ − a₀r₁)/(r₂ − r₁). This works because r₁ ≠ r₂.
4. Two sequences with the same a₀, a₁ and the same recurrence are equal for all n, by strong induction: aₙ is calculated from the two before it. ∎

**When the two roots are equal,** step 3 divides by zero. Then use aₙ = (A + B·n) · rⁿ. Here is why that works.

1. Call the double root s. The equation r² − c₁r − c₂ = 0 is then (r − s)² = r² − 2sr + s² = 0. So c₁ = 2s and c₂ = −s². Since c₂ ≠ 0, also s ≠ 0.
2. sⁿ satisfies the recurrence, as before. Now test n · sⁿ. The right side of the recurrence is 2s · (n − 1)sⁿ⁻¹ − s² · (n − 2)sⁿ⁻² = (2(n − 1) − (n − 2)) · sⁿ = n · sⁿ. That is the left side. ✓
3. So every A · sⁿ + B · n · sⁿ satisfies it. The start values can always be matched: n = 0 gives A = a₀, and n = 1 gives (A + B) · s = a₁, so B = a₁/s − a₀. This works because s ≠ 0.
4. Equal start values and the same recurrence give the same sequence, as in step 4 above. ∎

*Example:* aₙ = 4aₙ₋₁ − 4aₙ₋₂ with a₀ = 1, a₁ = 4. The equation r² − 4r + 4 = 0 has the double root 2. A = 1, and (1 + B) · 2 = 4 gives B = 1. So aₙ = (n + 1) · 2ⁿ: 1, 4, 12, 32. Check with the recurrence: 4·4 − 4·1 = 12 ✓, 4·12 − 4·4 = 32 ✓.

### Example: Fibonacci Closed Form

**F(n) = F(n-1) + F(n-2)**, F(0) = 0, F(1) = 1.

Characteristic equation: r² = r + 1 → r² - r - 1 = 0.

Roots: r = (1 ± √5) / 2.

- φ = (1 + √5) / 2 ≈ 1.618... (golden ratio)
- ψ = (1 - √5) / 2 ≈ -0.618...

General solution: F(n) = Aφⁿ + Bψⁿ

Apply base cases:
- F(0) = 0: A + B = 0 → B = -A
- F(1) = 1: Aφ + Bψ = 1 → A(φ - ψ) = 1 → A = 1/√5, B = -1/√5

**Binet's formula:** F(n) = (φⁿ - ψⁿ) / √5

```
F(10) = (φ¹⁰ - ψ¹⁰) / √5 = (122.9919 − 0.0081) / 2.2361 = 122.9837 / 2.2361 = 55.00 ✓
```

**Why this matters:** Fibonacci GROWS like φⁿ ≈ 1.618ⁿ. The naive recursive Fibonacci function makes exactly 2F(n+1) − 1 calls (for n = 5: 15 calls), so its running time is Θ(φⁿ): exponential. Memoization computes each Fibonacci number once and needs n + 1 of them, so Θ(n) additions.

---

## Recurrences and Dynamic Programming

A recurrence is the mathematical definition of a problem with overlapping subproblems. **Dynamic programming** evaluates it without solving the same subproblem twice:

| Approach | What it does | Cost |
|----------|-------------|------|
| Naive recursion | Solves the recurrence by re-solving subproblems | O(branches^depth), exponential for Fibonacci |
| Memoization (top-down DP) | Caches results — each subproblem solved once | O(unique subproblems × work per subproblem) |
| Tabulation (bottom-up DP) | Fills a table from base cases up, no recursion overhead | Same as memoization, usually faster constant |

**Fibonacci comparison:**

```java
// Naive recursion: T(n) = T(n-1) + T(n-2) + O(1) → Θ(φⁿ), φ ≈ 1.618. (2ⁿ is an upper bound, not the true rate.)
int fib(int n) {
    if (n <= 1) return n;
    return fib(n-1) + fib(n-2);   // computes fib(n-2) TWICE: inside fib(n-1) and directly
}

// Bottom-up DP: T(n) = O(n) — linear. An int is large enough up to F(46). F(47) = 2,971,215,073 needs a long.
int fibDP(int n) {
    if (n <= 1) return n;
    int prev = 0, curr = 1;
    for (int i = 2; i <= n; i++) {
        int next = prev + curr;
        prev = curr;
        curr = next;         // recurrence executed left-to-right, O(1) per step
    }
    return curr;
}
```

The recurrence F(n) = F(n-1) + F(n-2) is the SAME for both. The cost difference comes from how you traverse the recurrence tree — naive revisits nodes, DP visits each once.

---

## Reading Algorithms by Their Recurrences

Every algorithm's recurrence tells you its structure at a glance:

| Recurrence | Algorithm pattern | Solution |
|-----------|------------------|----------|
| T(n) = T(n-1) + O(1) | Linear scan (each step costs O(1)) | O(n) |
| T(n) = T(n-1) + O(n) | Selection sort; insertion sort in the worst case | O(n²) |
| T(n) = T(n/2) + O(1) | Binary search (halve, constant check) | O(log n) |
| T(n) = T(n/2) + O(n) | Quickselect when every pivot halves the range | O(n) |
| T(n) = 2T(n/2) + O(n) | Merge sort (split, linear merge) | O(n log n) |
| T(n) = 2T(n/2) + O(1) | **Visiting every node** of a perfectly balanced tree | O(n) |
| H(n) = H(n/2) + 1 | **Height** of a perfectly balanced tree: only one side counts | O(log n) |
| T(n) = 7T(n/2) + O(n²) | Strassen matrix multiply | O(n^2.807) |
| T(n) = T(n-1) + T(n-2) + O(1) | Naive Fibonacci (exponential branching) | O(φⁿ) |

The two rows about trees look alike and differ a lot. "Two recursive calls" does not mean a logarithm. For a perfect tree with 1,023 nodes, visiting costs 1,023 steps, and the height is 9 edges.

---

## Section Challenge

> ### Analyze These Four Recursive Functions
>
> For A, B and C answer two questions. **(1) How long does it run?** Count the operations, each addition as 1. **(2) How large is the returned value?** These are two different recurrences. State which method you use.
>
> **Function A:**
> ```java
> int f(int n) {
>     if (n <= 1) return 1;
>     return f(n/3) + f(n/3) + f(n/3) + n;
> }
> ```
>
> **Function B:**
> ```java
> int g(int n) {
>     if (n <= 0) return 0;
>     int total = 0;
>     for (int i = 0; i < n; i++) total += i;  // O(n) work
>     return g(n-1) + total;
> }
> ```
>
> **Function C:**
> ```java
> int h(int n) {
>     if (n <= 1) return 1;
>     return h(n/2) + h(n/4) + n;
> }
> ```
>
> **Function D (Bonus):**  
> T(n) = 4T(n/2) + n².  
> Compare to T(n) = 4T(n/2) + n³. What changes?

<details>
<summary>Full derivation + answers</summary>

```
FUNCTION A

(1) RUNNING TIME. One call does three additions and makes three calls of size n/3.
    The "+ n" in the code is ONE addition, however large n is.
      T(n) = 3T(n/3) + c       (c a constant)
    Master Theorem: a = 3, b = 3, so c_crit = log₃ 3 = 1. The work c = O(n^(1-ε)).
    Case 1: T(n) = Θ(n).
    Count for n = 9: 1 + 3 + 9 = 13 calls.

(2) RETURNED VALUE.
      V(n) = 3V(n/3) + n,   V(1) = 1
    Here the "+ n" really adds n. Case 2: V(n) = Θ(n log n).
    Exactly, for powers of 3: V(n) = n · (log₃ n + 1). For n = 9: 27.

THE MISTAKE TO AVOID: reading "+ n" in the code as "+ n" in the running time.
Merge sort has T(n) = 2T(n/2) + n because merging TOUCHES n elements.

──────────────────────────────────────────────────────────

FUNCTION B

(1) RUNNING TIME. The loop runs n times, so here n units of work are real.
T(n) = T(n-1) + n, T(0) = 0 (up to constants)

This is NOT divide-and-conquer (no n/b) → Master Theorem does NOT apply.
Use telescoping:

T(n) = T(n-1) + n
     = T(n-2) + (n-1) + n
     = T(n-3) + (n-2) + (n-1) + n
     ...
     = T(0) + 1 + 2 + ... + n
     = 0 + n(n+1)/2

T(n) = Θ(n²)

(2) RETURNED VALUE. The loop adds 0 + 1 + … + (n-1) = n(n-1)/2, so
      V(n) = V(n-1) + n(n-1)/2,   V(0) = 0.
    Adding up gives V(n) = (n-1)n(n+1)/6 = Θ(n³). For n = 3: 0 + 1 + 3 = 4 ✓.

──────────────────────────────────────────────────────────

FUNCTION C

(1) RUNNING TIME. Two calls and two additions:
      T(n) = T(n/2) + T(n/4) + 1,   T(1) = 1
    Two different sizes, so the Master Theorem does not fit.
    Let n = 2ᵏ and write t(k) = T(2ᵏ). Halving n lowers k by 1:
      t(k) = t(k-1) + t(k-2) + 1
    That is the Fibonacci recurrence with an extra 1. So t(k) = Θ(φᵏ), and
      φᵏ = φ^(log₂ n) = n^(log₂ φ) ≈ n^0.694.
    T(n) = Θ(n^0.694), LESS than linear. For n = 2²⁰ = 1,048,576 there are only
    35,421 calls.

(2) RETURNED VALUE.
      V(n) = V(n/2) + V(n/4) + n,   V(1) = 1 (and the code also returns 1 for 0)
    Claim: n ≤ V(n) ≤ 4n for n ≥ 1.
    Lower bound: for n ≥ 2, V(n) = n + (two positive values). ✓
    Upper bound by strong induction. V(1) = 1 ≤ 4. V(2) = V(1) + V(0) + 2 = 4 ≤ 8.
    V(3) = V(1) + V(0) + 3 = 5 ≤ 12. For n ≥ 4 both arguments are at least 1, and
      V(n) ≤ 4·(n/2) + 4·(n/4) + n = 2n + n + n = 4n. ✓
    So V(n) = Θ(n).
    In pictures: the levels add up to at most n + (3/4)n + (9/16)n + … = 4n.

──────────────────────────────────────────────────────────

FUNCTION D BONUS:

T(n) = 4T(n/2) + n²:
  a=4, b=2, f(n)=n². c = log₂(4) = 2.
  f(n) = n² = Θ(nᶜ log⁰ n) → Case 2 (k=0).
  T(n) = Θ(n² log n)

T(n) = 4T(n/2) + n³:
  a=4, b=2, f(n)=n³. c = log₂(4) = 2.
  f(n) = n³ = Ω(n^(2+ε)) with ε = 1 → Case 3 (f(n) dominates).
  Regularity: 4(n/2)³ = 4n³/8 = n³/2 ≤ q·n³ with q = 1/2 < 1. ✓
  T(n) = Θ(n³)

THE KEY DIFFERENCE:
  When f(n) = n² (matches nᶜ): subproblems and merge work balance → extra log factor.
  When f(n) = n³ (dominates nᶜ): top-level merge work completely swamps subproblems.
  The Case 2 vs Case 3 split is exactly this balance point.

PRACTICAL TAKE:
  Naive matrix multiply: T(n) = 8T(n/2) + O(n²) → c = log₂8 = 3, f(n) = n² < n³ → Case 1 → Θ(n³).
  Strassen: T(n) = 7T(n/2) + O(n²) → c = log₂7 ≈ 2.81, f(n) = n² < n^2.81 → Case 1 → Θ(n^2.81).
  In both cases the leaves dominate, and their number n^(log₂ a) is what changes
  when 8 calls become 7.
```

</details>

---

## Common mistakes and misconceptions

**Mistake 1: Applying Master Theorem to non-divide-and-conquer recurrences**
- T(n) = T(n-1) + f(n) is NOT in Master Theorem form. Use telescoping.
- Master Theorem requires T(n) = aT(n/b) + f(n) — subproblem sizes must be n/b.

**Mistake 2: Getting the critical exponent wrong**
- c = log_b(a), NOT log_a(b). With a=2, b=4: c = log₄(2) = 0.5, not log₂(4) = 2.

**Mistake 3: Forgetting the base case constraint in telescoping**
- You must stop telescoping at a known base case. If T(1) = 0 and T(n) = T(n-1) + n, the sum starts at 2 (not 1) if the problem reduces to T(1).

**Mistake 4: Treating the Master Theorem case boundaries incorrectly**
- Case 1 needs f(n) = O(n^(c-ε)) for ε > 0. f(n) = n^c / log n falls in a gap between Case 1 and Case 2.
- When no case fits, add up the levels yourself, or guess a bound and prove it by induction. (The Akra–Bazzi theorem covers many more recurrences.)

**Mistake 5: Confusing the running time with the returned value**
- `return f(n/3) + f(n/3) + f(n/3) + n` runs in linear time and returns a number of size n log n. Say which one your recurrence describes.

**Mistake 6: Confusing the recurrence with the implementation**
- The recurrence counts steps. It does not say how long one step takes. Two algorithms can share a recurrence (merge sort and a tree build both satisfy T(n) = 2T(n/2) + O(n)) but have different constants and behaviors in practice.

---

## Practice problems

Try each one before you open the answer. Each answer names the step that earns the credit.

**Problem 10.1** Moving a tower of n discs takes H(n) = 2H(n−1) + 1 moves, H(0) = 0. Solve it and prove the formula. **Then change the + 1 into + n.**

<details>
<summary>Worked answer</summary>

0, 1, 3, 7, 15: guess H(n) = 2ⁿ − 1. *Step:* 2(2ᵏ − 1) + 1 = 2ᵏ⁺¹ − 1 ✓. *With + n:* 0, 1, 4, 11, 26: guess 2ⁿ⁺¹ − n − 2. *Step:* 2(2ᵏ⁺¹ − k − 2) + (k + 1) = 2ᵏ⁺² − k − 3 = 2ᵏ⁺² − (k + 1) − 2 ✓. Both are Θ(2ⁿ). *Credit:* the induction step, not the guess.

</details>

**Problem 10.2** Solve aₙ = 6aₙ₋₁ − 9aₙ₋₂ with a₀ = 1, a₁ = 6.

<details>
<summary>Worked answer</summary>

r² − 6r + 9 = (r − 3)², a double root. aₙ = (A + Bn) · 3ⁿ. A = 1, (1 + B) · 3 = 6, so B = 1: aₙ = (n + 1) · 3ⁿ. Check: a₂ = 36 − 9 = 27 = 3 · 9 ✓. *Credit:* the factor n. With A · 3ⁿ + B · 3ⁿ you could not reach both start values.

</details>

**Problem 10.3** How many bit strings of length n have no two ones next to each other? Find a recurrence, and say why it is right.

<details>
<summary>Worked answer</summary>

Look at the last bit. If it is 0, the rest is any valid string of length n − 1. If it is 1, the bit before it must be 0, and the rest is any valid string of length n − 2. The two cases are separate and cover everything: aₙ = aₙ₋₁ + aₙ₋₂ with a₀ = 1, a₁ = 2. So 1, 2, 3, 5, 8, 13: for n = 5 there are 13. *Credit:* the argument that the cases are disjoint and complete.

</details>

**Problem 10.4** **Predict first.** Multiplying two n-digit numbers by splitting them in halves needs T(n) = 4T(n/2) + n. Is that better than the school method, n²? **Then somebody saves one of the four multiplications.**

<details>
<summary>Worked answer</summary>

4 calls: r = 4/2 = 2 > 1, the leaves dominate: n^(log₂ 4) = n². Not better. 3 calls: n^(log₂ 3) ≈ n^1.585 (Karatsuba's method). *Credit:* seeing that the number of calls changes the exponent, while the + n does not matter in either case.

</details>

---

## More common misconceptions

| Tempting idea | What is true |
| --- | --- |
| `return 3*f(n/3) + n` costs n per call. | Adding n is one operation. The returned number is large, the time is not. |
| Two recursive calls on halves give log n. | They give at least n calls. log n needs one call on a half. |
| Naive Fibonacci is Θ(2ⁿ). | 2ⁿ is an upper bound. The growth is φⁿ with φ ≈ 1.618. |
| Unrolling is a proof. | It finds a pattern. The proof is the induction afterwards. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Recurrence** | a rule that gives a value in terms of earlier ones, with base cases |
| **Unrolling (telescoping)** | inserting the rule into itself until the base case |
| **Recursion tree** | all calls, arranged by depth |
| **Critical exponent log_b a** | the exponent of the number of leaves |
| **Characteristic equation** | rᵏ = c₁rᵏ⁻¹ + … + cₖ |
| **Overlapping subproblems** | the same argument is computed several times; DP stores it |

## Self-test

Answer first, then open the answers.

1. T(n) = T(n−1) + 2, T(0) = 5. Solve it.
2. T(n) = 3T(n/2) + n. Which level dominates?
3. A function halves n and calls itself once, after looking at every element. Cost?
4. aₙ = 5aₙ₋₁ − 6aₙ₋₂, a₀ = 0, a₁ = 1. Solve it.
5. Why does memoization not help merge sort?
6. Someone "proves" T(n) = 2T(n/2) + n is O(n): assume T(n/2) ≤ c·n/2, so T(n) ≤ cn + n = O(n). Where is the mistake?

<details>
<summary>Answers with reasons</summary>

1. T(n) = 2n + 5. Step: T(k+1) = 2k + 5 + 2 = 2(k+1) + 5 ✓.
2. r = 3/2 > 1: the bottom. Θ(n^(log₂ 3)) ≈ Θ(n^1.585).
3. T(n) = T(n/2) + n: n + n/2 + n/4 + … < 2n, so Θ(n).
4. r² − 5r + 6 = (r − 2)(r − 3). aₙ = 3ⁿ − 2ⁿ. Check a₂: 9 − 4 = 5 = 5·1 − 6·0 ✓.
5. Its subproblems are different pieces of the array. Nothing is computed twice.
6. The step must give T(n) ≤ c·n with the *same* c. It gives (c + 1)n. The constant would grow with every level.

</details>

**The chapter on one page.**

- Write base case and step, and say what T counts.
- Work per level: shrinking, equal, growing.
- Guess, then prove by induction with a fixed constant.
- Same argument twice? Store it.

---

## Connections

- **Chapter 04 — Induction:** Solving T(n) = T(n-1) + n by telescoping produces the sum 1+2+...+n = n(n+1)/2, which we proved by induction in Chapter 04. Unrolling finds the formula, induction proves it.
- **Chapter 09 — Pigeonhole:** Naive `fib(n)` makes 2F(n+1) − 1 calls, but there are only n + 1 different arguments. With more calls than arguments, some argument must be computed more than once. That is the repetition DP removes.
- `03_Algorithms/A2_Complexity_FirstPrinciples.md` — The Master Theorem applied to sorting and selection algorithms.
- `03_Algorithms/04a_DP_Internals.md` — Dynamic programming starts with a recurrence for the answer. Finding that recurrence is the hard part. Filling the table in a good order is the easy one.
- `02_Data_Structures/` — The height of a binary search tree is H = 1 + max(H of the left subtree, H of the right subtree), with height 0 for a single node. If both sides have about half of the nodes, H(n) = H(n/2) + 1 = Θ(log n). If one side is always empty, H(n) = H(n − 1) + 1 = n − 1. Nothing in "binary search tree" alone rules that out; balancing does.

**Next:** [Chapter 11 Graph Theory Foundations](11_Graph_Theory_Foundations.md)

---

> [< Previous: 09 Pigeonhole Principle](09_Pigeonhole_Principle.md) | [Course Index](README.md) | [Next → 11 Graph Theory Foundations](11_Graph_Theory_Foundations.md)
