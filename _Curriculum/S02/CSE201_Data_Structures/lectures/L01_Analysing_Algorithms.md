> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 1 · Exercises: [Sheet 1](../exercises/SHEET1_Analysis_And_Sequences.md) · Scripts: [`../labs/lab1/`](../labs/lab1/)

# L01 — Analysing Algorithms: the RAM Model, Landau Notation, Recurrences

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) count the operations an algorithm performs and state the count as a function of the input size; (2) say what best, worst and average case mean and compute all three for linear search and insertion sort; (3) state the definitions of O, Ω, Θ, o and ω and prove simple claims directly from them; (4) write the recurrence of a divide-and-conquer algorithm, draw its recursion tree and derive the master theorem from the tree; (5) solve a recurrence by unrolling or by substitution and check the answer by induction. |
| **Prerequisites** | B1-PROG (you can write and run a loop and a recursive function); B1-DISC (sums, logarithms, proof by induction) |
| **Reading** | algs4 §1.4 *Analysis of Algorithms*; Erickson Ch 1 *Recursion* |
| **Time** | 2 hours lecture, 4 hours reading and exercises |
| **Verified on** | Windows 11, JDK 1.8.0_211, Python 3.13.14. Every output below was produced by the scripts in [`../labs/lab1/`](../labs/lab1/) (`l01_count_ops.py`, `l01_recurrences.py`). |

---

## 1. The problem: how do you compare two algorithms without a stopwatch?

Two people write a program that finds a value in a list. One of them runs it on a laptop and gets 3 milliseconds; the other runs it on a server and gets 1 millisecond. Which program is better? The measurement cannot say. It depends on the processor, on what else was running, on whether the Java virtual machine had warmed up, on the particular list that was used, and on the list's size. You would need to repeat the experiment for every machine and every input, and the answer would still say nothing about what happens when the list is ten times longer.

What an algorithm designer needs is a statement that is **independent of the machine** and that **predicts how the cost grows with the input size**. The way to get it is to stop measuring time and start counting a quantity the algorithm itself determines: the number of basic steps it performs. A count does not change when you change the laptop. It can be derived on paper before the program exists, it can be checked by running the program with a counter, and it can be compared across algorithms.

This course uses that approach for the whole term. In every lab the grader counts element copies, comparisons, probes or rotations and never reads a clock; every claim in this lecture is backed by a count printed by a script. To make counting precise you need three things: an agreed definition of "one basic step" (Section 2), a way to talk about the count while ignoring details that do not matter (Sections 4 and 5), and tools for the counts of recursive algorithms (Sections 6 to 8).

## 2. The RAM model: what counts as one step

The standard abstract machine is the **RAM** (random-access machine). Its rules are deliberately simple:

- Memory is an array of cells; **reading or writing one cell takes one step**, wherever the cell is.
- Each cell holds one **word** (think 64 bits). Arithmetic and comparison on words, assignment, and a jump or branch each take **one step**.
- A word is large enough to hold the input size and an index into the input (about log₂ n bits), so indexing `a[i]` is one step. Numbers that do *not* fit in a word, such as a 10,000-digit integer, are not covered by the one-step rule.
- Instructions run one after another; there is no parallelism.

The **running time** of an algorithm on an input is the number of steps the RAM takes. Counting every machine instruction is tedious, and different compilers produce different instruction counts for the same source, so we count **a representative operation**: usually comparisons between elements, or array reads and writes, or element copies. That is legitimate whenever the total number of steps is at most a constant times the number of representative operations, which is true for every algorithm in this course.

The model is a lie in three useful ways, and you should know which:

| What the RAM says | What real machines do | When it matters |
| --- | --- | --- |
| Every memory access costs one step | A cache hit costs about a nanosecond, a main-memory access about a hundred times more | Scanning an array is much faster than chasing pointers through a linked list, although both are "O(n)". L03 returns to this. |
| Arithmetic on words costs one step | True for 64-bit values; false for big numbers | Cryptography, factorial tables, anything with huge integers |
| One processor | Many cores, vector units | Parallel algorithms are outside this course |

Despite this, the RAM predicts the *shape* of real running times well, which is why every algorithms course uses it. The way to keep yourself honest is the rule from the course introduction: **the count tells you how the cost grows; a measurement on the real machine tells you the constant.** Use the first to choose an algorithm and the second to tune it.

## 3. Counting operations

Start with the smallest nontrivial case and count by running code. [`l01_count_ops.py`](../labs/lab1/l01_count_ops.py) counts the innermost statement of three loop shapes:

```text
1. innermost-statement counts
     n one loop    pairs i<j  n loops x log
     8        8           28             24
    64       64         2016            384
   512      512       130816           4608
```

The three shapes are a single loop `for i in range(n)`; a double loop over pairs `i < j`; and a loop over `i` containing a loop whose index doubles (`j = 1, 2, 4, ...` until `j >= n`). Read the table by multiplying n by 8 each time:

- **One loop:** 8, 64, 512. The count is exactly n. Multiplying n by 8 multiplies the count by 8.
- **Pairs:** 28, 2016, 130816. The count is n(n−1)/2: for n = 8, 8·7/2 = 28. Multiplying n by 8 multiplies the count by about 64. The reason is a sum, not a guess: the outer index `i` has n−1−i partners, so the total is (n−1) + (n−2) + … + 0. Pair the first term with the last, the second with the second to last, and each pair sums to n−1; there are n/2 pairs; hence n(n−1)/2. The count is *not* n², and it is also not "about n" — it is a quadratic with a leading coefficient of ½.
- **Doubling loop:** 24, 384, 4608. The inner loop runs ⌈log₂ n⌉ times (for n = 8 it sees `j` = 1, 2, 4, so 3 rounds; 8 · 3 = 24), and it is executed n times. The count is n⌈log₂ n⌉.

The general method is the one in the chapter [14_Mental_Models/09 — "How many times does each line run?"](../../../../14_Mental_Models/09_Complexity_Intuition.md#the-how-many-times-does-each-line-run-method): label each line with the number of times it executes, multiply the counts of nested loops, add the counts of consecutive blocks, and watch for inner loops whose range depends on the outer variable (the pairs loop above), which turn a product into a sum. Read that section after this lecture; its three worked loop examples match what you just counted.

## 4. Best, worst and average case

The count of an algorithm usually depends on **which input** of size n it receives, not only on n. Three functions of n summarise this, and mixing them up is the most common mistake in the topic.

- The **worst case** T_worst(n) is the largest count over all inputs of size n. It is a guarantee: no input is slower.
- The **best case** T_best(n) is the smallest count over all inputs of size n. It is rarely useful as a promise, but it shows what the algorithm is capable of.
- The **average case** T_avg(n) is the expected count when the input is drawn from a stated probability distribution. Without a distribution the phrase has no meaning.

Take **linear search**, which scans a list from the left until it finds the key. Count comparisons of the key with an element, in the script's run:

```text
2. linear search over all n possible positions (key present at each position once)
n=10    best=1 worst=10  average over positions=5.5  (formula (n+1)/2 = 5.5)  miss=10
n=100   best=1 worst=100  average over positions=50.5  (formula (n+1)/2 = 50.5)  miss=100
n=1000  best=1 worst=1000  average over positions=500.5  (formula (n+1)/2 = 500.5)  miss=1000
```

The best case is 1 (the key is first). The worst case is n, reached both when the key is last and when it is absent (`miss=n`). For the average, the distribution is part of the claim: **assuming the key is present and every position is equally likely**, the expected number of comparisons is (1 + 2 + … + n)/n = (n+1)/2. If the key is usually absent, the average is close to n instead. The formula is only as good as the assumption.

Take **insertion sort**, which keeps a sorted prefix and inserts each next element by moving larger elements one place right. The number of comparisons depends strongly on the input:

```text
3. insertion sort comparisons for three kinds of input
     n       sorted     reversed random avg(20)       n(n-1)/2        n^2/4
   100           99         4950           2569           4950         2500
   400          399        79800          40404          79800        40000
  1600         1599      1279200         638769        1279200       640000
```

- **Best case (already sorted): n − 1 comparisons.** Each new element is compared once with its left neighbour and stays.
- **Worst case (reverse sorted): n(n−1)/2 comparisons.** Each element is compared with, and moved past, every element before it. 99 versus 4,950 for n = 100 is the whole difference between a linear and a quadratic algorithm, on inputs of the same size.
- **Average case, random order: about n²/4.** The derivation: a pair of positions (i, j) with i < j is an *inversion* if the larger value comes first. For a uniformly random permutation each of the n(n−1)/2 pairs is an inversion with probability ½ (swap the two values and you get another equally likely permutation in which the pair is the other way round), so the expected number of inversions is n(n−1)/4. Insertion sort moves an element past exactly the elements that form an inversion with it, so the expected number of moves is n(n−1)/4 and the number of comparisons is that plus at most n − 1. The measured column (2,569 for n = 100; 638,769 for n = 1,600) sits just above n²/4, as predicted.

Insertion sort is therefore *linear* on sorted input and *quadratic* on average and in the worst case. Neither "insertion sort is O(n)" nor "insertion sort is O(n²)" is a complete statement; a complete statement names the case. When someone says "the complexity of an algorithm" without a case they mean the worst case, and this course follows that convention: **unless a case is named, a bound is a worst-case bound.**

```mermaid
flowchart TD
    Alg["Algorithm A, input size n"]
    Alg --> Inputs["All inputs of size n"]
    Inputs --> Cost["Cost of A on each input (a count)"]
    Cost --> Best["Best case: the smallest count"]
    Cost --> Worst["Worst case: the largest count"]
    Cost --> Avg["Average case: expected count under a stated distribution"]
    Worst --> Bound["Guarantee: no input of size n is slower"]
    Avg --> Needs["Only meaningful together with the distribution"]
```

**How to read this diagram.** Start at the top: for a fixed input size there are many inputs, and the algorithm has a cost on each. The three boxes in the middle are three ways to collapse that set of costs into one number. The left box is a capability, the middle box is a promise, and the right box is a prediction that is valid only for the distribution you assumed. The thing to notice is the last two boxes: **only the worst case is a guarantee about every input**, so it is the default; the average case needs its distribution written next to it.

---

🔬 **Section Challenge — Counting and cases**

**Challenge 1 (Calculation):** Count how many times `work()` runs in `for i in range(n): for j in range(i, n): work()`, and compare it with the pairs loop of Section 3.

<details><summary>Answer</summary>

For `i = 0` the inner loop runs n times, for `i = 1` it runs n − 1 times, and so on down to 1 time for `i = n − 1`. The total is n + (n−1) + … + 1 = **n(n+1)/2**. The pairs loop of Section 3 starts the inner loop at `i + 1`, so it counts n(n−1)/2; this one includes the pair (i, i), which adds n more. For n = 8 the two counts are 36 and 28. Both are quadratic with leading coefficient ½.

</details>

**Challenge 2 (Reasoning):** An algorithm P needs 5n comparisons and an algorithm Q needs n²/10 comparisons on every input. Is P faster than Q? For which n?

<details><summary>Answer</summary>

P is faster exactly when 5n < n²/10, i.e. when n > 50. For n < 50, Q is faster; at n = 50 they tie at 250. This is the point of counting: the *growth* (linear versus quadratic) decides who wins for large n, while the constants (5 versus 1/10) decide where the crossover is. A statement such as "P is faster" without the range of n is incomplete, which is why Section 5 gives notation that keeps the growth and drops the constants only after you have decided that the range of n is large.

</details>

**Challenge 3 (Reasoning):** A colleague says "linear search is O(1) on average, because on average the key is near the front". What is wrong with the statement, and what is the correct average for a key that is present and uniformly placed?

<details><summary>Answer</summary>

"Near the front" is not a distribution: the average has to be taken over a stated probability distribution of inputs. If the position of the key is uniform, the expected number of comparisons is (n+1)/2, which grows linearly with n. A key that is *usually* in the first few positions makes the average small for that workload, but the claim then belongs to that workload (and should be named as such), not to linear search.

</details>

---

## 5. Landau notation: O, Ω, Θ, o, ω

Counts such as n(n−1)/2 and n(n+1)/2 are different functions, but for the question "how does the cost grow?" they are the same: both are quadratic with leading coefficient ½, and the lower-order terms and constant factors will be dwarfed by the leading term once n is large. **Landau notation** states exactly this. It compares the growth of functions from the natural numbers to the non-negative reals.

**Definitions.** Let f and g be such functions.

- **f = O(g)** ("f grows at most as fast as g") if there are a constant c > 0 and a threshold n₀ such that f(n) ≤ c · g(n) for all n ≥ n₀.
- **f = Ω(g)** ("at least as fast") if there are c > 0 and n₀ such that f(n) ≥ c · g(n) for all n ≥ n₀.
- **f = Θ(g)** ("the same growth") if f = O(g) **and** f = Ω(g). Equivalently, there are c₁, c₂ > 0 and n₀ with c₁ · g(n) ≤ f(n) ≤ c₂ · g(n) for all n ≥ n₀.
- **f = o(g)** ("strictly slower") if for **every** c > 0 there is an n₀ with f(n) ≤ c · g(n) for all n ≥ n₀; when g(n) > 0 this is the same as f(n)/g(n) → 0.
- **f = ω(g)** ("strictly faster") if g = o(f).

The existential quantifiers are the whole content: to prove f = O(g) you *produce* c and n₀ and check the inequality; to disprove it you show that no c and n₀ work. The chapter [03_Algorithms/A2 — Proving Big-O From the Definition](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#proving-big-o-from-the-definition) has the standard worked example, 3n² + 5n + 2 = O(n²) with c = 10, n₀ = 1; read it now. The rest of this section proves five further facts the way an exam expects them proved.

**Claim 1: n²/2 − 3n = Θ(n²).** *Upper bound:* for n ≥ 0, n²/2 − 3n ≤ n²/2, so c = ½, n₀ = 0. *Lower bound:* we want n²/2 − 3n ≥ c n². Take c = ¼. The inequality n²/2 − 3n ≥ n²/4 is equivalent to n²/4 ≥ 3n, i.e. n ≥ 12. So c = ¼ and n₀ = 12 work. Both bounds hold, so f = Θ(n²). The lesson is that the threshold n₀ is real: for n < 12 the inequality fails, and the expression n²/2 − 3n is even negative at n = 5 (12.5 − 15 = −2.5), which is why the definitions only speak about n ≥ n₀ (and are applied to functions that are non-negative from some point on). The notation says nothing about small n.

**Claim 2: n² is not O(n).** Suppose c and n₀ existed with n² ≤ c · n for all n ≥ n₀. Dividing by n > 0 gives n ≤ c for all n ≥ n₀. But the integer n = max(n₀, ⌈c⌉ + 1) is at least n₀ and greater than c, a contradiction. This is the template for every "is not O" proof: assume the constants exist and pick an n that defeats them.

**Claim 3: the base of a logarithm does not matter.** log₂ n = log₂(10) · log₁₀ n, so log₂ n = Θ(log₁₀ n) with c₁ = c₂ = log₂ 10 ≈ 3.32. Hence we write O(log n) without a base. **The base of an exponent does matter:** 2^(n+1) = 2 · 2ⁿ = Θ(2ⁿ), but 4ⁿ = (2ⁿ)² is not O(2ⁿ): if 4ⁿ ≤ c · 2ⁿ then 2ⁿ ≤ c for all large n, which is false. Constants in the *exponent* change the growth class.

**Claim 4: sums and products.** If f₁ = O(g₁) and f₂ = O(g₂) then f₁ + f₂ = O(max(g₁, g₂)) and f₁ · f₂ = O(g₁ · g₂). *Proof of the sum rule:* take the constants c₁, n₁ and c₂, n₂ from the two hypotheses; for n ≥ max(n₁, n₂), f₁(n) + f₂(n) ≤ c₁ g₁(n) + c₂ g₂(n) ≤ (c₁ + c₂) · max(g₁(n), g₂(n)). The sum rule is why "do the O(n) part, then the O(n²) part" is O(n²), and the product rule is why a loop of n rounds around an O(log n) body is O(n log n).

**Claim 5: a polynomial of degree k is Θ(nᵏ).** Write p(n) = a_k nᵏ + … + a₀ with a_k > 0. For n ≥ 1, p(n) ≤ (|a_k| + … + |a₀|) nᵏ, which gives the upper bound. For the lower bound, the terms of lower degree are o(nᵏ), so for n large enough their sum is at most (a_k/2) nᵏ, leaving p(n) ≥ (a_k/2) nᵏ. The exact threshold depends on the coefficients (Claim 1 computed one by hand).

**A practical test.** When the limit of f(n)/g(n) exists, it settles the question: a limit of 0 means f = o(g) (so f = O(g) but not Ω(g)); a finite positive limit means f = Θ(g); a limit of ∞ means f = ω(g). The recurrence table in Section 7 uses this test numerically: if f/g settles at a constant as n grows, the ratio is evidence for Θ(g), and the proofs give the certainty.

The common growth classes, from slow to fast, are **1, log n, √n, n, n log n, n², n³, 2ⁿ, n!**, each strictly inside the next ([the chapter's hierarchy section](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#the-hierarchy-you-must-know) proves log n = o(√n) by L'Hôpital's rule). Binary search shows the first of them in action:

```text
4. binary search rounds on sorted [0..n-1], worst over all keys and misses
n=2^4  - 1 = 15       worst rounds = 4    floor(log2 n) + 1 = 4
n=2^10 - 1 = 1023     worst rounds = 10   floor(log2 n) + 1 = 10
n=2^16 - 1 = 65535    worst rounds = 16   floor(log2 n) + 1 = 16
n=2^20 - 1 = 1048575  worst rounds = 20   floor(log2 n) + 1 = 20
```

Each round halves the part of the array that can still contain the key, so after r rounds at most n/2^r positions remain; the search stops when none remain, after at most ⌊log₂ n⌋ + 1 rounds. A million sorted elements are searched in 20 comparisons, which is why O(log n) is so valuable.

**How O relates to worst case.** The two ideas are independent and are constantly confused. "Worst case" selects *which function* you analyse (the maximum over inputs); "O" is a *bound on that function*. You can say "insertion sort's worst-case time is Θ(n²)", "its best-case time is Θ(n)", and "its time is Ω(n) in every case" — all true, all different. "At least O(n²)" is meaningless, because O is an upper bound; use Ω for lower bounds. And write "T(n) = O(n²)" only as an abbreviation for "T(n) is in the set of functions that are O(n²)": the equals sign is not symmetric, and `O(n) = O(n²)` is true as a statement about sets read left to right while `O(n²) = O(n)` is false.

**Where constants still matter.** Notation drops constants, and the constants can be enormous. An algorithm with 1000n operations beats one with n²/1000 only beyond n = 10⁶ ([the chapter's constant-factor example](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#why-the-constant-factor-matters-and-when-it-doesnt) works this out); Challenge 2 above is the same effect with smaller numbers. Landau notation answers "how does it scale?", never "which is faster for my n?".

```mermaid
flowchart LR
    C["1"] --> L["log n"] --> S["sqrt n"] --> N["n"] --> NL["n log n"] --> Q["n squared"] --> Cu["n cubed"] --> E["2 to the n"] --> F["n factorial"]
```

**How to read this diagram.** Read left to right: each box grows strictly slower than the box to its right, in the sense of the o relation (the ratio of left to right tends to 0). The thing to notice is the size of the gap between *polynomial* boxes (everything up to n cubed) and the two on the far right: algorithms in the polynomial region are feasible at n = 10⁶ on current machines when the exponent is small, while 2ⁿ is hopeless beyond n of about 60 no matter how fast the machine is.

---

🔬 **Section Challenge — Landau notation**

**Challenge 4 (Proof):** Prove or disprove: (a) n log₂ n = O(n²); (b) n² = O(n log₂ n).

<details><summary>Answer</summary>

(a) **True.** For n ≥ 1, log₂ n ≤ n (induction: 0 ≤ 1 at n = 1, and doubling n adds 1 to the logarithm and at least 1 to n), so n log₂ n ≤ n · n = n² and c = 1, n₀ = 1 work. (b) **False.** Suppose n² ≤ c · n log₂ n for all n ≥ n₀. Dividing by n gives n ≤ c · log₂ n. Since log₂ n ≤ √n for all n ≥ 16 (at n = 16: 4 ≤ 4, and from there on √n has the larger derivative, 1/(2√n) against 1/(n ln 2)), we get n ≤ c√n, i.e. √n ≤ c for all large n, which fails for n > c². So n log n = o(n²) strictly: they are different classes.

</details>

**Challenge 5 (Debug):** A student writes: "My algorithm takes O(n²) time in the worst case, so for n = 10 it takes about 100 steps." List two things wrong with this sentence.

<details><summary>Answer</summary>

First, O is only an **upper bound** with unspecified constants, so it predicts nothing about a particular n: the algorithm may take 3 steps or 3,000 for n = 10 and still be O(n²). Second, the sentence uses O where it needs Θ: an algorithm that takes n steps is also O(n²), so the statement does not even say the algorithm is quadratic. To claim "about n² steps" you need a Θ bound with the constants named (for example "between n²/4 and n² steps"), and to predict a particular n you need to count, as in Section 3.

</details>

---

## 6. Recursion produces recurrences

Counting a loop gives a sum. Counting a recursive algorithm gives an equation in which the unknown function appears on both sides, a **recurrence**. Take merge sort on n elements: sort the left half, sort the right half, then merge the two sorted halves with one pass that makes at most n − 1 comparisons. Let T(n) be the number of steps. Then

```text
T(n) = 2 T(n/2) + c·n        for n > 1          (two half-size problems + linear merge work)
T(1) = c'                                      (a single element needs constant work)
```

Every divide-and-conquer algorithm has this shape: **a** subproblems, each of size **n/b**, plus **f(n)** work to divide and combine. The recurrence is correct only if you account for all the work, including the work that is easy to forget (copying into a temporary array, building the sublists). The closed form is what you want, because T(n) = 2T(n/2) + n does not tell you whether the algorithm is usable for n = 10⁶.

There are three standard ways to solve a recurrence; Erickson Ch 1 *Recursion* is the reading for the first. We use all three because each catches what the others miss.

**Method 1: unrolling.** Substitute the recurrence into itself until a pattern appears. For T(n) = T(n−1) + n with T(0) = 0:

T(n) = n + T(n−1) = n + (n−1) + T(n−2) = … = n + (n−1) + … + 1 = n(n+1)/2 = Θ(n²).

The recurrence has the same shape as insertion sort's worst case, in which inserting the k-th element costs up to k − 1 steps, and so does its closed form. A second subtractive recurrence is the Tower of Hanoi, T(n) = 2T(n−1) + 1: unrolling gives 1 + 2 + 4 + … + 2ⁿ⁻¹ = 2ⁿ − 1. Both closed forms were checked numerically:

```text
subtractive recurrences (not covered by the master theorem)
  T(n) = 2T(n-1) + 1, T(0) = 0:  T(10) = 1023, T(20) = 1048575   (2^n - 1 = 1023, 1048575)
  T(n) = T(n-1) + n,  T(0) = 0:  T(10) = 55, T(20) = 210   (n(n+1)/2 = 55, 210)
```

The first recurrence is exponential because the problem size shrinks by **one** while the number of subproblems doubles; the second is quadratic because it shrinks by one with a single subproblem. Shrinking by a *factor* (halving) is what makes divide-and-conquer fast, as the next method shows.

**Method 2: the recursion tree.** Draw one node per recursive call, label each with the work it does *excluding* its recursive calls, and sum the labels level by level. For merge sort with n = 16 the script prints the tree:

```text
recursion tree of T(n) = 2T(n/2) + n for n = 16 (work per level = nodes x f(size); leaves cost 1 each)
  level 0:  1 subproblems of size 16, work 16
  level 1:  2 subproblems of size  8, work 16
  level 2:  4 subproblems of size  4, work 16
  level 3:  8 subproblems of size  2, work 16
  level 4: 16 subproblems of size  1, work 16
  total = 80   T(16) = 80
```

Each level does the same total work, n, because halving the size doubles the number of nodes. There are log₂ n + 1 levels, so the total is n log₂ n + n. The answer is read off the picture before any algebra, which is the strength of the method.

```mermaid
flowchart TD
    R["size 8, work 8"]
    R --> A["size 4, work 4"]
    R --> B["size 4, work 4"]
    A --> A1["size 2, work 2"]
    A --> A2["size 2, work 2"]
    B --> B1["size 2, work 2"]
    B --> B2["size 2, work 2"]
    A1 --> L1["size 1"]
    A1 --> L2["size 1"]
    A2 --> L3["size 1"]
    A2 --> L4["size 1"]
    B1 --> L5["size 1"]
    B1 --> L6["size 1"]
    B2 --> L7["size 1"]
    B2 --> L8["size 1"]
```

**How to read this diagram.** This is the recursion tree of merge sort on 8 elements. Each box is one recursive call, labelled with the size of its subproblem and the work it does itself (the merge); the leaves do constant work. Read one level at a time: level 0 has one box of work 8, level 1 has two boxes of work 4, level 2 has four boxes of work 2, so every level adds up to 8 = n. The thing to notice is that the tree has log₂ 8 = 3 levels of merging above the leaves, and each level costs the same: that is where "n log n" comes from.

**Method 3: substitution (guess and verify).** If you have a guess for the closed form, you can *prove* it by induction on n, which turns the recursion tree's evidence into a proof. Claim: for n a power of 2, T(n) = n log₂ n + n for T(n) = 2T(n/2) + n, T(1) = 1.

- *Base:* n = 1: T(1) = 1 = 1 · 0 + 1. ✓
- *Step:* assume the claim for n/2. Then T(n) = 2T(n/2) + n = 2[(n/2)(log₂ n − 1) + n/2] + n = n(log₂ n − 1) + n + n = n log₂ n + n. ✓

The proof used the induction hypothesis in exactly one place, and the guess was exact. Be careful with *inequality* guesses: if you guess T(n) ≤ c · n log n, the base case n = 1 gives c · 1 · 0 = 0 < T(1), so the induction has to start at n₀ = 2 with a constant large enough for the base cases. The chapter [A2 — Method 1: the substitution method](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#method-1-the-substitution-method-guess-and-verify) works this guess as an inequality, with the constants c = 2 and n₀ = 2 (c = 1 from n₀ = 1 fails the base case, as the paragraph above explains).

## 7. The master theorem, derived from the recursion tree

The three examples so far were solved one at a time. Most divide-and-conquer recurrences have the form **T(n) = a·T(n/b) + c·nᵈ** with constants a ≥ 1, b > 1 and d ≥ 0, and a single computation solves them all. Take n = bᵏ (so k = log_b n) and draw the tree.

- **Level i** (for i = 0, 1, …, k − 1) has **aⁱ** nodes, each of size n/bⁱ. Each does c(n/bⁱ)ᵈ work, so the level's total is c · nᵈ · (a/bᵈ)ⁱ. Write **r = a / bᵈ**; the level totals form a geometric sequence c·nᵈ, c·nᵈ·r, c·nᵈ·r², …
- **The leaves** (level k) are aᵏ = a^(log_b n) = **n^(log_b a)** nodes of constant work each.

The total is therefore

```text
T(n) = c·nᵈ · (1 + r + r² + ... + r^(k-1))  +  Θ(n^(log_b a))
```

and the behaviour of the geometric sum depends only on r:

| r = a/bᵈ | The level totals… | The sum 1 + r + … + r^(k−1) is | T(n) | Who dominates |
| --- | --- | --- | --- | --- |
| r < 1 (a < bᵈ) | shrink geometrically | at most 1/(1 − r), a constant | **Θ(nᵈ)** | the root |
| r = 1 (a = bᵈ) | are all equal | exactly k = log_b n | **Θ(nᵈ log n)** | every level equally |
| r > 1 (a > bᵈ) | grow geometrically | (r^k − 1)/(r − 1) = Θ(r^k) | **Θ(n^(log_b a))** | the leaves |

The last row needs one more line: for r > 1, c·nᵈ · r^k = c·nᵈ · aᵏ / b^(dk) = c·nᵈ · aᵏ / nᵈ = c·aᵏ = c · n^(log_b a) (using b^k = n, so b^(dk) = nᵈ). The leaves and the upper levels are then of the same order, and the sum is Θ(n^(log_b a)). In the first row the leaves cost n^(log_b a), which is o(nᵈ) because a < bᵈ means log_b a < d, so they do not change the answer.

This is the **master theorem** for recurrences with f(n) = Θ(nᵈ): compare **a with bᵈ**. It is a proof for n a power of b; the same results hold for general n when the subproblem sizes are ⌊n/b⌋ and ⌈n/b⌉, and the more general statement with an arbitrary f(n) (three cases, plus a regularity condition for the third) is in the chapter [A2 — The Master Theorem: complete with all cases](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#3-the-master-theorem--complete-with-all-cases); the same chapter lists the cases where the theorem does *not* apply (a gap between cases, `n/log n`, non-monotone f). The classical D&C chapter has a short [recursion-tree derivation of the merge sort case](../../../../03_Algorithms/02c_Divide_And_Conquer.md#complexity-from-first-principles-recursion-tree-for-tn--2tn2--n) if you want a second view.

Check the theorem against exact values. The script evaluates each recurrence exactly (with T(1) = 1) and prints T(n)/g(n) for the Θ(g) the theorem predicts; a ratio that settles on a constant confirms the prediction:

```text
T(n)/g(n) for n = 2^k; a ratio that settles on a constant confirms Theta(g)
recurrence                 master theorem says              n=2^4     n=2^8    n=2^12    n=2^16
T(n) = 2T(n/2) + n         all levels equal: n log n        1.250     1.125     1.083     1.062
T(n) = 2T(n/2) + 1         leaves dominate: n               1.938     1.996     2.000     2.000
T(n) = 4T(n/2) + n         leaves dominate: n^2             1.938     1.996     2.000     2.000
T(n) = 3T(n/2) + n         leaves dominate: n^1.585         2.605     2.922     2.985     2.997
T(n) = 2T(n/2) + n^2       root dominates: n^2              1.938     1.996     2.000     2.000
T(n) = T(n/2) + 1          all levels equal: log n          1.250     1.125     1.083     1.062
```

Every row settles on a constant, which is the numerical evidence for the prediction (the proof is the geometric sum above). Merge sort's ratio to n log₂ n is 1.06 at 65,536 and still falling, because the exact value is n log₂ n + n and the extra n becomes negligible. Work three rows by the table. For T(n) = 4T(n/2) + n we have a = 4 and bᵈ = 2¹ = 2, so r = 2 > 1 and the leaves dominate: Θ(n^(log₂ 4)) = Θ(n²), matching the ratio 2.000. For T(n) = 3T(n/2) + n, r = 3/2 > 1 and the exponent is log₂ 3 ≈ 1.585. For T(n) = 2T(n/2) + n², a = 2 < bᵈ = 4, so r = ½ < 1 and the root dominates: Θ(n²). Compare the second and third rows of the table: the same ratio 2.000 comes from different mechanisms, the first from many cheap leaves and the second from one expensive root, which is why you identify the case before quoting the result.

The tree for the third row shows what "the leaves dominate" looks like. In T(n) = 3T(n/2) + n with n = 16 the work per level grows by a factor of 3/2:

```text
recursion tree of T(n) = 3T(n/2) + n for n = 16: work grows by 3/2 per level, the leaves dominate
  level 0:   1 subproblems of size 16, work 16
  level 1:   3 subproblems of size  8, work 24
  level 2:   9 subproblems of size  4, work 36
  level 3:  27 subproblems of size  2, work 54
  level 4:  81 subproblems of size  1, work 81
  total = 211   T(16) = 211   (closed form 3n^1.585 - 2n = 211)
```

The last level alone (81) is more than a third of the total. Compare this with the merge sort tree above where every level cost 16.

**Why this matters: saving one recursive call.** Suppose a multiplication-like algorithm splits a problem into 4 half-size problems and combines in linear time. Then T(n) = 4T(n/2) + n = Θ(n²). If an algebraic trick reduces the 4 calls to 3 (this is what Karatsuba's integer multiplication does), the recurrence becomes T(n) = 3T(n/2) + n = Θ(n^1.585). The script computes the exact values for n = 2¹⁶:

```text
saving one recursive call (4 calls -> 3 calls on halves, linear combine), n = 2^16:
  T4(n) = 8589869056   T3(n) = 129009091   ratio 66.6
```

Removing one of four subproblems makes the algorithm about 67 times cheaper at n = 65,536, and the gap keeps growing with n, because it is a difference in the *exponent*. This is why the number of recursive calls and the shrink factor, a and b, are the quantities to optimise first.

A last warning: the master theorem needs the subproblem sizes to be a *constant fraction* of n. Subtractive recurrences like T(n) = T(n−1) + n and T(n) = 2T(n−1) + 1 (Section 6) must be unrolled. And when f(n) is not a power of n, as in T(n) = 2T(n/2) + n log₂ n, build the tree: level i has 2ⁱ nodes of size n/2ⁱ and total work n · log₂(n/2ⁱ), so the sum over the k levels is n · (k + (k−1) + … + 1) ≈ n k²/2, which is **Θ(n log² n)**. The script confirms it: T(n)/(n log₂² n) settles near 0.5.

```text
T(n) = 2T(n/2) + n log2 n (not of the form n^d): T(n)/(n log2(n)^2)
  2^4: 0.688  2^8: 0.578  2^12: 0.549  2^16: 0.535  2^20: 0.527
```

```mermaid
flowchart TD
    Start["Recurrence T(n) = a T(n/b) + f(n)"]
    Start --> Q1{"Is the size reduced by a constant factor b > 1?"}
    Q1 -->|"no, by a constant amount"| Unroll["Unroll: T(n-1) + n gives n squared; 2T(n-1) + 1 gives 2 to the n"]
    Q1 -->|"yes"| Q2{"Is f(n) = c n to the d?"}
    Q2 -->|"no"| Tree["Draw the tree, sum the level totals"]
    Q2 -->|"yes"| Cmp["Compare a with b to the d"]
    Cmp -->|"a less than b^d"| Root["Theta of n to the d (root dominates)"]
    Cmp -->|"a equals b^d"| Equal["Theta of n to the d times log n (all levels equal)"]
    Cmp -->|"a greater than b^d"| Leaves["Theta of n to the log base b of a (leaves dominate)"]
```

**How to read this diagram.** Start at the top with the recurrence and follow the questions. The first question separates divide-and-conquer (shrink by a factor) from subtractive recurrences, which must be unrolled. The second question checks that the combine cost is a power of n; if it is not, fall back on the recursion tree, which always works. The last question is the master theorem itself, a single comparison of a with bᵈ. The thing to notice is that **every branch ends in a sum over the tree's levels**; the theorem is a shortcut for that sum, not a different idea.

---

🔬 **Section Challenge — Recurrences**

**Challenge 6 (Calculation):** Solve T(n) = 7T(n/2) + n² with the master theorem, and compare the result with 4T(n/2) + n² at n = 1,024.

<details><summary>Answer</summary>

For 7T(n/2) + n²: a = 7, b = 2, d = 2, so bᵈ = 4 and a = 7 > 4, the leaves dominate: **T(n) = Θ(n^(log₂ 7)) = Θ(n^2.807)**. (This is the recurrence of Strassen's matrix multiplication, where seven half-size products replace the obvious eight.) For 4T(n/2) + n²: a = 4 = bᵈ, so every level does equal work and T(n) = Θ(n² log n). The script evaluates both exactly at n = 1,024 (with T(1) = 1): 4T(n/2) + n² costs 11,534,336 steps and 7T(n/2) + n² costs 657,710,813, a factor of 57 more. Seven calls are the better recursion only if they replace *eight* (Strassen's situation, Θ(n³) down to Θ(n^2.807)); next to a four-call recurrence with the same combine cost they are worse. Compare recurrences for the same problem, never across problems.

</details>

**Challenge 7 (Reasoning):** The recurrence T(n) = 2T(n/2) + n/log₂ n falls into a gap of the master theorem for f(n) = Θ(nᵈ). How would you still get its order of growth?

<details><summary>Answer</summary>

Draw the tree. Level i has 2ⁱ nodes of size n/2ⁱ, so the level's work is 2ⁱ · (n/2ⁱ)/log₂(n/2ⁱ) = n/(k − i) where k = log₂ n. Summing over i = 0 … k−1 gives n · (1/k + 1/(k−1) + … + 1/1) = n · H_k, the harmonic number H_k ≈ ln k. So T(n) = Θ(n log log n). (The chapter [A2 — when the master theorem does not apply](../../../../03_Algorithms/A2_Complexity_FirstPrinciples.md#when-the-master-theorem-does-not-apply) quotes the same result.) The recursion tree is the general tool; the master theorem is its special case where the level sums are geometric.

</details>

**Challenge 8 (Design):** You can solve a problem of size n in Θ(n²) by brute force, or divide it into 3 subproblems of size n/2 and combine in Θ(n). Decide whether the divide-and-conquer version is better, and say what would change your mind.

<details><summary>Answer</summary>

T(n) = 3T(n/2) + n has a = 3, bᵈ = 2, so it is Θ(n^1.585), asymptotically better than n². At n = 2¹⁶ the script shows how much: 3T(n/2) + n costs 129,009,091 steps against 8,589,869,056 for the 4-call version, whose growth equals brute force's. What would change the decision: (1) the constants (a combine step of 50n instead of n moves the crossover to larger n; compute T for your n rather than trusting the exponent), (2) the recursion overhead (function calls, extra memory), and (3) a cutoff: practical implementations switch to the simple method below some size, as hybrid sorts do. The theory says which wins as n grows; the counts say where.

</details>

---

## 8. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| "My O(n log n) code is slower than the O(n²) code on my test" | The test is small, or the constants differ | Count operations for the real n; compare the formulas, not the labels | Choose by the count at the n you will see; keep the simple algorithm for small n |
| A bound is quoted without a case | Best, worst and average are mixed up | Ask "worst case over what, average over which distribution?" | Name the case: Θ(n) best, Θ(n²) worst and average for insertion sort |
| Claiming Θ where only O is proved | An upper bound was shown, the lower bound was not | Check that both inequalities have constants | Prove Ω as well, or write O |
| Dropping a term that is not lower-order | A product was treated as a sum (an inner loop that scales with n) | Count the loop nest line by line (Section 3) | Multiply nested counts, add sequential counts |
| A recurrence solved with the wrong case | a was compared with b instead of bᵈ; or the combine cost was forgotten | Evaluate the recurrence numerically for n = 2⁴ … 2¹⁶ and look at T(n)/g(n) | Draw the tree for one small n and add the levels |
| A solution "proved" by induction that has the wrong constant in the base case | The hypothesis was not checked at the smallest n | Test the claim at n₀ and at n₀ + 1 | Start the induction at a larger n₀, or enlarge the constant |
| Exponential time from a recurrence that looks harmless | The problem shrinks by one, not by a factor | The recurrence has T(n−1) or T(n−2) | Look for overlapping subproblems or a way to halve the size (Week 13 returns to this) |

## 9. Summary

- Compare algorithms by **counting operations in the RAM model**, never by timing; the count is machine-independent and can be derived on paper.
- The count depends on the input: **worst case** (a guarantee), **best case** (a capability), **average case** (valid only for a stated distribution). Insertion sort is Θ(n) best, Θ(n²) worst, about n²/4 comparisons on average; linear search averages (n+1)/2 on a uniform present key.
- **O** is an upper bound, **Ω** a lower bound, **Θ** both; to prove one, produce c and n₀; to refute one, show that no constants work. Drop constants and lower-order terms, never exponents.
- A recursive algorithm gives a **recurrence**; solve it by **unrolling**, by **drawing the recursion tree**, or by **substitution** (induction). The master theorem is the tree's geometric sum: compare **a with bᵈ** and the root, all levels, or the leaves dominate.
- Constants decide where two bounds cross; use counts for your actual n.

**Next:** L02 applies this machinery to the first data structure with a *non-obvious* cost: the dynamic array, whose single operations are sometimes linear but whose sequences are not. You will need the idea of a *sum of costs over a sequence* rather than the cost of one call.

## Reading

- algs4 §1.4 *Analysis of Algorithms* (read before Sheet 1, Exercises 1 to 3).
- Erickson Ch 1 *Recursion* (read before Exercise 3 of Sheet 1).

Section numbers and titles were checked against each book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the books'.
