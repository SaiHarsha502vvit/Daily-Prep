> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 2 · Previous: [L01 Analysing algorithms](L01_Analysing_Algorithms.md) · Lab: [Lab 1](../labs/LAB1_Dynamic_Arrays_And_Deques.md) · Exercises: [Sheet 1](../exercises/SHEET1_Analysis_And_Sequences.md) · Next: [L03](L03_Linked_Lists_Stacks_Queues_Deques.md)

# L02 — Dynamic Arrays and Amortised Analysis

| | |
| --- | --- |
| **Why this matters** | You use growing arrays every day (`ArrayList`, Python's `list`). One wrong rule for growing makes a loop of a million appends copy 500 billion elements instead of one million. This lecture shows which rule is right and how to prove it. |
| **What you can do afterwards** | (1) draw a dynamic array as cells before and after every append, including the moment it is copied; (2) derive, by counting copies, why growing by a constant needs Θ(n²) copies for n appends and growing by a factor needs Θ(n); (3) prove that append is amortised O(1) with the aggregate, accounting and potential methods, line by line; (4) explain why shrinking at half-full thrashes and shrinking at one quarter does not, with a potential-function proof; (5) say what an amortised bound does and does not promise; (6) choose a growth factor from a memory and latency budget |
| **You need** | L01 (counting operations, Θ, geometric sums); B1-PROG (Java arrays) |
| **Reading** | ODS Ch 2 *Array-Based Lists* |
| **Time and route** | About 4.5 hours in three sittings of 90 minutes: Part 1 is sections 1–7 (growing), Part 2 is sections 8–11 (amortised analysis), Part 3 is sections 12–18 (shrinking, limits, testing). Core path: sections 1 to 6, 8, 9, 12, 13 and 15. Deep dives: sections 7, 10, 14 and 16. Practice: seven challenges, the self-test, then [Lab 1](../labs/LAB1_Dynamic_Arrays_And_Deques.md) and Sheet 1. |
| **Verified on** | Windows 11, JDK 1.8.0_211, Python 3.13.14. Every table and number below is printed by [`ArrayTrace.java`](../labs/lab1/ArrayTrace.java), [`GrowthMeasure.java`](../labs/lab1/GrowthMeasure.java), [`ShrinkMeasure.java`](../labs/lab1/ShrinkMeasure.java), [`ListCapacity.java`](../labs/lab1/ListCapacity.java), [`shrink_threshold.py`](../labs/lab1/shrink_threshold.py) or [`l02_cpython_growth.py`](../labs/lab1/l02_cpython_growth.py) in [`../labs/lab1/`](../labs/lab1/). Compile once with `javac -d out *.java` from that folder and run with `java -cp out ArrayTrace cells` (the name of the command is given in each section). `python check_tables.py L02` in [`../labs/`](../labs/) compares the tables on this page with a fresh run. Nothing checks the proofs but a reader. |

## Before you start

Three things from earlier are used all the time. Check that you can do the small example in each line.

- **A Java array has a fixed length.** `int[] a = new int[4]` has the slots 0 to 3, and `a[4]` throws an exception.
- **Doubling sums.** 4 + 8 + 16 = 32 − 4. A sum in which each number is twice the one before is the *next* number minus the first one.
- **Growth.** If a count is multiplied by 100 when n is multiplied by 10, it is quadratic. If it is multiplied by 10, it is linear (L01 section 9).

## The big picture

```mermaid
flowchart LR
    A["The array is full"] --> B["Copy everything into a bigger one"]
    B --> C{"How much bigger?"}
    C -->|"a constant more"| D["Many copies: quadratic in total"]
    C -->|"a factor more"| E["Few copies: linear in total"]
    E --> F["Proof: cheap appends pay for the next copy"]
    F --> G["Shrinking: keep a gap between the two limits"]
```

**How to read this diagram.** Follow the arrows from the left. The question in the middle decides everything. The upper branch is the mistake, the lower branch is the rule that real libraries use. The last two boxes are Part 2 and Part 3 of the lecture.

**Three questions lead through the lecture.** How much bigger should the new array be (Part 1)? How do you prove that a *sequence* of operations is cheap when a single one can be expensive (Part 2)? When may the array become smaller again (Part 3)?

**The whole lecture in a few sentences.** An array cannot grow, so a "growing array" allocates a bigger one and copies. That copy is expensive, but it happens rarely if the new array is a *multiple* of the old one, and then each append costs only a few steps on average. Amortised analysis turns "on average" into a proof about every sequence of operations, in three ways: add up the total, keep a savings account, or define a potential energy. Shrinking needs one more idea: the two thresholds for growing and for shrinking must be far apart, or the array copies itself on every operation.

---

# Part 1 — Growing an array

## 1. An array has a fixed size, and your data does not

**The situation.** A program reads records until its input ends. It does not know in advance how many there will be. A Java array is created with a length that can never change: `new int[4]` has four slots, forever.

**Before.** What a fixed array is good at: reading and writing `a[i]` is one step (the RAM model of L01). What it cannot do: take a fifth element.

**The only way out.** Allocate a **bigger** array, copy the old elements into it, and carry on with the new one. A **dynamic array** (Java's `ArrayList`, C++'s `std::vector`, Python's `list`) hides exactly this behind an operation called `append`. It stores three things:

| Field | Meaning |
| --- | --- |
| the array itself | the slots |
| **capacity** | the length of the array: how many elements fit |
| **size** | how many slots are in use |

`append(x)` writes `x` into slot `size` when `size < capacity`. When the array is full, it first allocates a new array, copies every element, and only then writes.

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

**How to read this diagram.** Follow the two paths from the top. The left path is the common one: a single write. The right path is the rare one: allocate, copy all `size` elements, then write. The thing to notice is that the right path costs as many steps as the current size, so one `append` can cost Θ(n) while most cost 1. The question of this lecture is not *whether* this works, but **how much it costs**, and the answer depends on one choice: how much bigger the new array is.

## 2. One append at a time, drawn as cells

**The situation.** An empty dynamic array with capacity 4. We append the numbers 1, 2, 3, … and watch the cells. An underscore marks a slot that is not in use.

**Do it.** `java -cp out ArrayTrace cells` prints every step. The "copies" columns count element copies, the cost that matters here:

| step | what happens | capacity | cells (_ = unused slot) | copies in this step | copies so far |
| --- | --- | --- | --- | --- | --- |
| start | empty array | 4 | [_ _ _ _] | 0 | 0 |
| append(1) | write 1 into slot 0 | 4 | [1 _ _ _] | 0 | 0 |
| append(2) | write 2 into slot 1 | 4 | [1 2 _ _] | 0 | 0 |
| append(3) | write 3 into slot 2 | 4 | [1 2 3 _] | 0 | 0 |
| append(4) | write 4 into slot 3 | 4 | [1 2 3 4] | 0 | 0 |
| append(5) | the array is full (4 of 4): allocate a new array of capacity 8 | 8 | [_ _ _ _ _ _ _ _] | 0 | 0 |
|  | copy the 4 old elements into it | 8 | [1 2 3 4 _ _ _ _] | 4 | 4 |
|  | write 5 into slot 4 | 8 | [1 2 3 4 5 _ _ _] | 0 | 4 |
| append(6) | write 6 into slot 5 | 8 | [1 2 3 4 5 6 _ _] | 0 | 4 |
| append(7) | write 7 into slot 6 | 8 | [1 2 3 4 5 6 7 _] | 0 | 4 |
| append(8) | write 8 into slot 7 | 8 | [1 2 3 4 5 6 7 8] | 0 | 4 |
| append(9) | the array is full (8 of 8): allocate a new array of capacity 16 | 16 | [_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _] | 0 | 4 |
|  | copy the 8 old elements into it | 16 | [1 2 3 4 5 6 7 8 _ _ _ _ _ _ _ _] | 8 | 12 |
|  | write 9 into slot 8 | 16 | [1 2 3 4 5 6 7 8 9 _ _ _ _ _ _ _] | 0 | 12 |

**What happened?** Appends 1 to 4 each cost one write. Append 5 found the array full, allocated 8 slots, copied 4 elements and then wrote. Appends 6 to 8 were cheap again. Append 9 found the array full again and copied 8. The expensive appends are the 5th and the 9th; the next would be the 17th.

**What to notice.** After append 5 there are three free slots (5, 6 and 7), so three more appends are cheap. After append 9 there are seven free slots. The more you copy, the longer you can go without copying again. That is the idea of this lecture.

## 3. Add a constant, or multiply?

**The situation.** The array must pick a new capacity when it is full. Two natural rules:

- **add a constant k** to the capacity, for example k = 2;
- **multiply** the capacity by a factor g > 1, for example g = 2.

**Predict.** Which rule copies less? Here are 20 appends from capacity 4. `java -cp out ArrayTrace resizes` lists every resize:

| Rule | Resizes during 20 appends | Copies in total |
| --- | --- | --- |
| add 2 | at appends 5, 7, 9, 11, 13, 15, 17, 19 (copying 4, 6, 8, 10, 12, 14, 16, 18) | 88 |
| multiply by 2 | at appends 5, 9, 17 (copying 4, 8, 16) | 28 |

**What happened?** Adding 2 resizes at every second append once the array is full, and each copy is larger than the one before. Doubling resizes only three times in the same period. For 20 appends the difference is 88 against 28; the next section shows that for large n the difference becomes enormous.

## 4. Measured: six rules, four sizes

**The situation.** The script [`GrowthMeasure.java`](../labs/lab1/GrowthMeasure.java) counts copies for n appends into an array that starts with capacity 4, under six rules. **Predict first:** if a resize adds 16 slots each time, how many copies will 10,000 appends need? (Hint: how many resizes are there, and how large is the array at the k-th one?)

`java -cp out GrowthMeasure` prints, for each rule, the total number of copies and (in brackets) the copies per append:

| rule | n = 1000 | n = 10000 | n = 100000 | n = 1000000 |
| --- | --- | --- | --- | --- |
| +1 | 499494 (499.49/n) | 49994994 (4999.50/n) | 4999949994 (49999.50/n) | 499999499994 (499999.50/n) |
| +16 | 31500 (31.50/n) | 3122500 (312.25/n) | 312475000 (3124.75/n) | 31249750000 (31249.75/n) |
| +1024 | 4 (0.00/n) | 46120 (4.61/n) | 4867464 (48.67/n) | 488222532 (488.22/n) |
| ×1.5 | 2131 (2.13/n) | 24278 (2.43/n) | 276515 (2.77/n) | 2099747 (2.10/n) |
| ×2 | 1020 (1.02/n) | 16380 (1.64/n) | 131068 (1.31/n) | 1048572 (1.05/n) |
| ×4 | 340 (0.34/n) | 5460 (0.55/n) | 87380 (0.87/n) | 349524 (0.35/n) |

**Read the columns:** multiply n by 10 each time and look at the total.

- **+1, +16, +1024 (add a constant):** once n is well beyond the increment, the total grows by about 100 for every tenfold increase of n, and the copies per append grow by 10. That is **quadratic** growth. Every constant rule loses eventually: +1024 looks excellent at n = 1,000 (4 copies, because one resize covers everything) and bad at n = 10⁶ (488 copies per append).
- **×1.5, ×2, ×4 (multiply by a factor):** the total grows by about 10 for a tenfold increase of n, and the copies per append stay between 0.3 and 3. That is **linear** growth: each append costs a constant number of copies *on average*.

## 5. Why a constant increment is quadratic

**The situation.** We want a formula for the "add k" rule, so that the table is not a mystery.

**Do it for k = 2 and the numbers of section 3.** The resizes happen at sizes 4, 6, 8, 10, … and copy that many elements. For one resize per k appends, up to n, there are about n/k resizes, and the j-th resize copies about j · k elements.

**The sum.** The total is k · (1 + 2 + … + n/k). Using the sum of 1 to m = m(m + 1)/2 from L01, with m = n/k, this is about k · (n/k)²/2 = **n²/(2k)**.

**Check it against the table.**

| Rule | n | formula n²/(2k) | measured |
| --- | --- | --- | --- |
| +16 | 10,000 | 10⁸/32 = 3,125,000 | 3,122,500 |
| +1 | 1,000 | 10⁶/2 = 500,000 | 499,494 |

**What happened?** A larger k divides the quadratic by k, but the exponent stays 2. The same sum 1 + 2 + … + m of L01 is now paid for in copies.

**What people mix up.** "Add 1024 is a big step, so it is nearly as good as doubling." It is not: it has the same growth as add 1. Look at the +1024 row again: 4,867,464 copies for n = 100,000, which is 48.67 per append and rising ten times per tenfold of n.

## 6. Why a factor is linear

**The situation.** Doubling: the capacity goes 4, 8, 16, 32, …, and each resize copies as many elements as the old capacity.

**Do it for n = 100,000.** The resizes copy 4, 8, 16, …, 65,536 elements. Since 2¹⁶ = 65,536 < 100,000 ≤ 131,072 = 2¹⁷, the last resize before append 100,000 happened at capacity 2¹⁶ (when the array was full at append 65,537). The total is

```text
4 + 8 + 16 + ... + 65,536  =  2^17 - 4  =  131,068
```

which is exactly the entry in the ×2 row. (The sum of a doubling series is one less than the next term; here we start at 4 = 2², hence the "− 4".)

**The general statement.** If the last resize before append n happened at capacity 2ʲ (so 2ʲ < n ≤ 2ʲ⁺¹), then copies = 4 + 8 + … + 2ʲ = 2ʲ⁺¹ − 4 < 2n − 4. In a geometric series the last term is the biggest, and the last term is less than n. For n = 10⁶ the last resize copies 2¹⁹ = 524,288 elements and the total is 2²⁰ − 4 = 1,048,572, again exactly the table.

**What the number in brackets does.** For large n the copies per append wander between about 1 and 2 (1.05 at 10⁶, 1.64 at 10⁴), depending on how far n is past a power of 2, and they never exceed 2. For small n, and exactly at a power of 2, they are below 1 (0.5 at n = 8: 4 copies for 8 appends).

**Any factor g > 1 works.** If the last resize copies s < n elements, the one before copied s/g, the one before that s/g², and so on. The total is at most s · (1 + 1/g + 1/g² + …) = s · g/(g − 1) < n · g/(g − 1) (ignoring rounding). That is a bound for each factor:

| factor g | bound g/(g − 1) copies per append | measured at n = 100,000 | largest share of the array that can be unused right after a resize, 1 − 1/g |
| --- | --- | --- | --- |
| 1.5 | 3 | 2.77 | 1/3 |
| 2 | 2 | 1.31 | 1/2 |
| 4 | 1.33 | 0.87 | 3/4 |

The factor trades **copies against wasted memory**: a larger factor copies less and wastes more.

## 7. What real libraries do

**The situation.** Which factor do Java and Python use? You can read it off the running system. `java -cp out ListCapacity` reads the real capacity of `ArrayList` and `Vector` through reflection (JDK 8 layout):

| Class | Capacity changes (append number → new capacity) |
| --- | --- |
| `ArrayList` | 1→10, 11→15, 16→22, 23→33, 34→49, 50→73, 74→109, 110→163, 164→244 |
| `Vector` | starts at 10; 11→20, 21→40, 41→80, 81→160, 161→320 |

The same program prints that after removing 190 of 200 elements the `ArrayList` capacity is still 244, and after `trimToSize()` it is 10.

**What happened?** `ArrayList` grows by a factor of 1.5: each capacity is the old one plus half of it, rounded down (10 + 5 = 15, 15 + 7 = 22, 22 + 11 = 33, …). `Vector` doubles. Both are geometric, so both are amortised O(1) for append (amortised: the total cost of any sequence of m operations, divided by m; section 8 defines it). And `ArrayList` **never shrinks by itself**.

**CPython.** `python l02_cpython_growth.py` reads the capacity of a Python `list` from `sys.getsizeof`:

| append number | new capacity | new capacity / previous capacity |
| --- | --- | --- |
| 1 | 4 | - |
| 5 | 8 | 2.000 |
| 9 | 16 | 2.000 |
| 17 | 24 | 1.500 |
| 521 | 592 | 1.138 |
| 593 | 672 | 1.135 |
| 673 | 760 | 1.131 |
| 761 | 860 | 1.132 |
| 861 | 972 | 1.130 |
| 973 | 1100 | 1.132 |
| 1101 | 1244 | 1.131 |
| 1245 | 1404 | 1.129 |
| 1405 | 1584 | 1.128 |
| 1585 | 1788 | 1.129 |
| 1789 | 2016 | 1.128 |
| 2017 | 2272 | 1.127 |
| 2273 | 2560 | 1.127 |
| 2561 | 2884 | 1.127 |
| 2885 | 3248 | 1.126 |

(The program prints the first rows and then the rows from append 521 on.) The factor falls from 2 to about 1.13: CPython wastes little memory and accepts a larger constant in front of n copies (at most 1.13/0.13, about 9 copies per append by the bound of section 6). Rules are geometric in every case. A custom array that adds a constant is a bug, whatever the constant (the chapter's [Break 2 — resize cost amortization failure](../../../../02_Data_Structures/01b_Arrays/07_university_level_addendum_arrays_as_formal.md#break-2--resize-cost-amortization-failure) states the same rule).

**In short:** copies are paid for by the appends since the last copy. A constant increment makes that number of appends small compared with the array (quadratic total); a factor makes it a fixed fraction of the array (linear total).

---

🔬 **Section Challenge — Growth rules**

**Challenge 1 (Calculation):** An array grows by 100 slots each time it is full, starting at capacity 100. How many element copies do n = 10⁶ appends need, to within 1%? Compare with doubling.

<details><summary>Answer</summary>

Resizes happen at sizes 100, 200, …, 999,900 (the next would be at 1,000,000, which is only reached by append 1,000,001). That is 9,999 resizes copying 100 + 200 + … + 999,900 = 100 · (9,999 · 10,000/2) = **4,999,500,000** elements. `java -cp out ArrayTrace ch1` prints exactly that: 9,999 resizes, 4,999,500,000 copies, against the formula n²/(2k) = 5,000,000,000. Doubling needs fewer than 2n = 2 × 10⁶ (1,048,572 when it starts at capacity 4 as in section 4, 1,638,300 when it starts at capacity 100, as in this challenge). The constant increment makes the work at least 2,500 times larger at this n, even though 100 looks like a "big" increment.

</details>

**Challenge 2 (Reasoning):** A team picks growth factor 1.1 to save memory. What is the amortised bound on copies per append, and what do they pay for the saved memory?

<details><summary>Answer</summary>

With g = 1.1 the bound is g/(g − 1) = 11 copies per append, against 2 for a factor of 2: still a constant, so appends are amortised O(1), but the guaranteed bound is 5.5 times larger. In return the unused part of the array is at most 1 − 1/1.1 ≈ 9% instead of 50%. They also make more resizes (about log₁.₁ n instead of log₂ n, which is about 7 times as many), each of which allocates a new array and leaves the old one for the garbage collector.

</details>

---

# Part 2 — Amortised analysis: three ways to prove that append is O(1)

## 8. One operation, or a sequence? The definition, and the first method

**The situation.** L01 asked for the cost of **one run** of an algorithm on **one input**. A data structure is used through a **sequence of operations**, and the cost of one operation is a poor summary: `append` costs 1 most of the time and n sometimes. "Append is O(n)" is true, but useless: no sequence of n appends costs n².

**The idea in everyday words.** A monthly gym fee is the same each month, though you paid a yearly fee once. To know the real price per month you divide the *total* by the number of months.

**The name.** An operation has **amortised cost a** if, for every sequence of m operations starting from the empty structure, the total actual cost is at most **a · m + b** for a constant b. This is a **worst-case guarantee on sequences**. It has no probability in it.

We take the actual cost of an append to be 1 (the write) plus the number of copies. The array starts empty with capacity 4.

**Method 1: the aggregate method.** *Bound the total, then divide by m.* Look at the first 20 appends. `java -cp out ArrayTrace aggregate`:

| m | cost of append m (1 + copies) | copies so far | 2m | copies < 2m ? | total cost (m + copies) | 3m | total < 3m ? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 2 | yes | 1 | 3 | yes |
| 2 | 1 | 0 | 4 | yes | 2 | 6 | yes |
| 3 | 1 | 0 | 6 | yes | 3 | 9 | yes |
| 4 | 1 | 0 | 8 | yes | 4 | 12 | yes |
| 5 | 5 | 4 | 10 | yes | 9 | 15 | yes |
| 6 | 1 | 4 | 12 | yes | 10 | 18 | yes |
| 7 | 1 | 4 | 14 | yes | 11 | 21 | yes |
| 8 | 1 | 4 | 16 | yes | 12 | 24 | yes |
| 9 | 9 | 12 | 18 | yes | 21 | 27 | yes |
| 10 | 1 | 12 | 20 | yes | 22 | 30 | yes |
| 11 | 1 | 12 | 22 | yes | 23 | 33 | yes |
| 12 | 1 | 12 | 24 | yes | 24 | 36 | yes |
| 13 | 1 | 12 | 26 | yes | 25 | 39 | yes |
| 14 | 1 | 12 | 28 | yes | 26 | 42 | yes |
| 15 | 1 | 12 | 30 | yes | 27 | 45 | yes |
| 16 | 1 | 12 | 32 | yes | 28 | 48 | yes |
| 17 | 17 | 28 | 34 | yes | 45 | 51 | yes |
| 18 | 1 | 28 | 36 | yes | 46 | 54 | yes |
| 19 | 1 | 28 | 38 | yes | 47 | 57 | yes |
| 20 | 1 | 28 | 40 | yes | 48 | 60 | yes |

**What happened?** The total cost stays below 3m in every row. The proof for every m is the geometric sum of section 6: for m ≥ 5 the copies are 2ʲ⁺¹ − 4 < 2m − 4, and for m ≤ 4 there are no copies at all. In both cases the copies are below 2m, and the writes add m, so the total is below 3m. The program also checked "copies < 2m and total cost < 3m" for every m up to 10,000,000: true.

**A small correction to a common way of writing it.** Many texts say "copies < 2m − 4". The second table of the same output shows that this is false for the first two appends:

| m | copies | 2m − 4 | copies < 2m − 4 ? |
| --- | --- | --- | --- |
| 1 | 0 | -2 | no |
| 2 | 0 | 0 | no |
| 3 | 0 | 2 | yes |
| 4 | 0 | 4 | yes |
| 5 | 4 | 6 | yes |
| 6 | 4 | 8 | yes |

So we use the weaker statement "copies < 2m", which is true for every m.

**Why it matters.** The amortised cost per append is at most 3. This is the shortest proof, and it works when you can add up the whole sequence in closed form. Its weakness: it needs one kind of operation. With a mix of appends and removals the total is no longer a clean series.

## 9. Method 2: the accounting method, a savings account

**The situation.** The aggregate method did not tell us *who pays* for the big copy at append 9. Think of the data structure as having a bank account. Each append **pays a fixed fee** into the account, and the account pays the real costs. If the balance never goes below zero, the fees are enough.

**Do it with a fee of 3 coins.** One coin pays for the write, so 2 coins are saved per append. `java -cp out ArrayTrace savings 3`:

| append m | paid in (charge) | actual cost | balance after |
| --- | --- | --- | --- |
| 1 | 3 | 1 | 2 |
| 2 | 3 | 1 | 4 |
| 3 | 3 | 1 | 6 |
| 4 | 3 | 1 | 8 |
| 5 | 3 | 5 (copy 4 + write 1) | 6 |
| 6 | 3 | 1 | 8 |
| 7 | 3 | 1 | 10 |
| 8 | 3 | 1 | 12 |
| 9 | 3 | 9 (copy 8 + write 1) | 6 |
| 10 | 3 | 1 | 8 |
| 11 | 3 | 1 | 10 |
| 12 | 3 | 1 | 12 |
| 13 | 3 | 1 | 14 |
| 14 | 3 | 1 | 16 |
| 15 | 3 | 1 | 18 |
| 16 | 3 | 1 | 20 |
| 17 | 3 | 17 (copy 16 + write 1) | 6 |

**What happened?** The balance grows by 2 on every cheap append and drops at the copies, but each time it falls only to 6, not to zero or below. The program ran a million appends: the lowest balance is 2 (after the first append) and it is never negative.

**Why it works: who holds the coins.** Put the 2 saved coins *on the new element*. When the array of capacity c is full and must be copied, c coins are needed. The elements added since the previous resize, which went from capacity c/2 to c, number c/2, and each holds 2 coins: c/2 · 2 = c coins, exactly enough. (The older c/2 elements spent their coins at the previous resize.) For the very first resize at size 4, the four elements hold 8 coins and 4 are needed, which is more than enough; this is why the balance is a little higher than the coins on the elements.

**What if we charge only 2?** Try it: `java -cp out ArrayTrace savings 2`:

| append m | paid in (charge) | actual cost | balance after |
| --- | --- | --- | --- |
| 1 | 2 | 1 | 1 |
| 2 | 2 | 1 | 2 |
| 3 | 2 | 1 | 3 |
| 4 | 2 | 1 | 4 |
| 5 | 2 | 5 (copy 4 + write 1) | 1 |
| 6 | 2 | 1 | 2 |
| 7 | 2 | 1 | 3 |
| 8 | 2 | 1 | 4 |
| 9 | 2 | 9 (copy 8 + write 1) | -3 |
| 10 | 2 | 1 | -2 |
| 11 | 2 | 1 | -1 |
| 12 | 2 | 1 | 0 |
| 13 | 2 | 1 | 1 |
| 14 | 2 | 1 | 2 |
| 15 | 2 | 1 | 3 |
| 16 | 2 | 1 | 4 |
| 17 | 2 | 17 (copy 16 + write 1) | -11 |

The balance is already negative at append 9, and after a million appends its lowest value is −524,283. A fee of 2 saves only 1 coin per append, so there are c/2 coins when c are needed. **3 is the smallest whole fee that works** (the proof is tight).

**The conclusion.** The credit never goes negative, so the total actual cost never exceeds the total fees, 3m, and the amortised cost is 3. For n = 100,000 the actual total is n + 131,068 = 231,068, which is above 2n = 200,000 and below 3n = 300,000.

**What people mix up.** The coins are bookkeeping on paper; the program never stores them. They are a way of *proving* that the cheap operations have already paid in advance.

## 10. Method 3: the potential method

**The situation.** The accounting method asks you to say which element holds which coin. With mixed operations that gets messy. The potential method keeps one number for the whole structure instead.

**The idea in everyday words.** A stretched spring stores energy. A cheap operation stretches the spring a little; an expensive one releases it. The energy is not cash, it is a property of the *state*.

**The definition.** A **potential function** Φ(state) is a number that is never negative. The **amortised cost** of an operation is

```text
amortised cost  =  actual cost  +  Φ(after) − Φ(before)
```

**Why this proves the bound: the telescoping sum, one step per line.** Let the operations have actual costs c₁, c₂, …, c_m and let Φ₀ be the potential at the start and Φᵢ after operation i.

1. The amortised cost of operation i is aᵢ = cᵢ + Φᵢ − Φᵢ₋₁.
2. Add all of them: Σaᵢ = Σcᵢ + (Φ₁ − Φ₀) + (Φ₂ − Φ₁) + … + (Φ_m − Φ_{m−1}).
3. In the brackets every Φ appears once with a plus and once with a minus, except Φ_m and Φ₀: they collapse ("telescope") to Φ_m − Φ₀.
4. So Σaᵢ = Σcᵢ + Φ_m − Φ₀, that is Σcᵢ = Σaᵢ − Φ_m + Φ₀.
5. Φ_m ≥ 0, so Σcᵢ ≤ Σaᵢ + Φ₀.
6. If every aᵢ ≤ a, then the total actual cost is at most a · m + Φ₀. That is the definition of amortised cost a (with b = Φ₀). ∎

**The art is choosing Φ.** The right Φ is large just before an expensive operation, and drops by about the cost of that operation. For the dynamic array the expensive operation is the resize at size = capacity, and the array is ready for it when it is nearly full. With minimum capacity 4 use:

```text
Φ(size, cap) = 2·size − cap        if size ≥ cap/2   (the array is at least half full)
Φ(size, cap) = cap/2 − size        if size < cap/2   (below half full; used for removals in Part 3)
```

It is never negative and is 0 exactly when the array is half full. At the start Φ(0, 4) = 4/2 − 0 = 2.

**Look at it in numbers.** `java -cp out ArrayTrace potential`:

| append m | actual cost | size, capacity before | Φ before | size, capacity after | Φ after | amortised = actual + Φ after − Φ before |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0, 4 | 2 | 1, 4 | 1 | 0 |
| 2 | 1 | 1, 4 | 1 | 2, 4 | 0 | 0 |
| 3 | 1 | 2, 4 | 0 | 3, 4 | 2 | 3 |
| 4 | 1 | 3, 4 | 2 | 4, 4 | 4 | 3 |
| 5 | 5 | 4, 4 | 4 | 5, 8 | 2 | 3 |
| 6 | 1 | 5, 8 | 2 | 6, 8 | 4 | 3 |
| 7 | 1 | 6, 8 | 4 | 7, 8 | 6 | 3 |
| 8 | 1 | 7, 8 | 6 | 8, 8 | 8 | 3 |
| 9 | 9 | 8, 8 | 8 | 9, 16 | 2 | 3 |
| 10 | 1 | 9, 16 | 2 | 10, 16 | 4 | 3 |
| 11 | 1 | 10, 16 | 4 | 11, 16 | 6 | 3 |
| 12 | 1 | 11, 16 | 6 | 12, 16 | 8 | 3 |
| 13 | 1 | 12, 16 | 8 | 13, 16 | 10 | 3 |
| 14 | 1 | 13, 16 | 10 | 14, 16 | 12 | 3 |
| 15 | 1 | 14, 16 | 12 | 15, 16 | 14 | 3 |
| 16 | 1 | 15, 16 | 14 | 16, 16 | 16 | 3 |
| 17 | 17 | 16, 16 | 16 | 17, 32 | 2 | 3 |

**What happened?** From half full on, Φ rises by 2 on every cheap append. It falls by about cap on the resize: from 16 to 2 at append 17, which pays for the copy of 16. The amortised cost is 0 or 3 in every row, and never more than 3.

**The three cases, with letters.** For a general append:

| Case | Actual cost | ΔΦ | Amortised cost |
| --- | --- | --- | --- |
| no resize, size ≥ cap/2 before | 1 | +2 (the band where Φ = 2·size − cap) | **3** |
| no resize, size < cap/2 before | 1 | −1 (the array moves closer to half full) | **0** |
| resize: size = cap, copy cap elements, then write | cap + 1 | Φ before = 2·cap − cap = cap; after: size = cap + 1 and capacity 2·cap, so Φ = 2(cap + 1) − 2·cap = 2; so ΔΦ = 2 − cap | (cap + 1) + 2 − cap = **3** |

The third row is the heart of the method: the potential **cap** stored by the cheap appends is released exactly when a copy of **cap** elements has to be paid. The program also checked this for each of three million random operations (next part): the largest amortised cost it ever sees is exactly 3.0.

## 11. The three methods side by side

| | Aggregate | Accounting | Potential |
| --- | --- | --- | --- |
| What you do | add up the whole sequence, divide by m | charge a fixed fee, keep credit on elements | define Φ, check each case locally |
| Strength | shortest proof | says *who pays* | handles mixed operations mechanically |
| Weakness | needs a clean total | messy with many kinds of operation | you must find a good Φ |
| Result for append | total < 3m | fee 3, never negative | at most 3 per append |

All three gave 3 for this array. That is not a law of nature: a different choice of fee or of Φ can give a different constant, and what the methods share is that each proves a bound on every sequence. For more worked amortised proofs see the chapter's [cost table of the foundation example](../../../../14_Mental_Models/09_Complexity_Intuition.md#dynamic-array--cost-table-the-foundation-example), which lists the cost of each of the first nine appends for the same idea with initial capacity 1.

**In short:** *which* operation pays for the big copy? The cheap operations before it, which stored up exactly what is needed (coins on elements, or potential in the state).

---

🔬 **Section Challenge — Amortised proofs**

**Challenge 3 (Debug):** A student argues "append costs n when the array is full, so n appends cost n · n = n², and the amortised cost is n." Which step is wrong, and what is the correct accounting?

<details><summary>Answer</summary>

The step "n appends each cost n" assumes **every** append is a full-array append. After a resize to capacity 2c, the next c − 1 appends are cheap (section 2: after the copy at append 5 the next three are free), so full appends are rare: their sizes form 4, 8, 16, …, and their total is geometric (< 2n), not n · n. The amortised cost is O(1), not O(n). The student's bound is a valid upper bound on a *single* append and a very loose one on a sequence; amortised analysis exists to turn the first into the second.

</details>

**Challenge 4 (Calculation):** Use the potential function of this section to compute the amortised cost of the append that triggers the resize at capacity 8 (size 8, copies 8). Check Φ before and after.

<details><summary>Answer</summary>

Before: size = 8 = cap, so Φ = 2·8 − 8 = 8. The actual cost is 8 copies + 1 write = 9. After: cap′ = 16, size = 9 ≥ 8 = cap′/2, so Φ = 2·9 − 16 = 2. Amortised cost = 9 + (2 − 8) = **3**. This is row 9 of the table in section 10. The potential 8 had been accumulated by the appends since the previous resize: right after it (size 5, capacity 8) Φ = 2·5 − 8 = 2, and each of the three cheap appends to sizes 6, 7 and 8 added 2, giving 2 + 6 = 8, which pays for the copy of 8 elements.

</details>

---

# Part 3 — Shrinking, limits and testing

## 12. Shrinking at half full: the array that copies itself forever

**The situation.** A structure that held a million elements and now holds ten still owns a million slots. `ArrayList` accepts that (section 7: the capacity stayed at 244 after 190 removals) because memory is cheap. If you do want to give memory back, the rule you choose matters more than the idea. The obvious rule mirrors the growth rule:

> **Naive rule:** after a removal, if the array is at most **half** full, allocate an array of half the capacity and copy the elements.

**Before.** A small array of capacity 16 that was filled up and then emptied down to 8 elements. Under the naive rule the removal that leaves 8 elements shrinks it: capacity 8, size 8, **exactly full**.

**Do it.** Now alternate `append` and `removeLast`. `java -cp out ArrayTrace thrash` prints the first table:

| operation | size after | capacity after | copies in this operation | copies so far in the test |
| --- | --- | --- | --- | --- |
| append #1 | 9 | 16 | 8 | 8 |
| removeLast #1 | 8 | 8 | 8 | 16 |
| append #2 | 9 | 16 | 8 | 24 |
| removeLast #2 | 8 | 8 | 8 | 32 |
| append #3 | 9 | 16 | 8 | 40 |
| removeLast #3 | 8 | 8 | 8 | 48 |

**What happened?** The append finds the array full and doubles it (copy 8). The removal brings it to 8 elements in capacity 16, which is half full, so it shrinks it again (copy 8). Every single operation copies 8 elements, forever. In an array of capacity 4,096 filled down to 2,048, every operation copies 2,048.

**The name.** This is **thrashing**: the structure spends all its time resizing.

**It is not only an adversary's trick.** `java -cp out ShrinkMeasure` prints four lines about this (the adversary: fill to 4,096, remove to 2,048, then alternate 10,000 times; and a random walk of one million operations that starts at the half-full boundary):

| experiment | shrink at size ≤ cap/2 | shrink at size ≤ cap/4 |
| --- | --- | --- |
| 20,000 alternating operations | 40,960,000 copies (2,048 per operation) | 0 copies |
| random walk, 1,000,000 operations | 4,032,512 copies (4.033 per operation) | 0 copies |

**Why it happens.** The naive rule leaves **no room between "just grown" and "about to shrink"**: right after a resize the array sits exactly at a threshold for the opposite resize.

## 13. The fix: a gap between the two thresholds

**The idea.** Use two thresholds that are far apart: **grow by a factor of 2 when full; shrink to half the capacity when the size falls to a quarter of the capacity** (never below the minimum capacity 4).

**Repeat the same experiment with the fix.** Same start (size 8, capacity 16), same alternation. The second table of `java -cp out ArrayTrace thrash`:

| operation | size after | capacity after | copies in this operation | copies so far in the test |
| --- | --- | --- | --- | --- |
| append #1 | 9 | 16 | 0 | 0 |
| removeLast #1 | 8 | 16 | 0 | 0 |
| append #2 | 9 | 16 | 0 | 0 |
| removeLast #2 | 8 | 16 | 0 | 0 |
| append #3 | 9 | 16 | 0 | 0 |
| removeLast #3 | 8 | 16 | 0 | 0 |

No copy at all: the array of 16 would shrink only when the size falls to 4.

**What each resize leaves behind.**

| After… | The array holds | That is | To trigger the next grow it needs | To trigger the next shrink it needs |
| --- | --- | --- | --- | --- |
| a **grow** from c to 2c | c + 1 elements | a little over half of 2c | c more appends (c − 1 fill it, the next one grows it) | to lose c/2 + 1 elements |
| a **shrink** from C to C/2 | C/4 elements | exactly half of C/2 | C/4 + 1 more appends | to lose C/8 elements |

Either way, about a quarter of the new capacity in cheap operations must happen between two resizes, and each resize costs at most the current size. That is the intuition for O(1) amortised.

```mermaid
flowchart LR
    Mid["steady state: cap/4 < size <= cap"]
    Mid -->|"append when size == cap: grow, copy cap elements"| G["just grown: cap' = 2cap, size = cap + 1, a little over half full"]
    G --> Mid
    Mid -->|"removal makes size <= cap/4: shrink, copy cap/4 elements"| S["just shrunk: cap' = cap/2, size = cap/4, exactly half full"]
    S --> Mid
```

**How to read this diagram.** The box on the left is the normal state; the two boxes on the right are the states **right after** a resize. Follow either arrow out of the normal state: it leads to a state that is about half full, which is far from both thresholds (full on one side, a quarter on the other). The return arrows show that the structure must absorb many operations before it reaches a threshold again.

## 14. The proof for removals: the other half of the potential

**The situation.** The potential Φ of section 10 has a second line for arrays below half full, and until now nothing used it. Here it is used.

**Do it.** A full array of capacity 16, then 12 removals with the quarter rule. `java -cp out ArrayTrace removal`:

| operation | actual cost | size, capacity before | Φ before | size, capacity after | Φ after | amortised |
| --- | --- | --- | --- | --- | --- | --- |
| removeLast #1 | 1 | 16, 16 | 16 | 15, 16 | 14 | -1 |
| removeLast #2 | 1 | 15, 16 | 14 | 14, 16 | 12 | -1 |
| removeLast #3 | 1 | 14, 16 | 12 | 13, 16 | 10 | -1 |
| removeLast #4 | 1 | 13, 16 | 10 | 12, 16 | 8 | -1 |
| removeLast #5 | 1 | 12, 16 | 8 | 11, 16 | 6 | -1 |
| removeLast #6 | 1 | 11, 16 | 6 | 10, 16 | 4 | -1 |
| removeLast #7 | 1 | 10, 16 | 4 | 9, 16 | 2 | -1 |
| removeLast #8 | 1 | 9, 16 | 2 | 8, 16 | 0 | -1 |
| removeLast #9 | 1 | 8, 16 | 0 | 7, 16 | 1 | 2 |
| removeLast #10 | 1 | 7, 16 | 1 | 6, 16 | 2 | 2 |
| removeLast #11 | 1 | 6, 16 | 2 | 5, 16 | 3 | 2 |
| removeLast #12 | 5 (shrink: copy 4) | 5, 16 | 3 | 4, 8 | 0 | 2 |

**What happened?** While the array is at least half full each removal lowers Φ by 2 (amortised −1). Below half full Φ = cap/2 − size, so each removal *raises* Φ by 1 and the amortised cost is 2. The shrink at size 4 costs 5 (copy 4, plus 1) and Φ falls from 3 to 0, so the amortised cost is 2 again.

**The three removal cases, with letters.**

| Case | Actual cost | ΔΦ | Amortised cost |
| --- | --- | --- | --- |
| `removeLast`, no shrink, size stays ≥ cap/2 | 1 | −2 | **−1** |
| `removeLast`, no shrink, size drops below cap/2 | 1 | +1 | **2** |
| `removeLast` with shrink: size before = cap/4 + 1, copy cap/4 | cap/4 + 1 | Φ before = cap/2 − (cap/4 + 1) = cap/4 − 1; after: cap′ = cap/2 and size = cap/4 = cap′/2, so Φ = 0; ΔΦ = −(cap/4 − 1) | (cap/4 + 1) − (cap/4 − 1) = **2** |

Together with the three append rows of section 10, **every operation has amortised cost at most 3**, Φ is never negative, and Φ(start) = 2. By the telescoping sum m operations cost at most 3m + 2, that is at most **2m + 2 element copies**. `java -cp out ShrinkMeasure` checks the table for each operation of a three-million-step sequence of waves of growth and shrinking:

```text
potential check over 3000000 operations: largest amortised cost 3.0, smallest -1.0, smallest phi 0.0
  actual total 4976608 <= 3*ops + phi(start) = 9000002, phi(start) = 2
```

The largest amortised cost is exactly 3, the smallest exactly −1, and Φ never goes below 0. The measured total is far below the bound because the bound must hold for the worst sequence and a random one is kind. **The Lab 1 grader checks this bound as a limit of 2 copies per operation on its runs; the proof gives at most 2m + 2 copies in total.** The chapter [01b Arrays](../../../../02_Data_Structures/01b_Arrays/01_5w1h_why_this_chapter.md#why-halving-on-delete-needs-a-threshold) has a short statement of the same idea ("why halving on delete needs a threshold").

---

🔬 **Section Challenge — Shrinking**

**Challenge 5 (Calculation):** Generalise the rule: shrink to half the capacity as soon as the size is at most t · capacity. Take the worst repeating cycle (remove until the shrink, then append until the array has grown back to the old capacity C) and compute its copies per operation as a function of t. Evaluate for t = ¼ and t = 0.49.

<details><summary>Answer</summary>

The shrink copies t·C elements. Afterwards the array has capacity C/2 and holds t·C elements, so it takes C/2 − t·C = C(½ − t) appends to fill it; the grow then copies C/2 elements. To bring the size from C/2 + 1 back down to t·C the cycle needs C(½ − t) removals again. One cycle therefore copies (t + ½)·C elements in about 2C(½ − t) operations: **(t + ½) / (2(½ − t)) copies per operation**. For t = ¼ that is 0.75/0.5 = **1.5**; for t = 0.49 it is 0.99/0.02 = **49.5**; for t = ½ (the naive rule) the denominator is 0. `python shrink_threshold.py` simulates the cycle:

| threshold t | copies per operation (simulated) | predicted (t + ½)/(2(½ − t)) |
| --- | --- | --- |
| 0.125 | 0.85 | 0.83 |
| 0.250 | 1.54 | 1.50 |
| 0.400 | 4.60 | 4.50 |
| 0.450 | 9.69 | 9.50 |
| 0.490 | 49.48 | 49.50 |

The lesson is quantitative: the **gap between the threshold and one half** is the denominator of the cost; a gap of 0.01 is a 49-fold penalty and a gap of ¼ costs only 1.5.

</details>

**Challenge 6 (Calculation):** The array has capacity 64 and size 17. Which operation triggers the next shrink, how many copies does it cost, and what is the capacity afterwards?

<details><summary>Answer</summary>

The shrink condition is size ≤ cap/4 = 16, so **one removal** (size 17 → 16) triggers it. The shrink copies the 16 remaining elements into a new array of capacity 32. Afterwards the array is exactly half full (16 of 32); it takes 16 appends to fill it, or 8 removals (size 8 = 32/4) to shrink again to capacity 16.

</details>

**Challenge 7 (Scenario):** A service keeps a buffer of pending jobs as a dynamic array with the quarter rule. Load alternates: one hour with 1,000,000 jobs queued, then one hour with 100. Describe what the structure does and what it costs, and say whether it would be better never to shrink.

<details><summary>Answer</summary>

On the way down the structure halves its capacity each time the size reaches a quarter of it, from about 2²⁰ slots to 256 through 12 shrinks, copying at most 2²⁰/4 + 2²⁰/8 + … < 2²⁰/2 ≈ 524,000 elements in total, once per hour; on the way up it doubles 12 times for about 10⁶ copies (less than 2 × 10⁶). Both are negligible per job over an hour, and the amortised bound guarantees it. Whether to shrink is a **memory** decision, not a time decision: holding a million slots through the quiet hour costs 4 MB for an `int[]` (4 to 8 MB of references for an object array, depending on the JVM) for nothing. If the memory is wanted elsewhere, shrink; if the pattern repeats and memory is plentiful, never shrinking saves the copies and the garbage-collection work of reallocation. A middle course is to shrink only when the size has stayed low for some time.

</details>

---

## 15. What an amortised bound promises, and what it does not

**It is a guarantee about sequences.** For every sequence of m operations from the empty structure the total cost is O(m). That is stronger than an average-case claim, which needs a probability distribution over the inputs: *amortised analysis has no probability in it.* An adversary who picks the worst sequence still only gets the bound (the grader's thrash test is an adversary of this kind). In L04 you meet **expected** cost, which does rest on randomness; do not confuse the two.

**It is not a guarantee about a single operation.** One `append` into a full array of size n still copies n elements. `java -cp out GrowthMeasure` prints, after the table of section 4, the largest single append for n = 1,000,000:

| rule | copies in the worst single append |
| --- | --- |
| +1 | 999,999 |
| +16 | 999,988 |
| +1024 | 999,428 |
| ×1.5 | 699,913 |
| ×2 | 524,288 |
| ×4 | 262,144 |

For a batch job that cost vanishes in the total. For a service with a latency budget, such as a trading system or the frame loop of a game, one append that stalls for half a million copies is a **latency spike**, and a chart of the mean latency hides it. Three remedies, in order of use:

1. **Pre-size when you know n:** `new ArrayList<>(n)` or `ensureCapacity(n)` allocates once, and no append copies while the size stays within the reservation. The price is unused memory if your n was too large.
2. **Do not expect the factor to remove the spike.** The largest single copy is about the size at the last resize, whatever the rule (table above). What helps is **chunked storage**, an array of fixed-size blocks, where growing copies only the small array of block references and never the elements, at the price of two memory lookups per index (this layout is **not verified here**).
3. **De-amortise:** allocate the new array early and copy a few elements with *every* append, so that no single operation copies more than a constant number. The structure becomes worst-case O(1) per append with more complicated code; used in real-time systems and **not verified here**.

**It assumes the structure is used sequentially from a known state.** If the same expensive state can be *reused* (a persistent structure, or a snapshot resized again and again from the same full array), an adversary can repeat the expensive operation as often as they like without paying for the cheap ones that built the credit, and the amortised bound no longer applies. This is why persistent structures need different techniques.

The same argument returns later: L04 uses it for hash tables that double when the load grows. When you meet it, ask the three questions of this lecture: **what is the expensive event, how often can it occur, and what did the cheap operations store up that pays for it?**

## 16. Invariants, and how to test a dynamic array

**The situation.** You have to write the array of Lab 1, and you want to know when it is correct. Write the facts that must hold whenever an operation is **not** in the middle of running; each operation may break them inside its body but must restore them before it returns. For the array of Lab 1:

1. `capacity` is at least 4 and equals 4 times a power of two (the array starts at 4 and only doubles or halves);
2. `0 ≤ size ≤ capacity`;
3. `capacity == 4` or `size > capacity / 4` (the quarter rule has had its chance to run);
4. slots `0 … size − 1` hold the elements in order; slots from `size` upward have no meaning.

**Why a resize keeps them.** A resize preserves (4) because it copies **exactly `size` elements** into the first slots of the new array, and it re-establishes (3) because after a grow the array is a little over half full and after a shrink exactly half full (the table of section 13). The proof of the amortised bound needs (2) and (3) as well: the last rows of its two tables are right only because the array grows exactly at size = capacity and shrinks exactly at a quarter of the capacity.

**How the lab checks it.** The models in `GrowthMeasure` and `ShrinkMeasure` track only capacity, size and a copy counter. The Lab 1 grader checks the real implementation with the same two ingredients: it asserts invariants (2) and (3) after **every** step of a 200,000-operation random run (the first violation is reported with its step number) and compares the contents with `java.util.ArrayList`; and it reads the copy count from the counting class `Mem`, which is how "at most 2 copies per operation" is enforced without a clock.

**Why the random run comes in waves.** A plain 50/50 random sequence is a random walk: after m steps it is typically only about √m away from where it started. The walk of section 12 started 1,024 elements from the nearest threshold and never reached one in a million steps, which is why it made 0 copies; with other seeds the same walk sometimes does reach a threshold. Such a walk spends long stretches in one region and exercises the resize code rarely and unevenly. So the run is shaped in **waves** of mostly-appends and mostly-removals. Directed tests cover the rest: the exact capacity sequence 4, 8, 16, …, a removal from an empty array, an index of −1 and of `size`, and the alternation at the shrink boundaries.

## 17. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Appending n items takes quadratic time | The capacity grows by a constant (+1, +1024) | Count copies for n and 10n: a factor of 100 means quadratic | Multiply the capacity by a factor g > 1 |
| Memory use never goes down after a spike | No shrink rule (the `ArrayList` default) | Compare capacity with size after the load drops | `trimToSize()`, or a shrink rule with a gap |
| CPU spikes in a loop of appends and removals near one size | Grow and shrink thresholds adjacent (shrink at half) | Count copies per operation on an alternating sequence | Shrink to half at a quarter |
| A latency spike once in a while on an otherwise fast path | One resize of a large array | Plot the maximum, not the mean, latency per call | Pre-size, chunk the storage, or de-amortise |
| Stale data after an append | Code kept a reference to the old backing array, which was replaced when the array grew | Check whether any code keeps the backing array | Never hold the backing array; go through the container |
| An amortised bound "proved" by showing one cheap case | Only the cheap path was analysed | Check that every case of the potential table is present | Do all cases: no resize, resize, shrink, no shrink |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "Adding 1,024 slots each time is nearly as good as doubling." | It is quadratic like adding 1. At n = 1,000,000 it copies 488 elements per append, doubling 1.05 (section 4). |
| "Amortised O(1) means that every append is fast." | One append can still copy the whole array. The promise is about the total of a sequence. |
| "Amortised is the same as average case." | An average case needs a probability distribution of inputs. An amortised bound holds for the worst sequence, without probability. |
| "The coins are stored somewhere in the program." | They exist only in the proof. |
| "If doubling when full is good, then halving when half full is good." | The array is then full after each shrink, and the next append copies again. Shrink at a quarter. |
| "`ArrayList` gives memory back when I remove elements." | Its capacity stays. Only `trimToSize()` reduces it (section 7). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Capacity, size** | the number of slots of the array; the number of slots in use |
| **Resize** | allocate an array with another capacity and copy all elements |
| **Growth factor** | new capacity divided by old capacity |
| **Amortised cost a** | every sequence of m operations costs at most a · m + b in total |
| **Aggregate method** | add up the whole sequence, then divide |
| **Accounting method** | every operation pays a fixed fee; the balance must never become negative |
| **Potential Φ** | a number ≥ 0 that belongs to the state; amortised cost = actual cost + change of Φ |
| **Thrashing** | the structure grows and shrinks again and again instead of working |
| **Latency spike** | one operation that takes much longer than the others |

## 18. The lecture on one page

- **The array.** A dynamic array owns a **capacity** and a **size**; `append` is a write unless the array is full, when it allocates a bigger array and **copies every element**.
- **Growth.** Growing by a constant k costs about n²/(2k) copies for n appends. Growing by a factor g > 1 costs less than n · g/(g − 1). Doubling costs less than 2n. The factor trades copies against unused memory.
- **Amortised cost** is a worst-case bound on sequences, with no probability in it. Aggregate: sum the sequence (total < 3m). Accounting: fee 3, two coins stored on the new element, the balance never negative. Potential: amortised = actual + ΔΦ, at most 3 for append and at most 2 for removal.
- **Shrinking** needs a gap: halve the capacity when the size reaches a **quarter**, so the array is left half full. Shrinking at half full thrashes: 2,048 copies per operation against 0 in the measurement.
- **One operation** can still be slow: pre-size, chunk the storage or de-amortise if a single resize is too slow.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in brackets.

1. An array starts with capacity 4 and doubles when it is full. Which of the first 20 appends copy, and how many elements in total? (2, 3)
2. The same array adds 4 slots each time instead. How many elements do 20 appends copy? (3)
3. Why does adding 100 slots each time give a quadratic total, although 100 is a big step? (5)
4. What does the savings account hold right after a resize with a fee of 3, and why does a fee of 2 fail? (9)
5. Compute the amortised cost of the append that grows the array from 16 to 32, with the potential of section 10. (10)
6. An array of capacity 16 holds 9 elements. You alternate one removal and one append. How many elements are copied per operation with "shrink at half", and how many with "shrink at a quarter"? (12, 13)
7. A colleague says: "append is amortised O(1), so I can use it in a loop that must finish each step within a millisecond." What do you answer? (15)

<details><summary>Answers with reasons</summary>

1. Appends 5, 9 and 17 copy 4, 8 and 16 elements: 28.
2. The array is full at sizes 4, 8, 12 and 16, so appends 5, 9, 13 and 17 copy 4 + 8 + 12 + 16 = 40. For 20 appends that is not much more than 28. The difference grows with n.
3. The number of resizes is n/100 and each one copies everything so far. The sum 100 + 200 + … + n is about n²/200. A bigger step makes the number smaller, but the n² stays.
4. 6 coins (with fee 3 the balance after each copy in the table is 6). With fee 2 each append saves only one coin. The c/2 elements added since the last resize hold c/2 coins, but copying needs c.
5. Before: size 16, capacity 16, Φ = 2 · 16 − 16 = 16. Actual cost 16 + 1 = 17. After: size 17, capacity 32, Φ = 34 − 32 = 2. Amortised cost 17 + 2 − 16 = 3.
6. With "shrink at half" the first removal leaves 8 elements and shrinks the array to 8 slots, all in use; the next append grows it back to 16. From then on every operation copies 8 elements. With "shrink at a quarter" nothing is copied, because the size stays between 8 and 9 and the limits are 4 and 16.
7. Single appends can still copy the whole array. If the number of elements is known, reserve the capacity first. If not, measure the largest delay, or use a structure that grows in blocks.

</details>

If all seven are right, do [Lab 1](../labs/LAB1_Dynamic_Arrays_And_Deques.md), the array part.

**Next:** [L03](L03_Linked_Lists_Stacks_Queues_Deques.md) takes the other end of the design space: structures where inserting or removing at the **front** is as cheap as at the back. You compare the circular buffer, which is the dynamic array of this lecture with wrap-around indices (Lab 1's graded task), against linked lists, with counted costs.

## Reading

- ODS Ch 2 *Array-Based Lists* (read before Lab 1).

The chapter number and title were checked against the book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the book's.
