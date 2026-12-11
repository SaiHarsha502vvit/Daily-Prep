> **Navigation**: [← B2-ADS syllabus](../README.md) · Weeks 1 to 3 · Lectures: [L01](../lectures/L01_Analysing_Algorithms.md), [L02](../lectures/L02_Dynamic_Arrays_And_Amortised_Analysis.md), [L03](../lectures/L03_Linked_Lists_Stacks_Queues_Deques.md) · Lab: [Lab 1](../labs/LAB1_Dynamic_Arrays_And_Deques.md)

# Exercise Sheet 1 — Analysis and Sequences

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md): 1 analyse in the RAM model and solve recurrences, 2 derive amortised cost and choose between sequence structures, 10 compare implementations by counted operations) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Every number that comes from counting or evaluating was checked by running [`sheet1_check.py`](../labs/lab1/sheet1_check.py) (Windows 11, Python 3.13.14), and the structures used in Exercises 6 to 8 are the ones of [Lab 1](../labs/LAB1_Dynamic_Arrays_And_Deques.md) and [L03](../lectures/L03_Linked_Lists_Stacks_Queues_Deques.md). Exercises 1 to 3 go with L01, Exercises 4 and 5 with L02, Exercises 6 to 8 with L03, Exercises 9 and 10 with all three.

---

## Exercise 1 ★ — Count the innermost statement (outcome 1)

For n = 100, state exactly how many times `work()` runs in (a), (b) and (c), and give the Θ class in terms of n. For (d) take n = 1,000 and give a Θ class with a justification.

```text
(a) for (i = 0; i < n; i += 3)                work();
(b) for (i = 0; i < n; i++) for (j = i; j < n; j++)   work();
(c) for (j = 1; j < n; j *= 2)               work();
(d) for (i = 1; i <= n; i++) for (j = i; j <= n; j += i)   work();
```

<details><summary>Solution</summary>

(a) The index takes the values 0, 3, 6, …, 99, so **34** runs = ⌈n/3⌉, which is Θ(n). (b) For each i the inner loop runs n − i times: n + (n − 1) + … + 1 = n(n + 1)/2 = **5,050**, Θ(n²). (c) j = 1, 2, 4, …, 64 (the next value, 128, is not below 100): **7** runs = ⌈log₂ n⌉, Θ(log n). (d) For a fixed i the inner loop visits i, 2i, 3i, … up to n, which is ⌊n/i⌋ values. The total is the sum of ⌊n/i⌋ for i = 1 … n. Each term lies between n/i − 1 and n/i, so the total lies between n·Hₙ − n and n·Hₙ, where Hₙ = 1 + 1/2 + … + 1/n satisfies ln n ≤ Hₙ ≤ ln n + 1. The total is therefore **Θ(n log n)**; for n = 1,000 the count is **7,069** (between n·Hₙ − n = 6,485 and n·Hₙ = 7,485, and close to n ln n = 6,908).

**Grading.** Full: all four counts or classes right, with the sum for (b) and a bound argument for (d). Partial: classes right but exact counts missing, or (d) answered Θ(n²) from "two nested loops" without looking at the inner range. None: (b) answered Θ(n) or (d) answered Θ(n²) with no analysis.

</details>

## Exercise 2 ★ — A proof from the definition (outcome 1)

(a) Prove from the definition that f(n) = 5n² − 20n + 100 is Θ(n²): give constants c₁, c₂ and a threshold n₀. (b) Prove that n³ is not O(n²). (c) Is 2^(n/2) = O(2ⁿ)? Is 2ⁿ = O(2^(n/2))?

<details><summary>Solution</summary>

(a) **Lower bound.** f(n) − 4n² = n² − 20n + 100 = (n − 10)² ≥ 0 for every n, so f(n) ≥ 4n² and c₁ = 4 works with n₀ = 1. **Upper bound.** For n ≥ 10 we have 100 ≤ n², and −20n ≤ 0, so f(n) ≤ 5n² + 100 ≤ 6n²; take c₂ = 6, n₀ = 10. (The script confirmed 4n² ≤ f(n) for n up to 200,000 and f(n) ≤ 6n² for 10 ≤ n ≤ 200,000; for n = 1 … 4 the upper bound with 6 genuinely fails, which is why n₀ = 10 is needed.) Hence f = Θ(n²).
(b) Suppose n³ ≤ c · n² for all n ≥ n₀. Dividing by n² > 0 gives n ≤ c for all n ≥ n₀. Choose n = max(n₀, ⌈c⌉ + 1): then n ≥ n₀ and n > c, a contradiction.
(c) 2^(n/2) ≤ 1 · 2ⁿ for all n ≥ 0, so **yes**. Conversely 2ⁿ ≤ c · 2^(n/2) would give 2^(n/2) ≤ c for all n ≥ n₀, which fails once n/2 > log₂ c, so **no**. The base of an exponent is part of the growth rate: 2ⁿ = (√2)ⁿ · (√2)ⁿ is *not* of the same class as (√2)ⁿ.

**Grading.** Full: constants given and the inequalities verified; the contradiction argument for (b); both answers to (c) with reasons. Partial: constants guessed without verifying the inequality, or (b) argued by "n³ grows faster" without constants. None: "O(n²) because the highest term is n²" without any inequality for a proof question.

</details>

## Exercise 3 ★★ — Solve the recurrences (outcome 1)

Solve with the master theorem of L01 (compare a with bᵈ) and then confirm the exact solution by induction for n a power of b: (a) T(n) = 3T(n/3) + n; (b) T(n) = 8T(n/2) + n²; (c) T(n) = 2T(n/4) + √n. In all three T(1) = 1.

<details><summary>Solution</summary>

(a) a = 3, b = 3, d = 1, bᵈ = 3 = a: every level costs n, there are log₃ n levels, so **T(n) = Θ(n log n)**. Exact: T(n) = n log₃ n + n. *Induction:* T(1) = 1 = 0 + 1. If T(n/3) = (n/3)(log₃ n − 1) + n/3, then T(n) = 3T(n/3) + n = n(log₃ n − 1) + n + n = n log₃ n + n. ✓ (The script confirmed T(3¹²) = 6,908,733 = 3¹² · 12 + 3¹².)
(b) a = 8, b = 2, d = 2, bᵈ = 4 < 8: the leaves dominate, **T(n) = Θ(n^(log₂ 8)) = Θ(n³)**. Exact: T(n) = 2n³ − n². *Induction:* T(1) = 2 − 1 = 1; if T(n/2) = 2(n/2)³ − (n/2)² = n³/4 − n²/4, then 8T(n/2) + n² = 2n³ − 2n² + n² = 2n³ − n². ✓ (Script: T(2¹⁶) = 562,945,658,454,016 = 2n³ − n².)
(c) a = 2, b = 4, d = ½, bᵈ = 4^(1/2) = 2 = a: every level costs the same, √n (level i has 2ⁱ nodes of size n/4ⁱ, each costing √n/2ⁱ), and there are log₄ n levels plus the leaves, **T(n) = Θ(√n log n)**. Exact: T(n) = √n (log₄ n + 1). *Induction:* T(1) = 1; if T(n/4) = (√n/2)(log₄ n − 1 + 1) = (√n/2) log₄ n, then 2T(n/4) + √n = √n log₄ n + √n. ✓ (Script: T(4¹²) = 53,248 = 4096 · 13.)

**Grading.** Full: correct class for all three with the case identified (a versus bᵈ) and an exact solution or tree argument. Partial: correct classes without justification, or the master theorem applied with the wrong comparison (a with b instead of bᵈ). None: any class obtained by "divide and conquer is n log n".

</details>

## Exercise 4 ★★ — A different growth factor (outcome 2)

A dynamic array triples its capacity when full (starting at capacity 4) instead of doubling. (a) Show with the **accounting method** how many coins each append must be charged, and conclude an amortised bound. (b) State the largest possible fraction of the capacity that can be unused right after a resize. (c) State the total number of element copies for n appends as a bound of the form c · n.

<details><summary>Solution</summary>

(a) A resize from capacity c to 3c happens when the size is c and copies c elements. Since the previous resize (from c/3 to c) there have been **2c/3** appends (the array went from c/3 elements to c). Each deposits x coins, so we need x · (2c/3) ≥ c, i.e. **x = 1.5**. Charge each append **2.5 coins**: 1 for its own write and 1.5 stored on the element. The credit never goes negative (for the first resize, at size 4, the four appends hold 6 ≥ 4 coins), so n appends cost at most 2.5 n and **append is amortised O(1)** with constant 2.5. (b) After a resize from c to 3c the array holds c + 1 elements in 3c slots, so up to **two thirds** of the capacity is unused (1 − 1/g with g = 3). (c) Copies = total cost − writes ≤ 2.5n − n = **1.5n**, which agrees with the formula n · g/(g − 1) = 1.5n of L02. Counting for n = 1 … 2,999 and for 10⁴, 10⁵, 10⁶ gave a largest ratio of copies to n of 1.4988, below the bound.

**Grading.** Full: 1.5 coins stored per append (or 2.5 charged), with the "2c/3 appends since the last resize" argument; two-thirds unused; 1.5n. Partial: the correct result obtained by quoting g/(g − 1) without the accounting argument, or the coins computed with c/2 instead of 2c/3 appends. None: "tripling is O(n) per append".

</details>

## Exercise 5 ★★ — A shrink threshold of one third (outcome 2)

A dynamic array doubles when full and halves its capacity as soon as the size is at most **one third** of the capacity (instead of one quarter). (a) After a shrink from capacity C, how full is the array? (b) For the worst repeating cycle, how many element copies per operation does the structure make? (c) Does the amortised bound survive? Compare with the quarter rule.

<details><summary>Solution</summary>

(a) After the shrink the array holds C/3 elements in capacity C/2, so it is 2/3 **full**. (b) Use the formula of L02, Challenge 5, with t = 1/3: one cycle of removals and appends copies (t + ½)C elements in 2C(½ − t) operations, i.e. (t + ½) / (2(½ − t)) = (5/6) / (1/3) = **2.5 copies per operation**; a simulation of the cycle gave 2.56. (c) Yes: the cost per operation is a **constant** for every threshold t < ½, so the amortised bound survives with constant about 2.5 instead of 1.5 for t = ¼. The closer t gets to ½, the larger the constant (49.5 at t = 0.49), and at t = ½ the array is full right after a shrink and the cost is unbounded: that is the thrashing of the naive rule.

**Grading.** Full: 2/3 full, 2.5 copies per operation with the cycle argument, and the conclusion that any t < ½ gives O(1) with a growing constant. Partial: 2.5 obtained without the cycle argument, or the claim that one third thrashes. None: "shrinking always costs O(n)".

</details>

## Exercise 6 ★★ — Circular buffer arithmetic (outcome 2)

A circular buffer of capacity 16 has `head = 13` and `size = 7`. (a) In which slots are the elements, front to back, and where does `addLast` write? (b) After four `addFirst` calls, what are `head`, `size` and the slots in use? (c) The buffer (capacity 8, `head = 5`, `size = 8`) is full and must double. State the slots to copy, in order, into the new array, and say what goes wrong if the code instead copies slots 0 … 7 in physical order.

<details><summary>Solution</summary>

(a) Element i is in slot (13 + i) mod 16: **13, 14, 15, 0, 1, 2, 3**, in front-to-back order. The next free slot is (13 + 7) mod 16 = **4**. (b) Each `addFirst` moves the head one slot to the left: 12, 11, 10, then 9. After four calls `head = 9` and `size = 11`; the slots in use are **9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3**, and the next free slot is still 4. In Java the update must be `head = (head - 1 + cap) % cap`; with a bare `% cap` the step from 0 would produce −1. (c) The logical order is slots **5, 6, 7, 0, 1, 2, 3, 4**. Copy the run 5 … 7 first (3 elements) and then the run 0 … 4 (5 elements) into slots 0 … 7 of the new array, and set `head = 0`. Copying the physical order 0 … 7 into slots 0 … 7 and resetting `head` to 0 makes the element from old slot 0 (the 4th in logical order) the front, so the order is **rotated**; keeping `head = 5` makes the new, larger deque read slots 5, 6, 7 and then the *empty* slots 8, 9, 10, … instead of wrapping to the elements in slots 0 … 4. This is the failure of the "resize copies in physical order" implementation in the Lab 1 grader table.

**Grading.** Full: all three parts, with the formula (head + i) mod cap and the logical-order copy. Partial: (a) and (b) right, (c) copy order wrong or `head` not reset. None: slots computed as head + i without the modulus.

</details>

## Exercise 7 ★★ — Linked queues and what a sentinel buys (outcome 2)

(a) A queue is a singly linked list with **only** a head pointer. `enqueue` walks to the last node and appends; `dequeue` removes the head. How many pointer hops do 1,000 enqueues make in total? What single addition makes `enqueue` O(1)? (b) With that addition, which of the two ends can the list serve in O(1), and what operation is still Θ(n)? (c) Write the body of `removeLast` for the sentinel deque of L03 and state how many pointer writes it makes.

<details><summary>Solution</summary>

(a) The k-th enqueue (k = 0, 1, …) starts at the head and walks k nodes, so the total is 0 + 1 + … + 999 = **499,500 hops** = n(n − 1)/2, which is Θ(n²) for n enqueues. Adding a **tail pointer** makes `enqueue` O(1): `tail.next = new node; tail = new node`. (b) Insertion and removal at the **head** and insertion at the **tail** are O(1); **`removeLast` is Θ(n)**, because the new tail is the predecessor of the old tail and a singly linked list cannot step backwards. A queue (enqueue at the tail, dequeue at the head) therefore needs only the operations that are O(1). (c) `if (size == 0) throw new NoSuchElementException("empty"); return unlink(sentinel.prev);`. `unlink` makes **2 pointer writes** (`n.prev.next = n.next; n.next.prev = n.prev`); the sentinel ring has no null pointers, so there is no special case for a one-element list.

**Grading.** Full: 499,500 with the sum, the tail pointer, `removeLast` Θ(n) with the predecessor argument, and the code with the empty guard. Partial: the code without the emptiness guard (the L03 Challenge 2 failure), or hop count as n². None: answering that a singly linked list can remove at the tail in O(1) because it has a tail pointer.

</details>

## Exercise 8 ★★ — A queue from two stacks (outcome 2)

A queue is built from two stacks `in` and `out` as in L03, Section 13. Perform: enqueue 1, 2, 3; dequeue; dequeue; enqueue 4, 5; dequeue; dequeue; dequeue. (a) What do the five dequeues return? (b) How many moves (a pop plus a push counts as one) are made in total, and which dequeues pour? (c) Using the potential Φ = |in|, give the amortised cost of enqueue and of dequeue (counting an ordinary push or pop as 1 and a move as 1), and conclude a bound for m operations.

<details><summary>Solution</summary>

(a) **1, 2, 3, 4, 5**, in the order of enqueueing. (b) The first dequeue finds `out` empty and pours 3 elements (**3 moves**) and returns 1. The second returns 2 from `out`. After enqueue 4, 5 the stack `in` holds [4, 5]. The third dequeue returns 3 (still in `out`, no pour). The fourth dequeue finds `out` empty and pours the two elements of `in` (**2 moves**), returning 4; the fifth returns 5. Total **5 moves**, equal to the number of enqueues (each element moves exactly once). The script confirmed the order and the total. (c) **Enqueue:** actual cost 1, Φ rises by 1, amortised **2**. **Dequeue without a pour:** actual 1, Φ unchanged, amortised **1**. **Dequeue with a pour of k elements:** actual k (moves) + 1 (the pop), Φ falls by k, amortised **1**. Every operation has amortised cost at most 2, Φ ≥ 0 and Φ(start) = 0, so m operations cost at most **2m**. The worst *single* dequeue is Θ(n), which the amortised bound does not rule out.

**Grading.** Full: order, 5 moves, both pours identified, and the amortised table with the potential. Partial: correct moves without the potential argument, or the amortised dequeue given as k + 1. None: claiming each dequeue costs O(n) for this structure without noticing that elements are moved once.

</details>

## Exercise 9 ★★★ — Choose and justify with counts (outcomes 2 and 10)

(a) A service keeps the most recent 10⁶ log events in memory. It receives 10⁷ events in a run; each new event is added at the back, and once the buffer holds 10⁶ events every new event also drops the oldest from the front. The operations are add-at-back and drop-at-front; reading is by position from the front. Compare `ArrayList` with `remove(0)` against a circular buffer, in element moves, over the run. (b) A cache holds 10⁵ entries; on every hit the entry must move to the front of the recency order. Over 10⁶ hits at uniformly random positions, compare an array that shifts with a doubly linked list with a sentinel, counting element moves and pointer writes. State what the linked list needs besides pointers to be usable (this is where counting alone stops).

<details><summary>Solution</summary>

(a) The run has 10⁷ − 10⁶ = 9 × 10⁶ drops, and each `remove(0)` on a full buffer of 10⁶ elements shifts 999,999 of them: **8,999,991,000,000 ≈ 9 × 10¹² moves**. A circular buffer of capacity 10⁶ (pre-sized) moves **no** elements on a drop (it advances `head`), so the run needs only the writes of the 10⁷ adds and zero copies if the capacity is reserved; with the doubling rule and no reservation the copies for the growth to 10⁶ are fewer than 2 × 10⁶, which is negligible against 9 × 10¹². **Choose the circular buffer.** (b) With an array, moving the entry at position i to the front shifts i elements; for a uniformly random position the average is (n − 1)/2 = 49,999.5, so 10⁶ hits cost about **5 × 10¹⁰ moves**. With a doubly linked list with a sentinel, a hit unlinks the node (2 writes) and relinks it after the sentinel (4 writes): **6 pointer writes per hit, 6 × 10⁶ in total**, about 8,000 times fewer operations. The list needs a way to *reach the node* in O(1), normally a hash table from key to node: without it, finding the entry is Θ(n) hops and the advantage disappears (L03, Section 2). The lookup cost of the hash table is the subject of L04 and is not counted here.

**Grading.** Full: both quantities with the formula and the right structure, and the reachability remark in (b). Partial: right structures without counts, or (a) answered "linked list" without noticing the per-element allocation (a circular buffer is also O(1) at both ends and allocates once). None: "use an array because it is faster" with no operation count.

</details>

## Exercise 10 ★★★ — A potential function for a binary counter (outcome 2)

A k-bit binary counter starts at 0. `increment` flips the trailing 1-bits to 0 and then flips the lowest 0-bit to 1; its cost is the number of bits flipped. (a) What is the worst-case cost of a single increment? (b) Use the potential Φ = (number of 1-bits) to show that the amortised cost of an increment is at most 2. (c) Give the exact total number of flips for n = 1,000 increments and compare with the bound.

<details><summary>Solution</summary>

(a) An increment of a counter whose lower k − 1 bits are all 1 (for example 0111…1) flips k − 1 ones to zero and one zero to one: **k flips**, the cost is Θ(k) for a single operation. (b) Suppose an increment flips t trailing 1-bits to 0 and one 0-bit to 1. Its actual cost is **t + 1**. The number of 1-bits changes by −t + 1, so ΔΦ = 1 − t. The amortised cost is (t + 1) + (1 − t) = **2** for every increment. Φ ≥ 0 and Φ(start) = 0, so m increments cost at most **2m** flips, although a single one may cost k. (c) By simulation, 1,000 increments from 0 flip **1,994** bits. The exact formula for n increments starting from 0 is 2n − (the number of 1-bits of n); 1,000 = 1111101000₂ has six 1-bits, so 2,000 − 6 = 1,994, below the bound 2n = 2,000. The same potential reasoning gives the same answer as for the dynamic array: the potential **stores** the cost that a future expensive operation will spend.

**Grading.** Full: Θ(k) worst case, the telescoping computation giving 2, and the exact total 1,994. Partial: bound 2n derived by the aggregate method (the lowest bit flips n times, the next n/2 times, and so on, total below 2n) without a potential function. None: "O(k) per increment so O(kn)" for the total of n increments.

</details>
