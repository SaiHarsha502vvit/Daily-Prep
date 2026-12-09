> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 2 · Previous: [L01 Analysing algorithms](L01_Analysing_Algorithms.md) · Lab: [Lab 1](../labs/LAB1_Dynamic_Arrays_And_Deques.md) · Exercises: [Sheet 1](../exercises/SHEET1_Analysis_And_Sequences.md)

# L02 — Dynamic Arrays and Amortised Analysis

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) derive, by counting copies, why growing an array by a constant needs Θ(n²) copies for n appends and growing by a factor needs Θ(n); (2) prove that append is amortised O(1) with the aggregate, accounting and potential methods; (3) explain why shrinking at half-full thrashes and shrinking at one quarter does not, with a potential-function proof; (4) state what an amortised bound does and does not promise; (5) choose a growth factor from a memory and latency budget. |
| **Prerequisites** | L01 (counting operations, Θ, geometric sums); B1-PROG (Java arrays) |
| **Reading** | ODS Ch 2 *Array-Based Lists* |
| **Time** | 2 hours lecture, 4 hours reading and lab |
| **Verified on** | Windows 11, JDK 1.8.0_211, Python 3.13.14. Every number below was printed by [`GrowthMeasure.java`](../labs/lab1/GrowthMeasure.java), [`ShrinkMeasure.java`](../labs/lab1/ShrinkMeasure.java) or [`ListCapacity.java`](../labs/lab1/ListCapacity.java) in [`../labs/lab1/`](../labs/lab1/). |

---

## 1. The problem: an array has a fixed size and your data does not

A Java array is allocated with a length that can never change. Reading or writing `a[i]` is a single step (the RAM model of L01), and that is its great strength; its weakness is that you must say how many elements you want **before** you know. A program that reads records until the input ends, a log that keeps growing, a result list whose size depends on the data: all need a sequence that can *grow*.

The only thing a fixed-size array permits is to **allocate a bigger one and copy the old elements into it**. A dynamic array (Java's `ArrayList`, C++'s `std::vector`, Python's `list`) hides exactly this behind an `append` operation. It stores three things: the array itself, its **capacity** (the length of the array), and its **size** (the number of slots in use). `append` writes into slot `size` when `size < capacity`; when the array is full it first allocates a new array, copies every element, and only then writes. The question this lecture answers is not *whether* that works but *how much it costs*, and the answer depends entirely on **how much bigger the new array is**.

```mermaid
flowchart TD
    A["append(x)"] --> Full{"size == capacity?"}
    Full -->|"no"| W["data[size] = x"]
    Full -->|"yes"| N["allocate a new array with the new capacity"]
    N --> C["copy the size old elements into it"]
    C --> S["use the new array; the old one is garbage"]
    S --> W
    W --> I["size = size + 1"]
```

**How to read this diagram.** Follow the two paths from the top. The left path is the common one: a single write, one step. The right path is the rare one: allocate, copy all `size` elements, then write. The thing to notice is that the right path costs a number of steps equal to the **current size**, so a single `append` can be as slow as Θ(n), while most appends are Θ(1). What matters is how often the slow path is taken, which the capacity rule controls.

## 2. Measured: grow by a constant, or by a factor?

The cost that matters is **element copies** (each is a read plus a write; allocation and the single write per append add a constant per operation). The script [`GrowthMeasure.java`](../labs/lab1/GrowthMeasure.java) counts copies for n appends into an array that starts with capacity 4, under six rules for the new capacity. **Predict before you read the table:** if a resize adds 16 slots each time, how many copies will 10,000 appends need? (Hint: how many resizes are there, and how large is the array at the k-th one?)

```text
rule                      n=1000                 n=10000                n=100000               n=1000000
+1              499494 (499.49/n)      49994994 (4999.50/n)    4999949994 (49999.50/n)  499999499994 (499999.50/n)
+16              31500 ( 31.50/n)       3122500 (312.25/n)     312475000 (3124.75/n)   31249750000 (31249.75/n)
+1024                4 (  0.00/n)         46120 (  4.61/n)       4867464 ( 48.67/n)     488222532 (488.22/n)
x1.5              2131 (  2.13/n)         24278 (  2.43/n)        276515 (  2.77/n)       2099747 (  2.10/n)
x2                1020 (  1.02/n)         16380 (  1.64/n)        131068 (  1.31/n)       1048572 (  1.05/n)
x4                 340 (  0.34/n)          5460 (  0.55/n)         87380 (  0.87/n)        349524 (  0.35/n)
```

Read the columns by multiplying n by 10 each time.

- **`+1`, `+16`, `+1024` (add a constant):** the count grows by about **100** for every tenfold increase of n, and the copies per append (in brackets) grow by 10. That is quadratic growth. Every constant rule loses eventually: `+1024` looks excellent at n = 1,000 (4 copies, because one resize covers everything) and awful at n = 10⁶ (488 copies per append).
- **`×1.5`, `×2`, `×4` (multiply by a factor):** the count grows by 10 for a tenfold increase, and the copies per append stay between 0.3 and 3. That is linear growth, so each append costs a constant number of copies *on average*.

**Derivation for a constant increment k.** Resizes happen when the array is full, at sizes 4, 4 + k, 4 + 2k, …, up to n. There are about n/k of them, and the j-th copies about jk elements, so the total is k(1 + 2 + … + n/k) ≈ k · (n/k)²/2 = **n²/(2k)**. For k = 16 and n = 10,000 that is 10⁸/32 = 3,125,000, and the table shows 3,122,500. For k = 1 and n = 1,000 it is 500,000 (table: 499,494). A constant increment divides the quadratic by k, but the exponent stays 2; this is the same Σ i = n(n+1)/2 as in L01, now paying for it in copies.

**Derivation for doubling.** The capacity goes 4, 8, 16, …, and each resize copies as many elements as the old capacity. If the last resize before append n happened at capacity 2ʲ (so 2ʲ < n ≤ 2ʲ⁺¹), then

```text
copies = 4 + 8 + ... + 2^j = 2^(j+1) - 4 < 2n - 4.
```

A geometric series is dominated by its last term, and the last term is less than n. For n = 100,000, 2¹⁶ = 65,536 < n ≤ 131,072 = 2¹⁷, so copies = 2¹⁷ − 4 = **131,068**, exactly the table's entry. For n = 10⁶ the last resize copies 2¹⁹ = 524,288 elements and the total is 2²⁰ − 4 = 1,048,572, also exactly the table. The copies per append wander between 1 and 2 (1.05 at 10⁶, 1.64 at 10⁴) depending on how far n is past a power of 2, but they never exceed 2.

**Any factor g > 1 works.** If the last resize copies s < n elements, the one before copied s/g, the one before that s/g², and so on, so the total is at most s(1 + 1/g + 1/g² + …) = s · g/(g − 1) < n · g/(g − 1) (ignoring rounding). For g = 2 the bound is 2n, for g = 1.5 it is 3n (measured 2.77n at n = 10⁵), for g = 4 it is 1.33n (measured at most 0.87n). The factor trades **copies against wasted memory**: with factor g the array can be up to a fraction 1 − 1/g unused right after a resize, so g = 2 wastes up to half of the allocated space, g = 1.5 up to a third, g ≈ 1.125 an eighth (CPython's list grows by about this factor: capacity ratios of 1.126 to 1.129 between 1,000 and 3,000 elements were read from `sys.getsizeof` on Python 3.13), at the cost of a larger constant in front of n copies.

What the JDK does can be read off the running system. [`ListCapacity.java`](../labs/lab1/ListCapacity.java) reads the real capacity of `ArrayList` and `Vector` through reflection on JDK 8:

```text
ArrayList capacity after 0 appends: 0; changes at append #: 1->10  11->15  16->22  23->33  34->49  50->73  74->109  110->163  164->244  
after removing 190 of 200 elements the capacity is still 244
after trimToSize() it is 10
Vector capacity at start: 10; changes at append #: 11->20  21->40  41->80  81->160  161->320
```

`ArrayList` grows by a factor of 1.5 (10, 15, 22, 33, … each is the old capacity plus half of it, rounded down) and **never shrinks by itself**: after 190 removals the capacity is still 244 until `trimToSize()` is called. `Vector` doubles. Both are geometric, so both are amortised O(1) for append; a custom array that adds a constant is a bug, whatever the constant (the chapter's [Break 2 — resize cost amortization failure](../../../../02_Data_Structures/01b_Arrays/07_university_level_addendum_arrays_as_formal.md#break-2--resize-cost-amortization-failure) states the same rule: linear growth is a bug).

---

🔬 **Section Challenge — Growth rules**

**Challenge 1 (Calculation):** An array grows by 100 slots each time it is full, starting at capacity 100. How many element copies do n = 10⁶ appends need, to within 1%? Compare with doubling.

<details><summary>Answer</summary>

Resizes happen at sizes 100, 200, …, 999,900 (the next would be at 1,000,000, which is only reached by append 1,000,001). That is 9,999 resizes copying 100 + 200 + … + 999,900 = 100 · (9,999 · 10,000/2) = **4,999,500,000** elements, matching n²/(2k) = 10¹²/200 = 5 × 10⁹. Doubling needs fewer than 2n = 2 × 10⁶. The constant increment makes the work at least 2,500 times larger at this n (5 × 10⁹ against the 2 × 10⁶ bound; doubling really needs 1,048,572), even though 100 looks like a "big" increment.

</details>

**Challenge 2 (Reasoning):** A team picks growth factor 1.1 to save memory. What is the worst-case bound on copies per append, and what do they pay for the saved memory?

<details><summary>Answer</summary>

With g = 1.1 the bound is g/(g − 1) = 11 copies per append, against 2 for a factor of 2: still a constant, so appends are amortised O(1), but the guaranteed bound is 5.5 times larger. In return the unused part of the array is at most 1 − 1/1.1 ≈ 9% instead of 50%. They also do more resizes (about log₁.₁ n instead of log₂ n, i.e. about 7 times as many), each of which allocates a new array and leaves the old one for the garbage collector.

</details>

---

## 3. Amortised analysis: three ways to prove append is O(1)

L01 asked for the cost of **one run** of an algorithm on **one input**. A data structure is used through a **sequence of operations**, and the cost of one operation is a poor summary: `append` costs 1 most of the time and n sometimes. Reporting "O(n) per append" is true and useless, since no sequence of n appends costs n². The tool for this is **amortised analysis**.

**Definition.** An operation has **amortised cost a** if for every sequence of m operations starting from the initial (empty) state, the total actual cost is at most **a · m + b** for a constant b. It is a *worst-case guarantee on sequences*; it involves no probability. The three methods below are three ways to prove such a bound; they always give the same bound (not always with the same ease), and you should be able to use each.

Let the actual cost of an append be 1 (the write) plus the number of copies, starting from an empty array with capacity 4.

**Method 1: the aggregate method.** Bound the total, divide by m. For m appends the copies are less than 2m − 4 (Section 2), and the writes cost m, so the total is less than **3m**. The amortised cost per append is at most 3. This is the shortest proof; it works when you can sum the whole sequence in closed form, as here. Its weakness is that it needs the sequence to be one kind of operation: with a mix of appends and removals the sum is no longer a clean series.

**Method 2: the accounting method.** Charge each operation a fixed number of *coins* that may exceed its actual cost; keep the surplus as credit on the data structure; prove the credit never goes negative. For append, **charge 3 coins**: 1 pays for the write; the other **2 are placed on the new element**.

- *When a resize happens* at size c (the array is full), the c elements must be copied at a cost of c coins. Which elements hold coins? Those appended since the previous resize, which went from capacity c/2 to c: exactly **c/2 elements, each holding 2 coins = c coins**, enough to pay for the copy. (The older c/2 elements had their coins spent at the last resize.)
- After the resize no element holds any coin, and the next c/2 appends restock the credit before the next resize.
- The first resize (at size 4) has four elements with 2 coins each = 8 ≥ 4: fine.

The credit is never negative, so the total actual cost never exceeds the total charge, 3m, and the amortised cost is 3. **Why not charge 2?** Then only 1 coin is stored per append, i.e. c/2 coins at a resize that costs c; the credit goes negative. The counts confirm the proof is tight: for n = 100,000 the actual cost is n + 131,068 = 231,068, which exceeds 2n = 200,000 and is below 3n = 300,000.

**Method 3: the potential method.** Instead of attaching coins to elements, define a **potential function Φ(state) ≥ 0**, a number measuring the "stored energy" of the structure's current state. The **amortised cost** of operation i is

```text
amortised cost  =  actual cost  +  Φ(after) − Φ(before).
```

Summing over m operations, the potential terms telescope: **Σ actual = Σ amortised − Φ(end) + Φ(start) ≤ Σ amortised + Φ(start)**. So if every operation has amortised cost at most a, the total is at most a·m + Φ(start): precisely the definition. The art is in choosing Φ, and the right Φ is the one that is **large just before an expensive operation and drops by about the cost of that operation**.

For the dynamic array, the expensive operation is the resize at size = capacity, which copies `capacity` elements, and the array is "ready to resize" when it is nearly full. Use (with the minimum capacity 4):

```text
Φ(size, cap) = 2·size − cap          if size ≥ cap/2     (the array is at least half full)
Φ(size, cap) = cap/2 − size          if size < cap/2     (below half full; matters for removals in Section 4)
```

This function is never negative, and it is 0 exactly when the array is half full. Φ(start) = Φ(0, 4) = 2. For **append**:

| Case | Actual cost | ΔΦ | Amortised cost |
| --- | --- | --- | --- |
| No resize, size ≥ cap/2 before | 1 | +2 (Φ rises by 2 per element in this band) | **3** |
| No resize, size < cap/2 before | 1 | −1 (the array moves closer to half full) | **0** |
| Resize: size = cap, copy cap elements, then write | cap + 1 | Φ before = 2·cap − cap = cap; after: size = cap + 1, cap' = 2cap, Φ = 2(cap+1) − 2cap = 2, so ΔΦ = 2 − cap | (cap + 1) + 2 − cap = **3** |

The resize case is the heart of the method: the potential **cap** stored by the cheap appends is released exactly when the copy of **cap** elements is paid. Every append has amortised cost at most 3. The script checks this for every one of three million random operations rather than only for the cases above: the largest amortised cost it ever sees is exactly 3.0 (the removal rows are in the next section).

The three methods agree: m appends cost at most 3m (+2). They differ in what they ask of you. **Aggregate** needs a clean total. **Accounting** needs you to say *who pays*, which is the right mindset for "this element pre-paid its own copy". **Potential** needs a function but handles mixed operation sequences mechanically, because each case is a local calculation; that is why it is the method of choice for the structure in the next section. For more worked amortised proofs see the chapter's [cost table of the foundation example](../../../../14_Mental_Models/09_Complexity_Intuition.md#dynamic-array--cost-table-the-foundation-example), which lists the cost of each of the first nine appends for the same idea with initial capacity 1.

---

🔬 **Section Challenge — Amortised proofs**

**Challenge 3 (Debug):** A student argues "append costs n when the array is full, so n appends cost n · n = n², and the amortised cost is n." Which step is wrong, and what is the correct accounting?

<details><summary>Answer</summary>

The step "n appends each cost n" assumes **every** append is a full-array append. After a resize to capacity 2c, the next c − 1 appends are cheap, so full appends are rare: their sizes form 4, 8, 16, …, and their total is geometric (< 2n), not n · n. The amortised cost is O(1), not O(n). The student's bound is a valid upper bound on a *single* append and a very loose one on a sequence; amortised analysis exists to turn the first into the second.

</details>

**Challenge 4 (Calculation):** Use the potential function of this section to compute the amortised cost of the append that triggers the resize at capacity 8 (size 8, copies 8). Check Φ before and after.

<details><summary>Answer</summary>

Before: size = 8 = cap, so Φ = 2·8 − 8 = 8. The actual cost is 8 copies + 1 write = 9. After: cap' = 16, size = 9 ≥ 8 = cap'/2, so Φ = 2·9 − 16 = 2. Amortised cost = 9 + (2 − 8) = **3**. The potential 8 had been accumulated by the appends since the previous resize: right after it (size 5, capacity 8) Φ = 2·5 − 8 = 2, and each of the three cheap appends to sizes 6, 7 and 8 added 2, giving 2 + 6 = 8, which pays for the copy of 8 elements.

</details>

---

## 4. Shrinking without thrashing

Growth alone leaves a problem: a structure that held a million elements and now holds ten still owns a million slots. `ArrayList` accepts that (the capacity stayed at 244 after 190 removals above, until `trimToSize()`), because memory is usually cheaper than a rule that could cost time. If you do shrink, **the rule matters more than the idea.** The obvious rule mirrors the growth rule:

> **Naive rule:** after a removal, if the array is at most **half** full, allocate an array of half the capacity and copy the elements.

Run an adversary against it. Fill the array to 4,096 elements (capacity 4,096), remove down to 2,048, then alternate `append` and `removeLast` 10,000 times each. The moment the size reaches 2,048 the naive rule shrinks to capacity 2,048: the array is now **exactly full**. The next `append` must grow it back to 4,096 (copy 2,048), the next `removeLast` shrinks it again (copy 2,048), and so on forever: **every single operation copies about 2,048 elements**. [`ShrinkMeasure.java`](../labs/lab1/ShrinkMeasure.java) counts it:

```text
shrink at size <= cap/2: 20000 alternating operations cost 40960000 copies (2048.00 per op), cap=2048
shrink at size <= cap/4: 20000 alternating operations cost 0 copies (0.00 per op), cap=4096
random walk, cap/2: 1,000,000 operations cost 4032512 copies (4.033 per op)
random walk, cap/4: 1,000,000 operations cost 0 copies (0.000 per op)
```

The first two lines are the adversary: 2,048 copies per operation under the naive rule against none under the quarter rule. The last two lines show that it is not only an adversary's trick: a **random walk** that starts at the half-full boundary (append or remove with equal probability) copies about 4 elements per operation under the naive rule and nothing under the quarter rule. The naive rule leaves **no room between "just grown" and "about to shrink"**: right after a resize the array sits at a threshold for the opposite resize. This failure is called **thrashing**.

**The fix is a gap.** Use two thresholds that are far apart: **grow by a factor of 2 when full; shrink to half the capacity when the size falls to a quarter of the capacity** (never below the minimum capacity of 4). Now look at what each resize leaves behind:

- After a **grow** from c to 2c the array holds c + 1 elements, a little over half of 2c. To trigger a shrink it must lose c/2 + 1 elements, to trigger another grow it must gain c − 1.
- After a **shrink** from C to C/2 the array holds C/4 elements, **exactly half** of the new capacity C/2. To trigger a grow it must gain C/4, to trigger another shrink it must lose C/8.

Either way, at least about **a quarter of the structure's size in cheap operations must happen between two resizes**, and each resize costs at most the current size. That is the intuition for O(1) amortised; the proof is the potential function of Section 3, whose second branch (`cap/2 − size` below half full) exists for exactly this purpose.

```mermaid
flowchart LR
    Mid["steady state: cap/4 < size <= cap"]
    Mid -->|"append when size == cap: grow, copy cap elements"| G["just grown: cap' = 2cap, size = cap + 1, a little over half full"]
    G --> Mid
    Mid -->|"removal makes size <= cap/4: shrink, copy cap/4 elements"| S["just shrunk: cap' = cap/2, size = cap/4, exactly half full"]
    S --> Mid
```

**How to read this diagram.** The box on the left is the normal state; the two boxes on the right are the states **right after** a resize. Follow either arrow out of the normal state: it leads to a state that is about half full, which is **far from both thresholds** (full on one side, a quarter on the other). The thing to notice is the return arrow: from a half-full array the structure must absorb many operations before it can reach a threshold again, and that distance, about a quarter of the size, is what pays for the next copy.

**Potential function for removals.** With Φ as defined in Section 3, the remaining cases are:

| Case | Actual cost | ΔΦ | Amortised cost |
| --- | --- | --- | --- |
| `removeLast`, no shrink, size stays ≥ cap/2 | 1 | −2 | **−1** |
| `removeLast`, no shrink, size drops below cap/2 (low band) | 1 | +1 | **2** |
| `removeLast` with shrink: size before = cap/4 + 1, copy cap/4 elements | cap/4 + 1 | Φ before = cap/2 − (cap/4 + 1) = cap/4 − 1; after: cap' = cap/2, size = cap/4 = cap'/2, so Φ = 0; ΔΦ = −(cap/4 − 1) | (cap/4 + 1) − (cap/4 − 1) = **2** |

With the three append rows from Section 3, **every operation has amortised cost at most 3**, Φ ≥ 0 always, and Φ(start) = 2, so m operations cost at most 3m + 2 in total, i.e. at most **2m + 2 element copies**. The script checks the table against every operation of a three-million-step sequence made of waves of growth and shrinking (so that each resize and each shrink occurs many times):

```text
potential check over 3000000 operations: largest amortised cost 3.0, smallest -1.0, smallest phi 0.0
  actual total 4976608 <= 3*ops + phi(start) = 9000002, phi(start) = 2
```

The largest amortised cost is exactly 3 and the smallest is exactly −1, as the table says, and Φ never goes below 0. The measured total, 4,976,608, is far below the bound 9,000,002, because the bound must hold for the worst sequence and a random one is kind. **This bound, copies ≤ 2 per operation, is the one the Lab 1 grader enforces.** The chapter [01b Arrays](../../../../02_Data_Structures/01b_Arrays/01_5w1h_why_this_chapter.md#why-halving-on-delete-needs-a-threshold) has a short statement of the same idea ("why halving on delete needs a threshold").

---

🔬 **Section Challenge — Shrinking**

**Challenge 5 (Calculation):** Generalise the rule: shrink to half the capacity as soon as the size is at most t · capacity. Take the worst repeating cycle (remove until the shrink, then append until the array has grown back to the old capacity C) and compute its copies per operation as a function of t. Evaluate for t = ¼ and t = 0.49.

<details><summary>Answer</summary>

The shrink copies t·C elements. Afterwards the array has capacity C/2 and holds t·C elements, so it takes C/2 − t·C = C(½ − t) appends to fill it; the grow then copies C/2 elements. To bring the size from C/2 + 1 back down to t·C the cycle needs C(½ − t) removals again. One cycle therefore copies (t + ½)·C elements in about 2C(½ − t) operations: **(t + ½) / (2(½ − t)) copies per operation**. For t = ¼ that is 0.75/0.5 = **1.5**; for t = 0.49 it is 0.99/0.02 = **49.5**; for t = ½ (the naive rule) the denominator is 0 and the cost per operation is unbounded in the model, and in the measurement of this section it was 2,048. The script [`shrink_threshold.py`](../labs/lab1/shrink_threshold.py) simulates the cycle and prints 1.54 and 49.48, in agreement. The lesson is quantitative: the **gap between the threshold and one half** is the denominator of the cost; a gap of 0.01 is a 49-fold penalty and a gap of ¼ costs only 1.5.

</details>

**Challenge 6 (Calculation):** The array has capacity 64 and size 17. Which operation triggers the next shrink, how many copies does it cost, and what is the capacity afterwards?

<details><summary>Answer</summary>

The shrink condition is size ≤ cap/4 = 16, so **one removal** (size 17 → 16) triggers it. The shrink copies the 16 remaining elements into a new array of capacity 32. Afterwards the array is exactly half full (16 of 32); it takes 16 appends to fill it, or 8 removals (size 8 = 32/4) to shrink again to capacity 16.

</details>

**Challenge 7 (Scenario):** A service keeps a buffer of pending jobs as a dynamic array with the quarter rule. Load alternates: one hour with 1,000,000 jobs queued, then one hour with 100. Describe what the structure does and what it costs, and say whether it would be better never to shrink.

<details><summary>Answer</summary>

On the way down the structure halves its capacity each time the size reaches a quarter of it, from about 2²⁰ slots to 256 through 12 shrinks, copying at most 2²⁰/4 + 2²⁰/8 + … < 2²⁰/2 ≈ 524,000 elements in total, once per hour; on the way up it doubles 12 times for about 10⁶ copies (less than 2 × 10⁶). Both are negligible per job over an hour and the amortised bound guarantees it. Whether to shrink is a **memory** decision, not a time decision: holding a million slots through the quiet hour costs 4 MB for an `int[]` (about 4 to 8 MB of references for an object array, depending on the JVM) for nothing. If the memory is wanted elsewhere, shrink; if the pattern repeats and memory is plentiful, never shrinking saves the copies and the garbage-collection work of reallocation. A middle course is to shrink only when the size has stayed low for some time.

</details>

---

## 5. What an amortised bound promises, and what it does not

**It is a guarantee about sequences.** For every sequence of m operations from the empty structure the total cost is O(m). That is stronger than an average-case claim, which would need a probability distribution over the inputs: *amortised analysis has no probability in it.* An adversary who picks the worst possible sequence still gets only the bound (the grader's thrash test is an adversary of exactly this kind). In L04 you will meet **expected** cost, which does rest on randomness, and it is important not to confuse the two.

**It is not a guarantee about a single operation.** One `append` into a full array of size n still copies n elements. With a factor of 2 and n = 10⁶ the biggest single append in the experiment of Section 2 copied 524,288 elements (for `+1` the worst was 999,999, for `×1.5` 699,913). For a batch job that cost vanishes in the total. For a service with a latency budget, such as a trading system or the frame loop of a game, one append that stalls for half a million copies is a **latency spike**, and a mean-latency chart will hide it. Three remedies, in order of use:

1. **Pre-size when you know n:** `new ArrayList<>(n)` or `ensureCapacity(n)` allocates once, and no append triggers a copy while the size stays within the reservation. This is the most common fix and costs nothing.
2. **Do not expect the factor to remove the spike.** The largest single copy is about the size at the last resize whatever the rule: 524,288 for a factor of 2, 699,913 for 1.5 and 999,999 for `+1` in the experiment above. What helps is **chunked storage**, an array of fixed-size blocks, where growing copies only the small array of block references and never the elements, at the price of two memory lookups per index (this layout is **not verified here**).
3. **De-amortise:** allocate the new array early and copy a few elements with *every* append, so that no single operation copies more than a constant number of elements. The structure becomes worst-case O(1) per append at the price of more complicated code; this technique is used in real-time systems and is **not verified here**.

**It assumes the structure is used sequentially from a known state.** If the same expensive state can be *reused* (a persistent structure, or a snapshot that is resized again and again from the same full array), the adversary can repeat the expensive operation as often as they like without paying for the cheap ones that built the credit, and the amortised bound no longer applies. This is why persistent structures need different techniques.

The same style of argument returns later: L04 uses it for hash tables that double when the load grows, and wherever "usually cheap, sometimes expensive" occurs. When you meet it, ask the three questions of this lecture: **what is the expensive event, how often can it occur, and what did the cheap operations store up that pays for it?**

## 6. Invariants, and how to test a dynamic array

Write the facts that must hold whenever an operation is **not** in the middle of running; each operation may break them inside its body but must restore them before it returns. For the array of Lab 1:

1. `capacity` is at least 4 and equals 4 times a power of two (the array starts at 4 and only doubles or halves);
2. `0 ≤ size ≤ capacity`;
3. `capacity == 4` or `size > capacity / 4` (the quarter rule has had its chance to run);
4. the slots `0 … size − 1` hold the elements in order; slots from `size` upward have no meaning.

A resize preserves (4) because it copies **exactly `size` elements** into the first slots of the new array, and it re-establishes (3) because after a grow the array is a little over half full and after a shrink exactly half full (the diagram of Section 4). The proof of the amortised bound used (1) to (3): the potential Φ is non-negative only because the size stays between a quarter and the whole of the capacity.

The lecture's measurements are *models*: the counting classes in `GrowthMeasure` and `ShrinkMeasure` track only capacity, size and a copy counter. The Lab 1 grader checks the real implementation with the same two ingredients: it asserts the invariants (2) and (3) after **every** step of a 200,000-operation random run (so the first violation is reported with its step number) and compares the contents with `java.util.ArrayList`; and it reads the copy count from the counting class `Mem`, which is how the bound "at most 2 copies per operation" is enforced without any clock. The random run is shaped in **waves** of mostly-appends and mostly-removals, because a plain 50/50 random sequence is a random walk that never leaves the neighbourhood of its start, never reaches a threshold and so never executes the resize code (the 0 copies of the random walk in Section 4 show this). Directed tests cover the rest: the exact capacity sequence 4, 8, 16, …, a removal from an empty array, an index of −1 and of `size`, and the alternation at the shrink boundaries.

## 7. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Appending n items takes quadratic time | The capacity grows by a constant (`+1`, `+1024`) | Count copies for n and 10n: a factor of 100 means quadratic | Multiply the capacity by a factor g > 1 |
| Memory use never goes down after a spike | No shrink rule (the `ArrayList` default) | Compare capacity with size after the load drops | `trimToSize()`, or a shrink rule with a gap |
| CPU spikes in a loop of appends and removals near one size | Grow and shrink thresholds adjacent (shrink at half) | Count copies per operation on an alternating sequence | Shrink to half at a quarter |
| A latency spike once in a while on an otherwise fast path | One resize of a large array | Plot the maximum, not the mean, latency per call | Pre-size, chunk the storage, or de-amortise |
| Stale data after an append | Code kept a reference to the old backing array, which was replaced when the array grew | Check whether any code keeps the backing array | Never hold the backing array; go through the container |
| An amortised bound "proved" by showing one cheap case | Only the cheap path was analysed | Check that every case of the potential table is present | Do all cases: no resize, resize, shrink, no shrink |

## 8. Summary

- A dynamic array owns a **capacity** and a **size**; `append` is a write unless the array is full, when it allocates a bigger array and **copies every element**.
- Growing by a **constant** k costs about n²/(2k) copies for n appends; growing by a **factor g > 1** costs less than n · g/(g − 1) copies, so append is amortised O(1). Doubling costs less than 2n. The factor trades copies against unused memory.
- **Amortised cost** is a worst-case bound on sequences, with no probability in it. Prove it with the **aggregate** method (sum the sequence), the **accounting** method (every append pays 3: 1 for itself and 2 stored for a future copy) or the **potential** method (amortised = actual + ΔΦ; the Φ of this lecture gives at most 3 for append and at most 2 for removal).
- **Shrinking** must leave a gap between the thresholds: halve the capacity when the size reaches a **quarter**, so that the array is left half full. Shrinking at half full thrashes: 2,048 copies per operation against 0 in the measurement.
- An amortised bound says nothing about **one** operation: pre-size, chunk the storage or de-amortise if a single resize is too slow.

**Next:** L03 takes the other end of the design space: structures where inserting or removing at the **front** is as cheap as at the back. You will compare the circular buffer, which is the dynamic array of this lecture with wrap-around indices (Lab 1's graded task), against linked lists, with counted costs.

## Reading

- ODS Ch 2 *Array-Based Lists* (read before Lab 1).

The chapter number and title were checked against the book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the book's.
