> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 7 · Previous: [L06 Sorting I](L06_Sorting_I_Merge_Sort_And_The_Lower_Bound.md) · Lab: [Lab 3](../labs/LAB3_Sorting_And_Selection.md) · Exercises: [Sheet 3](../exercises/SHEET3_Sorting.md) · Next: [L08](L08_Priority_Queues_Binary_Heaps_And_Decrease_Key.md)

# L07 — Sorting II: Quicksort, Heap Sort, Selection and Radix Sort

| | |
| --- | --- |
| **Why this matters** | Quicksort is usually the fastest way to sort in memory, and with the wrong pivot rule it becomes quadratic on sorted data, which is exactly what real programs feed it. This lecture shows how to avoid that, how to find a median without sorting, and how to sort integers without comparing them. |
| **What you can do afterwards** | (1) run a partition by hand, writing the array after every step of i and j, and state its loop invariant; (2) show with counted comparisons that quicksort with a fixed pivot rule takes n(n−1)/2 comparisons on sorted input, and that a random pivot on the same array does not; (3) derive the expected number of comparisons of randomised quicksort, 2(n+1)H(n) − 4n ≈ 2n ln n, first for n = 3 by listing the cases and then in general, and compare it with measurement; (4) explain why duplicates ruin the simple partition of section 1 and show three-way partitioning on an array with many equal keys; (5) run heap sort with array and tree side by side after each sift; (6) select the k-th smallest element in expected linear time, and describe how median of medians makes it worst-case linear; (7) run counting sort and LSD radix sort digit by digit, say why they are not bound by L06's lower bound, why every pass after the first must be stable, and choose how many bits to take per pass |
| **You need** | L06 (comparison counting, merge sort, stability, the lower bound); L01 (recurrences); L04 (linearity of expectation, indicator variables); L05 (harmonic numbers); B1-DISC (counting, probability of equally likely cases) |
| **Reading** | algs4 §2.3 *Quicksort* and §2.5 *Sorting Applications*; ODS Ch 11 *Sorting Algorithms* |
| **Time and route** | About 4.5 hours in three sittings of 90 minutes: Part 1 is sections 1–7 (quicksort), Part 2 is sections 8–11 (heap sort and selection), Part 3 is sections 12–18 (counting and radix sort, choosing, summary). Core path: sections 1 to 4, 6, 8, 10, 13 and 14. Deep dives: sections 5, 7, 9, 11 and 15. Practice: seven challenges, the self-test, then [Lab 3](../labs/LAB3_Sorting_And_Selection.md) and Sheet 3, exercises 3, 4, 6 and 8 to 10. |
| **Verified on** | Windows 11 Home (10.0.26200), JDK 1.8.0_211 (`javac`/`java` from Git Bash), Python 3.13.14. Every table of counts and every trace is printed by [`SortTrace.java`](../labs/lab3/SortTrace.java) or [`DemoL07.java`](../labs/lab3/DemoL07.java) in [`../labs/lab3/`](../labs/lab3/). Compile once with `javac -d out *.java` from that folder, then run for example `java -cp out SortTrace partition`; the command is named in each section. The programs use fixed seeds and count comparisons or array operations, never time. [`check_lectures.py`](../labs/lab3/check_lectures.py) compares the tables on this page with a fresh run, recomputes the numbers of the challenges and tests the Java code. Nothing checks the proofs but a reader. |

## Before you start

- **Cost means counted comparisons,** as in L06. For n = 1,000 merge sort needs at most 8,977, a quadratic sort 499,500. (Sections 13 to 15 count array operations, because their algorithms compare nothing.) As before, **lg** means log₂ and **ln** the natural logarithm.
- **Stable** means that records with equal keys keep their input order (L06 section 8).
- **Expected value.** The average of all outcomes, weighted by their probabilities. If a cost is 3, 2 or 3 with probability 1/3 each, the expected cost is 8/3. Expected values add up, also for events that depend on each other (linearity, L04).
- **Harmonic number.** H(n) = 1 + 1/2 + 1/3 + … + 1/n. For example H(4) = 25/12 ≈ 2.08. It grows very slowly: H(n) ≈ ln n + 0.58 (L05).
- **L06's lower bound** holds for algorithms that only compare keys. Part 3 uses that "only".

## The big picture

```mermaid
flowchart LR
    P["Partition around a pivot"] -->|"continue on both sides"| Q["Quicksort"]
    P -->|"continue on one side"| S["Quickselect: the k-th smallest"]
    Q -->|"pivot always the smallest or the largest"| B["n(n−1)/2 comparisons"]
    Q -->|"random pivot"| G["about 1.39 n lg n on average"]
    H["Max-heap in the array"] --> HS["Heap sort: never more than 2n lg n"]
    K["Use the key as an array index"] --> CS["Counting sort"]
    CS -->|"one digit after the other"| RS["Radix sort: no comparisons of keys"]
```

**How to read this diagram.** The three boxes without an incoming arrow are the three ideas of the lecture. Each arrow says what you do with the idea and leads to an algorithm or to its cost. Partitioning gives two algorithms, and the choice of the pivot decides whether the first one is fast or slow.

**Five questions lead through the lecture.** Why can quicksort be so slow, and why does a random pivot help (sections 1 to 5)? What do equal keys change (6, 7)? Is there a guarantee without extra memory (8, 9)? Do you have to sort to find the median (10, 11)? How can a sort be faster than L06 seems to allow (12 to 15)?

**The whole lecture in a few sentences.** Quicksort does its hard work before the recursive calls: it partitions the array around a pivot so that nothing has to be merged afterwards. Its cost depends entirely on how even the split is: a pivot that is always the smallest or largest costs n(n−1)/2 comparisons, a random pivot costs about 1.39 n lg n on average for every input with distinct keys, and equal keys need a three-way partition. Heap sort guarantees n log n in place; quickselect finds the k-th smallest without sorting, in expected linear time, by following only one side of the partition. Finally, counting sort and radix sort do not compare keys at all: they use a key as an array index, which is outside the model of L06, so the lower bound does not apply. Radix sort sorts by one digit after another, and it works because its passes are stable.

---

# Part 1 — Quicksort

## 1. Partitioning around a pivot, step by step

**The situation.** Merge sort does its hard work *after* the recursive calls (the merge). Quicksort turns this round. Choose one element, the **pivot**. Rearrange the array so that everything smaller than the pivot is on its left and everything else on its right. This step is called **partitioning**. After it, the pivot is already in its final place, and the two sides can be sorted independently by recursion. There is nothing left to combine, so the sort works **in place**, with no auxiliary array.

**The scheme.** **Lomuto's partition** takes the last element as the pivot and scans left to right with two indices: `j` is the element being examined, `i` marks the end of the "smaller than the pivot" region.

```java
static int lomuto(int[] a, int lo, int hi) {      // partitions a[lo..hi], returns the pivot's final index
    int p = a[hi], i = lo - 1;                    // i marks the end of the "smaller than p" region
    for (int j = lo; j < hi; j++)
        if (compare(a[j], p) < 0) swap(a, ++i, j);   // a[j] < p: grow the small region by swapping it in
    swap(a, i + 1, hi);                           // put the pivot between the two regions
    return i + 1;
}

static void quickLast(int[] a, int lo, int hi) {
    if (lo >= hi) return;
    int m = lomuto(a, lo, hi);
    quickLast(a, lo, m - 1);
    quickLast(a, m + 1, hi);
}
```

**Do it.** The array `5 2 8 1 9 3`, pivot p = 3 (the last element). In the "array" column `{...}` is the region of elements smaller than p, `(...)` the region of elements at least p, the plain numbers have not been examined, and the number after `; pivot` is the pivot. `java -cp out SortTrace partition`:

| step | j | a[j] < p ? | action | i after | array |
| --- | --- | --- | --- | --- | --- |
| start | - | - |  | -1 | {} () 5 2 8 1 9 ; pivot 3 |
| 1 | 0 | 5 < 3? no | nothing moves: the large region grows | -1 | {} (5) 2 8 1 9 ; pivot 3 |
| 2 | 1 | 2 < 3? yes | swap a[0] and a[1]: the small value joins the small region | 0 | {2} (5) 8 1 9 ; pivot 3 |
| 3 | 2 | 8 < 3? no | nothing moves: the large region grows | 0 | {2} (5 8) 1 9 ; pivot 3 |
| 4 | 3 | 1 < 3? yes | swap a[1] and a[3]: the small value joins the small region | 1 | {2 1} (8 5) 9 ; pivot 3 |
| 5 | 4 | 9 < 3? no | nothing moves: the large region grows | 1 | {2 1} (8 5 9)  ; pivot 3 |
| last | - | - | swap the pivot into slot 2 | 1 | 2 1 3 5 9 8  (pivot 3 is in its final slot 2) |

**What happened?**

- Each step examines one element: the third region (not examined) shrinks by one.
- A small value (steps 2 and 4) is swapped to position i + 1, the first slot of the large region; the large value that was there moves to position j and stays in the large region.
- A large value (steps 1, 3, 5) stays where it is, and the large region grows around it.
- At the end the pivot is swapped into slot i + 1 = 2: **everything to its left (2, 1) is smaller, everything to its right (5, 9, 8) is larger**, and 3 will never move again.
- One partition of m elements makes exactly **m − 1 comparisons**, one per non-pivot element: 5 for m = 6.

**The invariant,** at the top of every iteration of the loop: *`a[lo..i]` contains only elements smaller than `p`; `a[i+1..j−1]` contains only elements at least as large as `p`; `a[j..hi−1]` has not been examined; and `a[hi]` is `p`.* At the start i = lo − 1 and j = lo, so the first two regions are empty (the first row of the table). Each iteration keeps it, as the table shows. When the loop ends nothing is unexamined, and the final swap leaves the small elements left of the pivot and the others right of it. The same invariant is written out in the repository's [partition-invariant proof](../../../../03_Algorithms/02b_Sorting_Advanced/01_university_proof_corner.md#correctness-quicksort-partition-invariant), and the [visual trace](../../../../03_Algorithms/02a_Sorting_Fundamentals/04_quick_sort.md#visual-trace) there shows the pointers moving on the same array; read it next to the table above.

```mermaid
flowchart LR
    subgraph before["During the scan (Lomuto)"]
        direction LR
        S["a[lo..i]: smaller than p"] --- M["a[i+1..j-1]: at least p"] --- U["a[j..hi-1]: not yet examined"] --- P["a[hi]: the pivot p"]
    end
    subgraph after["After the last swap"]
        direction LR
        S2["smaller than p"] --- PP["p in its final place"] --- B2["at least p"]
    end
    before --> after
```

**How to read this diagram.** The top row is the array in the middle of a partition, split into four regions from left to right; the invariant says what each region contains. The arrow leads to the final state, where the pivot sits between the small and the large part. The pivot's final position is decided by how many elements are smaller, not by where it started.

## 2. Quicksort on a sorted array: the bad pivot

**The situation.** After partitioning, two independent smaller problems remain. Whether they are about the same size or wildly different decides everything. Try the last-element rule on the most innocent input there is: an array that is already sorted, `1 2 3 4 5 6 7`.

**Do it.** Every partition of every call, written down. `java -cp out SortTrace badpivot`, first table:

| depth | part before partitioning | pivot | comparisons | part after: smaller [pivot] larger |
| --- | --- | --- | --- | --- |
| 0 | 1 2 3 4 5 6 7 | 7 | 6 | 1 2 3 4 5 6 [7]  |
| 1 | 1 2 3 4 5 6 | 6 | 5 | 1 2 3 4 5 [6]  |
| 2 | 1 2 3 4 5 | 5 | 4 | 1 2 3 4 [5]  |
| 3 | 1 2 3 4 | 4 | 3 | 1 2 3 [4]  |
| 4 | 1 2 3 | 3 | 2 | 1 2 [3]  |
| 5 | 1 2 | 2 | 1 | 1 [2]  |

Total comparisons 21; the deepest call is at depth 5.

**What happened?** The last element of a sorted array is its maximum. The partition moves nothing, puts the pivot back where it was, and leaves *all* the other elements on the left. Each call therefore removes just one element, and the cost obeys

T(n) = T(n − 1) + (n − 1),  T(1) = 0,

which is (n − 1) + (n − 2) + … + 1 = **n(n − 1)/2** (21 for n = 7), with n − 1 partitions nested inside each other. A reversed array makes the last element the minimum, with the same result. So does an array in which all elements are equal, for a reason section 6 explains.

**Measured at scale.** `java -cp out DemoL07`, section 1, comparisons counted:

| n | random input | sorted | reverse | all equal | n(n−1)/2 |
| --- | --- | --- | --- | --- | --- |
| 500 | 4,891 | 124,750 | 124,750 | 124,750 | 124,750 |
| 1,000 | 9,778 | 499,500 | 499,500 | 499,500 | 499,500 |
| 2,000 | 24,946 | 1,999,000 | 1,999,000 | 1,999,000 | 1,999,000 |

The three bad inputs cost **exactly** n(n−1)/2, and doubling n multiplies the cost by four. The random input costs 25 to 80 times less. And the bad inputs are not exotic. Real data is often sorted already, sorted by an earlier step, or full of equal keys. A quicksort that is fast on random test data and quadratic on real data is a classic production bug; the repository's [sorting pitfalls page](../../../../03_Algorithms/02a_Sorting_Fundamentals/04_quick_sort.md#when-sorting-breaks) lists it next to the others.

**The second cost: depth.** The recursion is about n calls deep on these inputs, which overflows the call stack for large n. The standard repair is to recurse into the *smaller* part and loop on the larger, which bounds the depth by lg n whatever the pivots are; the time bound is unaffected.

**Why not a cleverer fixed rule?** The median of the first, the middle and the last element helps on sorted input. But a rule that looks at a few fixed places can always be fooled: somebody who knows the rule can build an input on which nearly all elements land on one side every time, and the cost is quadratic again. `check_lectures.py` builds such an input against the median of three: for n = 1,000 it costs 251,000 comparisons, about n²/4, where a random input costs about 10,000. A rule that looks at *all* elements can find a good pivot for certain (section 11), but it costs too much for everyday sorting. The usual way out is randomness.

## 3. The same sorted array, with a random pivot

**The situation.** Pick the pivot **uniformly at random** from the part being sorted (swap it to the end, then partition as before). Run the same sorted array `1 2 3 4 5 6 7`. `java -cp out SortTrace badpivot`, second table (the random numbers have a fixed seed). Every row shows the part after the random pivot has been swapped to its end:

| depth | part before partitioning | pivot | comparisons | part after: smaller [pivot] larger |
| --- | --- | --- | --- | --- |
| 0 | 1 2 3 7 5 6 4 | 4 | 6 | 1 2 3 [4] 5 6 7 |
| 1 | 1 2 3 | 3 | 2 | 1 2 [3]  |
| 2 | 1 2 | 2 | 1 | 1 [2]  |
| 1 | 5 7 6 | 6 | 2 | 5 [6] 7 |

Total comparisons 11, deepest call 2.

**What happened?** This time the pivot 4 happened to be the median, and each side got three elements; after that two more partitions finished the job. 11 comparisons instead of 21, depth 2 instead of 5. A single run proves nothing (another run may pick a worse pivot), but notice what changed: **the cost no longer depends on the order of the input, only on the pivots, which the algorithm chooses**. Whatever the array looks like, each choice of pivot is equally likely to be any rank. The running time is now a random variable, and what we compute is its expectation.

## 4. The expected number of comparisons

**The situation.** Section 3's run was one sample. We want the average over all the pivot choices the algorithm can make. The derivation is one of the most beautiful in the course because it never writes down a recurrence. It counts **pairs**.

**First, n = 3 by listing the cases.** Call the three keys in sorted order z₁ < z₂ < z₃. The first pivot is z₁, z₂ or z₃ with probability 1/3 each. `java -cp out SortTrace expect3`:

| first pivot | comparisons in the first partition | what is left | comparisons for the rest | total |
| --- | --- | --- | --- | --- |
| z1 | 2 | z2 z3 on the right | 1 | 3 |
| z2 | 2 | z1 on the left, z3 on the right | 0 | 2 |
| z3 | 2 | z1 z2 on the left | 1 | 3 |

The expected number is (3 + 2 + 3)/3 = 8/3 = 2.6667.

**Now count by pairs.** Which pairs were compared in each case? With pivot z₁: (z₁,z₂), (z₁,z₃), then (z₂,z₃). With pivot z₂: (z₂,z₁), (z₂,z₃), and **never** (z₁,z₃). With pivot z₃: (z₃,z₁), (z₃,z₂), then (z₁,z₂). So (z₁,z₂) and (z₂,z₃) are compared in every case (probability 1), and (z₁,z₃) is compared except when z₂ is the first pivot: probability 2/3. The program computes these probabilities exactly (it follows all pivot choices):

| pair for n = 3 | probability that the pair is compared (computed exactly) | 2 / (j − i + 1) |
| --- | --- | --- |
| (z1, z2) | 1.0000 | 1.0000 |
| (z1, z3) | 0.6667 | 0.6667 |
| (z2, z3) | 1.0000 | 1.0000 |

The sum over the 3 pairs is 2.6667: the expected cost equals the sum of the probabilities that the pairs are compared. The right-hand column is a formula that fits all three: **2/(j − i + 1)**.

**Why that formula, in general.** Let z₁ < z₂ < … < zₙ be the keys in sorted order (distinct). Two facts:

1. **Every pair is compared at most once**: a comparison is always between the pivot and another element of its part, and the pivot is then finished and never compared again.
2. **When are zᵢ and zⱼ compared?** Look at the set S = {zᵢ, zᵢ₊₁, …, zⱼ}. As long as no element of S has been chosen as pivot, all of S stays together in one part (every pivot so far is smaller or larger than all of S). The first time a pivot is chosen from S, two things can happen. If the pivot is zᵢ or zⱼ, the two are compared (the pivot is compared with every other element of its part). If it is an element strictly between them, zᵢ and zⱼ land on opposite sides and are **never** compared. The first pivot from S is uniform over its j − i + 1 members, so

**Pr[zᵢ and zⱼ are compared] = 2/(j − i + 1).**

For n = 3 this is the table above. For n = 4 the program confirms all six pairs:

| pair for n = 4 | probability (computed exactly) | 2 / (j − i + 1) |
| --- | --- | --- |
| (z1, z2) | 1.0000 | 1.0000 |
| (z1, z3) | 0.6667 | 0.6667 |
| (z1, z4) | 0.5000 | 0.5000 |
| (z2, z3) | 1.0000 | 1.0000 |
| (z2, z4) | 0.6667 | 0.6667 |
| (z3, z4) | 1.0000 | 1.0000 |

The sum is 4.8333 = 29/6.

**Add over all pairs.** Let Xᵢⱼ = 1 if zᵢ and zⱼ are ever compared; the cost is the sum of the Xᵢⱼ, and by linearity of expectation E[cost] = Σᵢ<ⱼ Pr[zᵢ, zⱼ compared]. Group the pairs by d = j − i + 1, which takes the values 2 … n; there are n − d + 1 pairs with a given d:

E[cost] = Σ_{d=2}^{n} (n − d + 1) · 2/d = 2(n + 1) Σ_{d=2}^{n} 1/d − 2(n − 1) = 2(n + 1)(H(n) − 1) − 2(n − 1) = **2(n + 1)H(n) − 4n**,

where H(n) = 1 + ½ + … + 1/n is the harmonic number, H(n) ≈ ln n + 0.5772. So E[cost] ≈ 2n ln n − 2.85n, whose leading term is 2n ln n = 2 ln 2 · n lg n ≈ **1.39 n lg n**. The repository's [expected-quicksort section](../../../../03_Algorithms/02b_Sorting_Advanced/01_university_proof_corner.md#why-randomized-quicksort-is-expected-on-log-n) gives the same argument in compressed form.

**Check against the recurrence.** The average also satisfies C(n) = (n − 1) + (2/n)(C(0) + … + C(n−1)). `java -cp out SortTrace expect` computes both for small n:

| n | C(n) from the recurrence | 2(n + 1)H(n) − 4n |
| --- | --- | --- |
| 1 | 0.0000 | 0.0000 |
| 2 | 1.0000 | 1.0000 |
| 3 | 2.6667 | 2.6667 |
| 4 | 4.8333 | 4.8333 |
| 5 | 7.4000 | 7.4000 |
| 6 | 10.3000 | 10.3000 |
| 7 | 13.4857 | 13.4857 |

(Exercise 6 of Sheet 3 asks for n = 5.)

## 5. Measured: the formula against random pivots

**The situation.** The formula counts n − 1 comparisons per partition, as the Lomuto code does. Does a program agree? The demo sorts random permutations with a random pivot and compares the average with the formula. `java -cp out DemoL07`, section 2:

| n | trials | measured average | formula | standard deviation | leading term 2n ln n |
| --- | --- | --- | --- | --- | --- |
| 100 | 400 | 647 | 648 | 60 | 921 |
| 1,000 | 400 | 10,981 | 10,986 | 628 | 13,816 |
| 10,000 | 400 | 155,772 | 155,772 | 6,294 | 184,207 |
| 100,000 | 50 | 2,032,491 | 2,018,053 | 69,554 | 2,302,585 |

And on the **sorted** input, n = 10,000, five runs with random pivots: 154,073, 156,024, 164,564, 152,115 and 141,020 comparisons.

**Read the table in three steps.**

1. The measured averages equal the exact formula to within sampling noise. At n = 100,000 with 50 trials the standard error is about 69,554/√50 ≈ 9,800 and the deviation, 14,400, is about 1.5 standard errors, which is ordinary.
2. The last column is only the *leading term*, 2n ln n ≈ 1.39 n lg n. It overestimates by 18% at n = 10,000 because the lower-order term −2.85n is still large (the ratio of measurement to leading term is 0.85 at n = 10,000 and 0.88 at n = 100,000). Use the exact formula for predictions at this size and the leading term for growth rates.
3. The last line shows what randomness bought: the **same sorted input** that cost 49,995,000 comparisons with the last-element rule (n = 10,000: n(n−1)/2) costs about 150,000, and the five runs differ because the *algorithm* flipped different coins, not because the input changed.

**Two cautions.** The standard deviation says how far a single run typically lies from the average. It is 0.6n to 0.7n in the table (the theory gives 0.648n for large n, stated without proof). So the expectation is not a promise for any single run: one standard deviation is about 3.4% of the mean at n = 10⁵. The probability of anything near quadratic is astronomically small, which is the sense in which randomised quicksort has "no bad inputs". And a three-way partition that compares every element of the part with the pivot (including the pivot itself) makes n comparisons per partition and so runs somewhat higher (section 7).

---

🔬 **Section Challenge — Quicksort's cost**

**Challenge 7 (Calculation):** With the last element as pivot, how many comparisons does quicksort make on the sorted array of n = 2,000 elements, and how deep does the recursion go? What are the corresponding numbers if the first partition happened to split the array exactly in half and every later one did too?

<details><summary>Answer</summary>

On sorted input each partition removes only the pivot, so there are n − 1 = 1,999 partitions of sizes 2,000, 1,999, …, 2, costing 1,999 + 1,998 + … + 1 = **1,999,000** comparisons (the last row of the table in section 2). All of them are nested inside each other: the first is at depth 0 and the last at depth 1,998. With perfect halving B(n) = n − 1 + B(⌊(n−1)/2⌋) + B(⌈(n−1)/2⌉). For n = 2ᵏ − 1 this is (n + 1) lg(n + 1) − 2n (check n = 7: 24 − 14 = 10 = 6 + 2 + 2). For n = 2,000 the recurrence gives **17,964**, about 111 times less, and the deepest partition is at depth 9. The gap between the two is the difference between a split of 1 : n − 1 and a split of 1 : 1, and the whole analysis of quicksort is the study of how far from the worst split a random pivot lands on average.

</details>

**Challenge 8 (Calculation):** Compute the expected number of comparisons of randomised quicksort for n = 3 by listing the pivot choices, and check it against the formula 2(n+1)H(n) − 4n.

<details><summary>Answer</summary>

For n = 3 the first pivot is the smallest, middle or largest element with probability 1/3 each. A pivot at either end costs 2 comparisons and leaves a part of 2 elements, which needs 1 more comparison: 3 in total. A middle pivot costs 2 comparisons and leaves two parts of one element each, which cost nothing: 2 in total. So E = (3 + 2 + 3)/3 = **8/3** ≈ 2.667, the first table of section 4. The formula gives 2·4·H(3) − 12 = 8·(11/6) − 12 = 88/6 − 12 = 16/6 = 8/3. They agree. The pair (z₁, z₃) is compared only when z₂ is not the first pivot, which happens with probability 2/3 = 2/(3 − 1 + 1), as the derivation says.

</details>

---

## 6. Duplicates, and the three-way partition

**The situation.** The derivation above assumed distinct keys, and that is where real data misbehaves. Lomuto's partition sends only elements *smaller* than the pivot to the left, so on an array of equal keys *every* element goes to the right: the split is 0 : n − 1, and the cost is quadratic even with a random pivot.

**Before.** The array `3 1 3 2 3 3 1 3 2` (five 3s, two 1s, two 2s). Take the last element as the pivot: the value 2. We want both 2s together in the middle, so that they never need to be looked at again.

**The scheme.** Divide the part into regions with three indices: `lt` is the first slot of the "equal to p" region, `i` is the element being examined, and `gt` is the last slot that has not been examined. **Invariant:** *`a[lo..lt−1]` < p, `a[lt..i−1]` = p, `a[i..gt]` is unexamined, `a[gt+1..hi]` > p.* This is Dijkstra's **Dutch national flag** partition.

```java
static void quick3(int[] a, int lo, int hi) {
    if (lo >= hi) return;
    int p = a[lo + rnd.nextInt(hi - lo + 1)];      // random pivot VALUE
    int lt = lo, i = lo, gt = hi;
    while (i <= gt) {
        int c = compare(a[i], p);                  // one comparison per element, result kept
        if (c < 0)      swap(a, lt++, i++);        // smaller: move to the left region
        else if (c > 0) swap(a, i, gt--);          // larger: move to the right region (do not advance i)
        else            i++;                       // equal: leave in the middle
    }
    quick3(a, lo, lt - 1);                         // sort only the smaller ones
    quick3(a, gt + 1, hi);                         // and only the larger ones
}
```

**Do it.** `java -cp out SortTrace three` (the last column shows the array as four groups in brackets: less, equal, unexamined, greater):

| step | a[i] against p | action | lt | i | gt | array: [less] [equal] [unexamined] [greater] |
| --- | --- | --- | --- | --- | --- | --- |
| start |  |  | 0 | 0 | 8 | [] [] [3 1 3 2 3 3 1 3 2] [] |
| 1 | 3 > 2 | larger: swap a[i] with a[gt], move gt back, do not move i | 0 | 0 | 7 | [] [] [2 1 3 2 3 3 1 3] [3] |
| 2 | 2 = 2 | equal: leave it in the middle, move i on | 0 | 1 | 7 | [] [2] [1 3 2 3 3 1 3] [3] |
| 3 | 1 < 2 | smaller: swap a[i] with a[lt], move lt and i on | 1 | 2 | 7 | [1] [2] [3 2 3 3 1 3] [3] |
| 4 | 3 > 2 | larger: swap a[i] with a[gt], move gt back, do not move i | 1 | 2 | 6 | [1] [2] [3 2 3 3 1] [3 3] |
| 5 | 3 > 2 | larger: swap a[i] with a[gt], move gt back, do not move i | 1 | 2 | 5 | [1] [2] [1 2 3 3] [3 3 3] |
| 6 | 1 < 2 | smaller: swap a[i] with a[lt], move lt and i on | 2 | 3 | 5 | [1 1] [2] [2 3 3] [3 3 3] |
| 7 | 2 = 2 | equal: leave it in the middle, move i on | 2 | 4 | 5 | [1 1] [2 2] [3 3] [3 3 3] |
| 8 | 3 > 2 | larger: swap a[i] with a[gt], move gt back, do not move i | 2 | 4 | 4 | [1 1] [2 2] [3] [3 3 3 3] |
| 9 | 3 > 2 | larger: swap a[i] with a[gt], move gt back, do not move i | 2 | 4 | 3 | [1 1] [2 2] [] [3 3 3 3 3] |

**What happened?** Nine elements, nine comparisons, one per element. All three cases occur:

- **Larger** (step 1): 3 goes to the right end, and the 2 from there comes to slot 0. Nobody has looked at this 2 yet, so `i` must not move. Step 2 examines it.
- **Equal** (step 2): the 2 stays, and `i` moves on.
- **Smaller** (step 3): the 1 changes places with the first element of the equal block, so the block moves one slot to the right. The element that comes to slot `i` is a 2 that was examined before, so `i` may move on.

After the partition the array is `1 1 | 2 2 | 3 3 3 3 3`, and the 2s are finished. The two outer blocks hold one value each, so one more partition finishes each of them: 2 + 5 comparisons, 16 in total. Compare the whole sort with the earlier scheme (last element as pivot in both). `java -cp out SortTrace equal`:

| array | Lomuto, last element as pivot | three-way, last element as pivot |
| --- | --- | --- |
| 7 7 7 7 7 7 7 7 | 28 comparisons | 8 comparisons |
| 3 1 3 2 3 3 1 3 2 | 20 comparisons | 16 comparisons |
| 5 2 8 1 9 3 | 8 comparisons | 13 comparisons |

On eight equal keys Lomuto makes n(n−1)/2 = 28 comparisons and the three-way scheme makes 8, one partition. With heavy duplicates it also wins (16 against 20). On the six distinct keys it pays more (13 against 8), for two reasons. It compares the pivot with itself, one extra comparison in each of its four partitions. And it leaves the larger elements in another order, `9 8 5` and not `5 9 8`, so here the next pivot is the bad 5 and not the good 8. That is bad luck of this one array; the extra comparison per partition is the real price, about ⅔n in total on distinct keys. The lab's reference solution pays it, because then sorted, reversed, all-equal and duplicate-heavy inputs are all harmless.

**A third scheme.** **Hoare's partition** uses two indices that walk toward each other from the ends, `i` stopping at an element at least as large as the pivot and `j` at an element at most as large, and swaps the two out-of-place elements. It stops on *equal* keys too, which looks wasteful but has the effect that equal elements are split evenly between the two sides.

## 7. The three schemes measured

**The situation.** Random pivot, n = 10,000, averaged over 20 trials, plus an all-equal input and an input with only ten distinct keys. `java -cp out DemoL07`, section 3:

| scheme | comparisons | swaps | all equal |
| --- | --- | --- | --- |
| Lomuto (2-way) | 154,444 | 84,313 | 49,995,000 |
| Hoare (2-way) | 192,477 | 31,462 | 149,214 |
| Dijkstra (3-way) | 162,035 | 155,381 | 10,000 |

With 10 distinct keys and n = 10,000: Lomuto 5,039,919 comparisons, Hoare 161,916, three-way 29,870.

**What do you see?**

- On distinct keys all three are within 25% of each other, with different profiles. Hoare's scheme makes far fewer swaps (31,462 against Lomuto's 84,313, about 37%) at the price of more comparisons in this implementation.
- The three-way scheme makes more swaps (155,381). In each partition it swaps *every* element that differs from the pivot, and Lomuto swaps only the smaller ones, about half. (Both counts include swaps of a slot with itself.) It also makes one extra comparison per partition (162,035 against 154,444).
- On duplicates the picture changes completely. **All-equal input costs exactly n = 10,000 comparisons** with the three-way scheme: one partition and done, against 49,995,000 for Lomuto (n(n−1)/2 again). Hoare's scheme is not quadratic there (149,214, of the size of n lg n = 132,877) because it splits equal elements down the middle.
- With ten distinct keys the three-way scheme needs 29,870 comparisons in this one run, about 3n, against Hoare's 161,916, because after a few levels every part consists of a single key and is finished. In general, three-way quicksort with k distinct keys makes O(n log k) comparisons on average. Why: an element takes part in a partition only until its own value is chosen as the pivot, and the pivot values form a tree over the k values. The average depth of such a random tree is about 2 ln k (L09 section 3 derives it). If all k values occur equally often, and more than once, the exact average is n·(2(1 + 1/k)H(k) − 3), which is 3.44n for k = 10 and 8.81n for k = 200. (The run above was a lucky one.)

**Libraries.** Java's `Arrays.sort` for `int[]` is a dual-pivot quicksort, and its details differ between JDK releases, so they are not part of this course. The robust general technique is **introsort**: run quicksort, and if the recursion depth exceeds about 2 lg n, switch that part to heap sort (next part), which guarantees O(n log n) in the worst case at a modest constant cost.

**In short:** the pivot decides the split; a fixed rule has bad inputs, a random one does not; and equal keys need a three-way partition.

---

# Part 2 — Heap sort and selection

## 8. Heap sort: array and tree side by side

**The situation.** Quicksort avoids its worst case with probability, not with certainty. Is there a sort that guarantees n log n and uses no extra memory? **Heap sort** does. It relies on one data structure, the binary heap, which L08 studies in depth; here we need only its array layout and one operation.

**The picture.** A **max-heap** is a binary tree in which every node is at least as large as its children. It is stored in an array **level by level**: the root is `a[0]`, and the children of node i are `a[2i+1]` and `a[2i+2]`. The largest element is always `a[0]`. Our array `3 8 5 1 7 2` is the tree on the left of the diagram, which is not yet a heap (3 is smaller than its children 8 and 5); the heap after the "build" phase below is on the right:

```mermaid
flowchart LR
    subgraph start["array 3 8 5 1 7 2, not a heap"]
        direction TB
        s0["3"] --> s1["8"]
        s0 --> s2["5"]
        s1 --> s3["1"]
        s1 --> s4["7"]
        s2 --> s5["2"]
    end
    subgraph built["array 8 7 5 1 3 2, a max-heap"]
        direction TB
        b0["8"] --> b1["7"]
        b0 --> b2["5"]
        b1 --> b3["1"]
        b1 --> b4["3"]
        b2 --> b5["2"]
    end
    start --> built
```

**How to read this diagram.** In each tree the array positions 0 to 5 are filled level by level from the top: the first row of the array is the root, the next two entries are its children, and so on. In the left tree the root 3 is smaller than its children; in the right tree every parent is at least as large as its children. The arrow stands for the build phase, which the table below follows step by step.

**The repair operation.** `siftDown(i)` repairs the heap property at node i when its value may be smaller than a child: swap it with the *larger* child, repeat from there, and stop when it is at least as large as both children or has none. Each step moves one level down and costs two comparisons (child against child, then the larger child against the sinking value), or one if there is only one child.

```java
static void siftDown(int[] a, int i, int n) {          // heap occupies a[0..n)
    while (2 * i + 1 < n) {
        int c = 2 * i + 1;
        if (c + 1 < n && compare(a[c + 1], a[c]) > 0) c++;   // pick the larger child
        if (compare(a[c], a[i]) <= 0) return;                // heap order already holds
        swap(a, i, c);
        i = c;
    }
}

static void heapSort(int[] a) {
    int n = a.length;
    for (int i = n / 2 - 1; i >= 0; i--) siftDown(a, i, n);  // build the heap, bottom-up (Floyd)
    for (int end = n - 1; end > 0; end--) {                  // n - 1 times:
        swap(a, 0, end);                                     //   move the maximum behind the heap
        siftDown(a, 0, end);                                 //   and repair the shrunken heap
    }
}
```

**Do it.** `java -cp out SortTrace heap` writes the array and the tree (level by level, levels separated by `/`) after every sift:

| step | what is done | array | tree (levels) | comparisons so far |
| --- | --- | --- | --- | --- |
| start |  | 3 8 5 1 7 2 | 3 / 8 5 / 1 7 2 | 0 |
| build | sift down the value now in slot 2: it is already at least as large as its children | 3 8 5 1 7 2 | 3 / 8 5 / 1 7 2 | 1 |
| build | sift down the value now in slot 1: it is already at least as large as its children | 3 8 5 1 7 2 | 3 / 8 5 / 1 7 2 | 3 |
| build | sift down the value now in slot 0: 3 sinks below 8, 3 sinks below 7 | 8 7 5 1 3 2 | 8 / 7 5 / 1 3 2 | 7 |
| sort | swap the maximum into slot 5 (the heap is now the first 5 slots), then sift down: 2 sinks below 7, 2 sinks below 3 | 7 3 5 1 2 8 | 7 / 3 5 / 1 2 | 11 |
| sort | swap the maximum into slot 4 (the heap is now the first 4 slots), then sift down: 2 sinks below 5 | 5 3 2 1 7 8 | 5 / 3 2 / 1 | 13 |
| sort | swap the maximum into slot 3 (the heap is now the first 3 slots), then sift down: 1 sinks below 3 | 3 1 2 5 7 8 | 3 / 1 2 | 15 |
| sort | swap the maximum into slot 2 (the heap is now the first 2 slots), then sift down: nothing to do | 2 1 3 5 7 8 | 2 / 1 | 16 |
| sort | swap the maximum into slot 1 (the heap is now slot 0 alone), then sift down: nothing to do | 1 2 3 5 7 8 | 1 | 16 |

The sorted array is `1 2 3 5 7 8`; 16 comparisons were made, against the bound 2 n lg n = 31.0.

**What happened?**

- **Build phase** (first three rows). Start at the last node that has a child (slot n/2 − 1 = 2) and sift down each node, going back to slot 0. Slots 2 and 1 were already fine. Slot 0 held 3, which sank below 8 and then below 7: the heap on the right of the diagram.
- **Sort phase** (the rest). The maximum of a heap is at slot 0. Swap it with the last slot of the heap: it is now in its final place (8 in slot 5, then 7 in slot 4, …), and the heap is one slot shorter. The value that came from the end is small and sinks back down.
- The array ends sorted ascending because the maximum is placed last, then the next largest just before it, and so on.

**Cost, in two phases.** *Building* calls `siftDown` for each of the n/2 nodes that have children. A node at height h sinks at most h levels, and at most ⌈n/2^(h+1)⌉ nodes have height h. Most nodes are near the bottom, so the heights add up to less than n, and the build needs fewer than 2n comparisons: linear, not n log n (L08 section 5 counts it exactly).

*Sorting down* performs n − 1 swaps and sifts. A sift in a heap of m slots costs at most 2⌊lg m⌋ comparisons, so all sifts together cost at most 2(⌊lg 1⌋ + … + ⌊lg(n − 1)⌋) ≤ 2 lg (n − 1)!, which is below 2n lg n by about 2.9n (L06 section 11). The build adds back less than 2n. So heap sort makes **never more than 2n lg n** comparisons. (For small n "about" is not a proof, so this bound, build included, was computed for every n from 2 to 20,000.)

The repository's [heap sort section](../../../../03_Algorithms/02b_Sorting_Advanced/02_the_idea.md#code) has the same algorithm with a recursive `heapify`; its [step-by-step trace](../../../../03_Algorithms/02b_Sorting_Advanced/02_the_idea.md#visual-trace) was checked by hand and the code was tested against `Arrays.sort` (its comment `SPACE: O(1)` was corrected to mention the O(log n) recursion stack of that version).

## 9. Heap sort at scale, and what it costs

`java -cp out DemoL07`, section 4, comparisons counted:

| n | random | sorted | reverse | 2 n lg n |
| --- | --- | --- | --- | --- |
| 1,000 | 16,827 | 17,583 | 15,965 | 19,932 |
| 10,000 | 235,238 | 244,460 | 226,682 | 265,754 |
| 100,000 | 3,019,584 | 3,112,517 | 2,926,640 | 3,321,928 |

**What do you see?** Heap sort is almost indifferent to the input (sorted costs 3% to 5% more than random), like merge sort, and stays below its 2n lg n bound. It is also **expensive in comparisons**: at n = 1,000 on random input it makes 16,827 comparisons against merge sort's 8,707 (L06) and randomised quicksort's 10,981 (section 5). The reason is the two comparisons per level, and that the value sifted down from the end of the array almost always ends up near the bottom again, so the early exit rarely helps.

**Not stable.** Sorting the two records `2a 2b` by key leaves them as `2b 2a`: the heap is built unchanged (the child is not strictly larger than the parent), then the maximum `2a` is swapped to the end. It also jumps around memory (a node and its children are far apart in a big array), which makes it slow in practice relative to its comparison count; that is a known property of caches, **not measured here**. Its virtues are the guarantee and the O(1) extra array space, which is why it serves as the fallback in introsort.

## 10. Quickselect: the k-th smallest, throwing half away

**The situation.** Sometimes you do not need the whole order, only the **median**, the 90th percentile, or the k smallest. Sorting costs n lg n; can you do less? Yes, with the partitioning idea and one change: after partitioning around a pivot, the k-th smallest is in only **one** of the parts, so recurse into one side only.

```java
static int quickSelect(int[] a, int k) {                // k-th smallest (0-based), random pivot, 3-way
    int lo = 0, hi = a.length - 1;
    while (lo < hi) {
        int p = a[lo + rnd.nextInt(hi - lo + 1)];
        int lt = lo, i = lo, gt = hi;
        while (i <= gt) {                               // three-way partition, as in section 6
            int c = compare(a[i], p);
            if (c < 0) swap(a, lt++, i++); else if (c > 0) swap(a, i, gt--); else i++;
        }
        if (k < lt) hi = lt - 1;                        // the answer is among the smaller elements
        else if (k > gt) lo = gt + 1;                   // the answer is among the larger elements
        else return p;                                  // k falls in the block equal to the pivot
    }
    return a[k];
}
```

**Do it.** Find the element of rank k = 4 (0-based, the fifth smallest) in `8 3 9 1 6 4 7 2 5`. To make the example repeatable the pivots are fixed as 7, 3 and 5, as a random choice might. The part that is thrown away is marked ~~like this~~. `java -cp out SortTrace select`:

| round | range kept (slots) | pivot | array after the three-way partition | where is k? |
| --- | --- | --- | --- | --- |
| 1 | 0 to 8 | 7 | 5 3 2 1 6 4 ~~7~~ ~~9~~ ~~8~~ | k = 4 < 6: in the smaller part, keep slots 0 to 5 |
| 2 | 0 to 5 | 3 | ~~1~~ ~~2~~ ~~3~~ 6 4 5 ~~7~~ ~~9~~ ~~8~~ | k = 4 > 2: in the larger part, keep slots 3 to 5 |
| 3 | 3 to 5 | 5 | ~~1~~ ~~2~~ ~~3~~ ~~4~~ 5 ~~6~~ ~~7~~ ~~9~~ ~~8~~ | k = 4 lies in the block equal to the pivot (slots 4 to 4): the answer is 5 |

The answer is 5, and the sorted array indeed has 5 at slot 4.

**What happened?** Round 1 partitioned all nine elements and threw away the pivot block and the larger part (7, 9, 8). Round 2 worked on six, round 3 on three. Each round asks one question: on which side of the pivot's block is rank k? The work is one chain of partitions on ever smaller parts (9 + 6 + 3 comparisons here) and not a tree in which every level costs n.

```mermaid
flowchart TD
    A["Part a[lo..hi], looking for rank k"] --> B["Pick a random pivot p and partition three ways"]
    B --> C{"Where is k?"}
    C -->|"k is below the equal block"| D["Continue with the smaller part only"]
    C -->|"k is above the equal block"| E["Continue with the larger part only"]
    C -->|"k is inside the equal block"| F["Done: the answer is p"]
    D --> A
    E --> A
```

**How to read this diagram.** Start at the top box: the algorithm always holds a range that contains the answer. It partitions, then asks one question. Two of the three exits shrink the range and return to the top; the third ends the search. Unlike quicksort, only one branch is followed.

**Expected cost: at most 8n comparisons.** Let T(n) be the largest expected number of comparisons over all inputs of size *at most* n and all ranks k. ("At most" makes T a growing function, which step 3 uses.)

1. A partition costs at most n comparisons.
2. With probability at least ½ the pivot has rank in the middle half of the part (between n/4 and 3n/4), and then the part we continue with has at most 3n/4 elements; otherwise it has at most n − 1.
3. So T(n) ≤ n + ½·T(3n/4) + ½·T(n − 1).
4. Suppose T(m) ≤ 8m for all smaller m. Then T(n) ≤ n + ½·8·(3n/4) + ½·8n = n + 3n + 4n = 8n, so T(n) ≤ 8n by induction (and T(1) = 0).

The expected cost is **linear, with no bad inputs**, because the randomness is in the algorithm. A sharper analysis gives 2(1 + ln 2)n ≈ 3.39n for the median and about 2n for the minimum or maximum (stated without proof). The worst case is still quadratic, with negligible probability.

**Measured.** `java -cp out DemoL07`, section 5, the median of n = 10,000 on 200 random permutations:

| method | average comparisons | per n | worst of 200 trials |
| --- | --- | --- | --- |
| quickselect | 33,258 | 3.33 | 63,878 (6.39 n) |
| median of medians (next section) | 81,084 | 8.11 | 84,012 (8.40 n) |
| sorting instead (random-pivot quicksort, one run) | 157,390 | 15.74 | not applicable |
| formula for the median, 2(1 + ln 2) n | 3.39 n | | |
| quickselect on **sorted** input, one run | 31,290 | 3.13 | not applicable |

The measured 3.33n matches the sharper formula (3.39n); the proven bound 8n is loose, as bounds by induction tend to be. Finding the median this way costs about a fifth of sorting. Sorted input is not special, because the pivot is random. The single worst of 200 trials, 6.39n, is a reminder that this is expected, not guaranteed, cost.

## 11. Median of medians: making it worst-case linear

**The situation.** The only way quickselect goes quadratic is by choosing a pivot at one extreme again and again. The *deterministic* fix is to choose a pivot that is guaranteed to be near the middle, without sorting.

**The recipe.**

1. Split the part into groups of 5 elements and find the median of each group (constant time per group, by sorting 5 elements).
2. Take the **median of those n/5 medians**, found by calling the selection algorithm recursively on the n/5 medians.
3. Use it as the pivot.

**Why the pivot is good.** At least half of the n/5 group medians are ≤ the pivot, and each of those groups has three elements ≤ its median, so at least 3·(n/10) = 3n/10 elements are ≤ the pivot (up to rounding); symmetrically at least 3n/10 are ≥ it. So each side has at most about 7n/10 elements.

**The cost.** T(n) ≤ T(n/5) + T(7n/10 + O(1)) + O(n): the recursive pivot search, the single recursion into one side, and the grouping and partition work. Because 1/5 + 7/10 = 9/10 < 1, the sizes of all recursive calls add up to less than n, which solves to T(n) = O(n). Check it: if the grouping and partition cost c·n and T(m) ≤ 10c·m for smaller m, then T(n) ≤ 2cn + 7cn + cn = 10cn (rounding left out). **Why groups of 5?** With groups of 3 the same argument leaves up to 2n/3 elements, and 1/3 + 2/3 = 1: the sizes no longer shrink, and the argument gives only O(n log n).

**Measured.** The demo includes an implementation (groups of 5, insertion sort inside a group, three-way partition around the pivot): 8.1n comparisons on average and at most 8.4n, a narrow range, against quickselect's 3.3n on average (table in section 10): the guarantee costs about 2.4 times as many comparisons on average. That is why practical selection uses quickselect and keeps median of medians as the theoretical guarantee (hybrids that fall back to it when quickselect misbehaves exist).

---

🔬 **Section Challenge — Duplicates, heaps and selection**

**Challenge 9 (Debug):** A library sort uses Lomuto partitioning with a random pivot and passes every test on arrays of random distinct integers. In production it sorts a column of country codes (200 distinct values among 5 million rows) and takes minutes. Diagnose and fix.

<details><summary>Answer</summary>

With 200 distinct values each value occurs about 25,000 times. Lomuto's scheme sends every element equal to the pivot to the right, so once a part consists only of copies of one value (after a few levels), partitioning peels off a single element at a time: a part of m equal elements costs m(m−1)/2 comparisons. For 25,000 equal elements that is about 3·10⁸ per value, 200 values, so on the order of 6·10¹⁰ comparisons: minutes. (The ten-distinct-key row of section 7, 5,039,919 for Lomuto against 29,870 for the three-way scheme, is the same effect on a small scale.) The fix is a **three-way partition** (or Hoare's scheme, which splits equal keys evenly): a part of equal keys is then finished by one pass, so the total is O(n log k) with k = 200 distinct values: about 8.8 comparisons per row (the formula of section 7), around 4·10⁷ in total, more than a thousand times fewer.

</details>

**Challenge 10 (Reasoning):** Why is heap sort not stable, and why does making it stable by comparing (key, original position) pairs defeat the point of choosing it?

<details><summary>Answer</summary>

`siftDown` and the final swaps move an element across the array without regard to equal keys: with the two records `2a 2b`, the heap is built unchanged (the child is not strictly larger than the parent), then the maximum `2a` is swapped with the last element, giving `2b 2a`. Equal keys leave in reversed order. Breaking ties on the original position makes all keys distinct, so the order of equal keys is correct, but it needs an extra integer per record (heap sort's advantage was O(1) extra space, so now it uses O(n)) and a comparison that is somewhat more expensive. If stability is required and memory allows, merge sort does it directly and with half the comparisons.

</details>

**Challenge 11 (Calculation):** To find the median of n = 10,000 elements, quickselect makes about 3.4n comparisons on average and median of medians about 8.1n, but quickselect has a quadratic worst case. How many comparisons does the code of section 10 make at n = 10,000 and k = 5,000 if every pivot happens to be the minimum of its part, and how many would a full sort by randomised quicksort make on average (use the exact formula)?

<details><summary>Answer</summary>

Each partition removes one element, the minimum, and compares every element of its part once: 10,000 + 9,999 + … The smallest 5,000 elements go one by one, and then the minimum of the remaining 5,000 is the answer. The sum is 10,000 + 9,999 + … + 5,000 = **37,507,500** (5,001 terms with the mean 7,500). A full randomised quicksort makes 2(n+1)H(n) − 4n = **155,772** comparisons on average (section 5). So an unlucky quickselect costs about 240 times as much as sorting everything, while the expected one (33,000) costs about a fifth of it. With random pivots this bad luck practically never happens. With a fixed pivot rule, one sorted array is enough.

</details>

---

# Part 3 — Beating the lower bound: counting sort and radix sort

## 12. Why there is no contradiction

**The situation.** L06 proved that a comparison sort needs at least ⌈lg n!⌉ ≈ n lg n − 1.44n comparisons in the worst case, and lg n! on average: about 18.5 million for n = 1,000,000. Now we sort 1,000,000 integers with about 3 million operations. Which of the two is wrong?

**Neither.** The proof had one premise: the algorithm learns about the keys *only by comparing them*, and a comparison has two outcomes, so the decision tree is binary. The algorithms of this part never compare two keys. They use a key **as an array index**, an operation with as many outcomes as the array has cells, so the tree is no longer binary and the bound 2ʰ ≥ n! no longer applies. The price is that the keys must have a known, bounded structure.

## 13. Counting sort, one key at a time

**The situation.** Sort the eight numbers `170 45 75 90 802 24 2 66` by their **units digit** only (digits 0 to 9), keeping equal digits in their input order. We never compare two numbers.

**The idea in three passes.**

1. **Count.** For each digit v, count how many keys have that digit.
2. **Prefix sums.** Turn the counts into starting positions: `count[v]` becomes the number of keys with a smaller digit, which is the index of the first output slot for digit v.
3. **Place.** Go through the keys in input order; write each key into the next free slot of its digit and advance that slot counter. Reading in input order keeps equal digits in input order, so the sort is **stable**.

**Do it.** `java -cp out SortTrace countstep`. First the counts and the starting slots:

| digit v | how many keys have digit v | count[v] after the prefix sums = first output slot of digit v |
| --- | --- | --- |
| 0 | 2 | 0 |
| 1 | 0 | 2 |
| 2 | 2 | 2 |
| 3 | 0 | 4 |
| 4 | 1 | 4 |
| 5 | 2 | 5 |
| 6 | 1 | 7 |
| 7 | 0 | 8 |
| 8 | 0 | 8 |
| 9 | 0 | 8 |

Then the placement, key by key:

| step | key (input order) | digit | slot = count[digit] (then count[digit] grows by 1) | output so far (_ = empty slot) |
| --- | --- | --- | --- | --- |
| 1 | 170 | 0 | 0 | 170 _ _ _ _ _ _ _ |
| 2 | 45 | 5 | 5 | 170 _ _ _ _ 45 _ _ |
| 3 | 75 | 5 | 6 | 170 _ _ _ _ 45 75 _ |
| 4 | 90 | 0 | 1 | 170 90 _ _ _ 45 75 _ |
| 5 | 802 | 2 | 2 | 170 90 802 _ _ 45 75 _ |
| 6 | 24 | 4 | 4 | 170 90 802 _ 24 45 75 _ |
| 7 | 2 | 2 | 3 | 170 90 802 2 24 45 75 _ |
| 8 | 66 | 6 | 7 | 170 90 802 2 24 45 75 66 |

**What happened?** 170 and 90 both have digit 0 and keep their input order (170, then 90): slots 0 and 1. 802 and 2 have digit 2 and keep theirs. 45 and 75 have digit 5: slots 5 and 6. Nothing was compared; each key went straight to its slot using only its digit.

```java
static int[] countingSort(int[] a, int k) {          // keys in 0..k-1
    int[] count = new int[k + 1], out = new int[a.length];
    for (int x : a) count[x + 1]++;                  // histogram, shifted by one
    for (int v = 0; v < k; v++) count[v + 1] += count[v];   // count[v] = first slot of key v
    for (int x : a) out[count[x]++] = x;             // place in input order: stable
    return out;
}
```

**Cost.** The three loops run n, k and n times: **O(n + k) time and O(n + k) space**, with zero key comparisons. The demo counts array writes. The last loop makes two per key (the output slot and the counter), so the total is 3n + k. For n = 1,000,000 keys in 0..999 (`java -cp out DemoL07`, section 6):

| quantity | value |
| --- | --- |
| counting sort, array operations | 3,001,000 (= 3n + k) |
| correct output | true |
| worst case of every comparison sort for n = 1,000,000: at least ⌈lg n!⌉ comparisons | 18,488,885 |

That is 3 array operations per element. Any comparison sort needs 18.5 comparisons per element in the worst case. (An array operation and a comparison are not the same unit, but both are cheap steps.) The catch is k: counting sort is sensible only when the key range is not much larger than n. For arbitrary 31-bit keys the count array would need 2³¹ = 2,147,483,648 entries. The repository's [counting-sort section](../../../../03_Algorithms/02b_Sorting_Advanced/03_non_comparison_sorting_algorithms.md#counting-sort) shows the same method with a worked example (its code was compiled and tested against `Arrays.sort`, including negative numbers).

## 14. LSD radix sort: digit by digit, and which passes must be stable

**The situation.** Keys with many digits are too wide for one counting sort. Sort them one **digit** at a time, from the **least** significant digit to the most (LSD), with a stable counting sort for each pass.

**Do it.** The keys of section 13, all keys written after each pass. `java -cp out SortTrace radix`, first table:

| after | digits used so far | all keys |
| --- | --- | --- |
| start | none | 170 45 75 90 802 24 2 66 |
| units pass | units | 170 90 802 2 24 45 75 66 |
| tens pass | units and tens | 802 2 24 45 66 170 75 90 |
| hundreds pass | units, tens and hundreds | 2 24 45 66 75 90 170 802 |

```mermaid
flowchart LR
    A["170 45 75 90 802 24 2 66"] -->|"stable sort by units digit"| B["170 90 802 2 24 45 75 66"]
    B -->|"stable sort by tens digit"| C["802 2 24 45 66 170 75 90"]
    C -->|"stable sort by hundreds digit"| D["2 24 45 66 75 90 170 802"]
```

**How to read this diagram.** Each arrow is one pass of counting sort on one digit, applied to the output of the previous pass. After the first arrow the numbers are ordered by their last digit only; after the second, by their last two digits; after the third, completely. The second pass puts `802` before `170` even though 802 is the larger number: after that pass only the tens digit and below are meaningful, and **the last pass decides**, which is why the digits must be processed from the least significant end.

**What happens if a pass is not stable?** Repeat the experiment with a counting sort that places equal digits in *reverse* input order (second table of the same command):

| after | digits used so far | all keys |
| --- | --- | --- |
| start | none | 170 45 75 90 802 24 2 66 |
| units pass | units | 90 170 2 802 24 75 45 66 |
| tens pass | units and tens | 802 2 24 45 66 75 170 90 |
| hundreds pass | units, tens and hundreds | 90 75 66 45 24 2 170 802 |

The program prints `sorted: false`. **Where does it go wrong?** Look at the last pass. Before it, the six keys with hundreds digit 0 stand in the right order: 2, 24, 45, 66, 75, 90. They all have the same hundreds digit, so this pass should leave their order alone. The unstable pass turns it round.

**Predict:** what if only the *first* pass is unstable and the other two are stable? Third table of the same command:

| after | digits used so far | all keys |
| --- | --- | --- |
| start | none | 170 45 75 90 802 24 2 66 |
| units pass | units | 90 170 2 802 24 75 45 66 |
| tens pass | units and tens | 2 802 24 45 66 170 75 90 |
| hundreds pass | units, tens and hundreds | 2 24 45 66 75 90 170 802 |

This time the program prints `sorted: true`. The units pass put 90 before 170, but it had no earlier work to protect. The proof below shows why that is no accident.

**The smallest example.** Sort `22 12 21 11` (`java -cp out SortTrace twodigit`). After the stable units pass the order is `21 11 22 12`. The tens pass:

| tens pass | keys before | keys after | correct? |
| --- | --- | --- | --- |
| stable | 21 11 22 12 (after the stable units pass of 22 12 21 11) | 11 12 21 22 | yes |
| not stable | 21 11 22 12 (after the stable units pass of 22 12 21 11) | 12 11 22 21 | no |

**Why it works: the proof.** *Claim: after pass t the keys are sorted by their last t digits.* By induction on t.

1. After pass 1 the keys are sorted by their last digit. That is what one pass does, stable or not.
2. Assume the claim for t, and look at two keys after pass t + 1. If their digits at place t + 1 differ, the pass has put them in the right order.
3. If these digits are equal, the keys must be ordered by their last t digits. By the assumption they were in this order before the pass, and a **stable** pass does not change the order of keys with equal digits. ∎

Stability is used only in step 3, so every pass *after the first* needs it. (If records with completely equal keys must also keep their order, then the first pass has to be stable too. In practice all passes use the same stable counting sort.) The sequence of passes is exactly "sort by the least significant key first", the multi-key technique of L06 section 8.

## 15. Choosing the radix

**The situation.** Treat each key as b bits and process r bits per pass: each pass is a counting sort with k = 2ʳ possible digit values (this number is called the **radix**), and there are d = ⌈b/r⌉ passes. One pass costs about 3n + 2ʳ operations, so the total is **d(3n + 2ʳ)**. A large r means few passes but a big count array; a small r means a tiny array and many passes. The demo counts operations for n = 1,000,000 random 31-bit keys (`java -cp out DemoL07`, section 6):

| bits per pass (radix) | passes | array operations | correct |
| --- | --- | --- | --- |
| 1 (radix 2) | 31 | 93,000,062 | true |
| 4 (radix 16) | 8 | 24,000,128 | true |
| 8 (radix 256) | 4 | 12,001,024 | true |
| 11 (radix 2048) | 3 | 9,006,144 | true |
| 16 (radix 65536) | 2 | 6,131,072 | true |

Counting sort directly on 31-bit keys would need a count array of 2³¹ = 2,147,483,648 entries.

**What happened?** The best row is r = 16 with two passes (6.1 million operations, about 6 per element, against the comparison floor of 18.5 per element). **How to find it:** for each number of passes take the smallest r that is enough, and keep the count array not much larger than the data (2ʳ at most about n). Two passes over 31 bits need r ≥ 16. A larger r saves no pass and only makes the count array bigger: r = 20 costs 2·(3·10⁶ + 2²⁰) = 8,097,152. One pass would need r = 31, with more than two thousand million counters. In symbols, with r ≈ lg n radix sort costs O(n · ⌈b / lg n⌉) for b-bit keys: **linear in n when b is a constant**.

The repository's [radix sort section](../../../../03_Algorithms/02b_Sorting_Advanced/03_non_comparison_sorting_algorithms.md#radix-sort) shows the decimal version; its code, as originally written, failed on negative numbers (a negative digit indexes the count array out of bounds, found by testing and now stated there), so negative keys need a shift by the minimum or separate handling of the sign.

**Neither algorithm is a universal replacement.** They need keys with a known, bounded structure (small integers, fixed-width integers, fixed-length strings); they use O(n + 2ʳ) auxiliary memory; they cannot sort by an arbitrary comparator; and their advantage over n lg n shrinks as the keys get wider (b/lg n passes against lg n levels of comparison sorting). They are the right tool for a million 32-bit identifiers, or ages, or postcodes, and the wrong one for sorting records by a caller-supplied `Comparator`.

---

🔬 **Section Challenge — Radix and choosing a sort**

**Challenge 12 (Calculation):** You must sort n = 2¹⁶ = 65,536 keys of 32 bits with LSD radix sort. Compare r = 8, r = 16 and r = 32 using the cost d(3n + 2ʳ), and say which you would choose.

<details><summary>Answer</summary>

For r = 8: d = 4 passes, each 3·65,536 + 256 = 196,864, total **787,456**. For r = 16: d = 2 passes, each 3·65,536 + 65,536 = 262,144, total **524,288**. For r = 32: d = 1 pass, but the count array has 2³² = 4,294,967,296 entries, so the cost is about 3n + 2³² ≈ 4.3 billion, absurd. So r = 16 wins on operations: its count array is as large as the input (2ʳ = n) and it needs only two passes. In practice r = 8 can still be the faster choice, because a count array of 256 entries fits into the fastest cache and one of 65,536 entries may not. That is outside this counting model and **not measured here**.

</details>

**Challenge 13 (Design):** Choose a sorting method for each case and justify it from constraints: (a) 20 million ages in years (0 to 120); (b) 5 million employee records that must be ordered by department while keeping the earlier alphabetical order within each department; (c) a hard real-time system where a sort must never exceed 3n lg n comparisons and no extra array may be allocated; (d) the median response time of a million requests.

<details><summary>Answer</summary>

(a) **Counting sort**: k = 121 is tiny against n = 2·10⁷, so it takes about 3n operations and 121 counters. (b) **Merge sort** (or any stable sort): the earlier order within a department must survive, which is exactly stability; a stable radix or counting sort on the department code would also work if the departments are small integers. (c) **Heap sort**: it guarantees at most 2n lg n comparisons (section 8) and uses O(1) extra array space; randomised quicksort has no hard guarantee and merge sort needs an auxiliary array. (d) **Quickselect** for rank n/2: expected about 3.4n comparisons and no need to sort; if even the expected-case randomness is unacceptable, median of medians guarantees linear cost (about 8n in the measurement of section 10).

</details>

---

## 16. Choosing a sort

```mermaid
flowchart TD
    Q0{"Need the full sorted order?"}
    Q0 -->|"no, only the k-th smallest"| SEL["Quickselect"]
    Q0 -->|"yes"| Q1{"Keys are small integers or fixed-width, no comparator needed?"}
    Q1 -->|"yes, range about n or less"| CS["Counting sort"]
    Q1 -->|"yes, wide keys"| RS["LSD radix sort, about lg n bits per pass"]
    Q1 -->|"no"| Q2{"Must equal keys keep their order, or is it a linked list?"}
    Q2 -->|"yes"| MS["Merge sort"]
    Q2 -->|"no"| Q3{"Need a hard worst-case guarantee with no extra memory?"}
    Q3 -->|"yes"| HS["Heap sort, or introsort"]
    Q3 -->|"no"| QS["Randomised quicksort with 3-way partition"]
```

**How to read this diagram.** Start at the top and answer the questions about your data and requirements; each leaf names the sort to use. The first question asks whether you need the whole order at all; the second separates algorithms that exploit the keys from those that only compare them. The next two separate the comparison sorts by what you need: stability or sequential access points to merge sort, a hard guarantee in constant extra space to heap sort, and otherwise the fast in-memory default is quicksort. **No single algorithm wins on every axis**: the choice is made by constraints (order of equal keys, worst-case guarantee, memory, key structure).

## 17. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Quicksort is fast in tests, quadratic in production | Fixed pivot: the first or last element on sorted or reversed data, or the median of three on data built against it | Count comparisons on sorted, reversed and all-equal inputs, not only on random ones | Random pivot; three-way partition; introsort fallback |
| Quadratic time on a column with few distinct values | Lomuto's partition sends all equal keys to one side | Count comparisons on an input with 10 distinct keys | Three-way (or Hoare) partition |
| `StackOverflowError` on large sorted input | Recursion depth n with a bad pivot rule | Print the maximum depth | Recurse into the smaller part and loop on the larger; random pivot |
| Radix sort returns garbage for negative numbers | A negative digit indexes the count array out of bounds, or the sign bit sorts last | Test with negative keys and `Integer.MIN_VALUE` | Shift keys by the minimum, or flip the sign bit before the top pass |
| Radix sort output is wrong in the low digits | An unstable pass after the first one (for example, a counting sort that places equal digits in reverse order, section 14) | Sort `21 11 22 12`-style inputs with ties in the low digit | Place elements in input order (or scan backwards with decrementing counters) |
| Quickselect answer is right but the lab's comparison count is too high | Two `compare` calls per element, or recursing into both sides | Count compare calls per partition: it should be the part's size | Call `compare` once per element and keep the result; continue in one side |
| Heap sort result unstable, someone relies on order of ties | Heap sort is not stable | Carry original positions in test records | Use merge sort, or sort (key, position) pairs |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A random pivot makes quicksort safe on every input." | Only if the keys are different. On equal keys the partition of section 1 (Lomuto's) is quadratic whatever the pivot is. Equal keys need the three-way partition. |
| "The median of three solves the problem of bad pivots." | It repairs sorted input. Other inputs still fool it, because the rule is fixed. |
| "2n ln n tells you the count." | It is the leading term and 18% too high at n = 10,000. The exact formula is 2(n + 1)H(n) − 4n. |
| "A heap is a sorted array." | Only parents and children are ordered. `8 7 5 1 3 2` is a max-heap and not sorted. |
| "Quickselect halves the array in each round." | The pivot is random, so the sizes are too. On average they shrink fast enough for a linear total. |
| "Radix sort breaks L06's theorem." | The theorem is about algorithms that only compare. Radix sort never compares two keys. |
| "Every radix pass must be stable, or the numbers come out wrong." | The first pass has no earlier work to protect. All passes after it must be stable. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Pivot** | the element around which a part of the array is divided |
| **Partition** | rearrange a part so that the smaller elements stand left of the pivot and the others right of it |
| **Three-way partition** | the same with a third block in the middle for all keys equal to the pivot |
| **Randomised algorithm** | an algorithm that makes random choices; its expected cost is an average over these choices, not over inputs |
| **Rank** | the position of an element in the sorted order, here counted from 0 |
| **Quickselect** | partition, then continue only on the side that contains the wanted rank |
| **Median of medians** | a pivot rule that guarantees a constant fraction of the elements on each side |
| **Max-heap** | a tree stored level by level in an array, in which no child is larger than its parent |
| **Sift down** | let a value sink below its larger child until the heap order holds |
| **Counting sort** | count the keys, compute the first slot of each value, place the keys |
| **LSD radix sort** | a stable counting sort for each digit, the least significant digit first |
| **Introsort** | quicksort that switches to heap sort when the recursion gets too deep |

## 18. The lecture on one page

- **Quicksort** partitions around a pivot and recurses on both sides, in place; one partition of m elements costs m − 1 comparisons. With the last element as pivot it makes exactly n(n−1)/2 comparisons on sorted, reversed or all-equal input (21 for n = 7; 499,500 for n = 1,000).
- **Random pivots** remove the bad inputs. A pair zᵢ, zⱼ is compared with probability 2/(j − i + 1) (checked for n = 3 and n = 4), so the expected number of comparisons is 2(n+1)H(n) − 4n ≈ 2n ln n ≈ 1.39 n lg n (155,772 measured at n = 10,000).
- **Duplicates** make Lomuto's partition quadratic; **three-way partitioning** finishes a block of equal keys in one pass (all-equal input costs n comparisons) and is the scheme the lab asks for.
- **Heap sort** never makes more than 2n lg n comparisons and works in place (build the heap in O(n), then n − 1 sifts). It is not stable, and it makes more comparisons than quicksort or merge sort.
- **Quickselect** finds the k-th smallest in expected O(n) (proved ≤ 8n, measured 3.3n for the median) by following one side only; **median of medians** makes it worst-case linear (about 8n measured).
- **Counting sort** (O(n + k)) and **LSD radix sort** (O(d(n + 2ʳ))) beat n lg n by using keys as indices, not comparisons. Every radix pass after the first must be stable, because it has to protect the order that the earlier passes made. Take the smallest digit width for the number of passes, with 2ʳ at most about n.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in brackets.

1. Partition `4 7 2 6 3` around its last element with the scheme of section 1. Write the array after every swap. (1)
2. Why does a sorted array cost n(n−1)/2 with the last element as pivot, and what exactly does a random pivot change? (2, 3)
3. List the pivot choices for three different keys and compute the expected number of comparisons. (4)
4. Partition `2 2 1 2 3 2` three ways around 2. How many comparisons, and which parts must still be sorted? (6)
5. Which passes of radix sort must be stable, and where does the proof use it? (14)
6. You may not allocate a second array. Name one advantage of heap sort over randomised quicksort, and one the other way round. (5, 8, 9)

<details><summary>Answers with reasons</summary>

1. The pivot is 3. 4 < 3? no. 7 < 3? no. 2 < 3? yes, swap slots 0 and 2: `2 7 4 6 3`. 6 < 3? no. Last, swap the pivot into slot 1: `2 3 4 6 7`. Four comparisons for five elements.
2. The last element of a sorted part is its maximum, so each partition of m elements costs m − 1 comparisons and removes only the pivot. A random pivot does not change the input, and bad pivots are still possible. But no input makes them likely any more.
3. Smallest or largest first: 2 + 1 = 3 comparisons. Middle one first: 2. Expected (3 + 2 + 3)/3 = 8/3.
4. The result is `1 | 2 2 2 2 | 3` after 6 comparisons, one per element. Nothing is left to do, because both outer parts have one element.
5. All passes after the first. If two keys have the same digit in this pass, only their order from the earlier passes is right, and the pass must not change it (step 3 of the proof).
6. Heap sort has a guarantee: never more than 2n lg n comparisons. Quicksort makes fewer comparisons on average: 10,981 against 16,827 at n = 1,000 on random input.

</details>

If all six are right, do [Lab 3](../labs/LAB3_Sorting_And_Selection.md).

**Next:** [L08](L08_Priority_Queues_Binary_Heaps_And_Decrease_Key.md) builds the binary heap properly (insert, delete-min, decrease-key) and compares it with other priority queues; heap sort is its simplest application.

## Reading

- algs4 §2.3 *Quicksort* and §2.5 *Sorting Applications* (read before Lab 3).
- ODS Ch 11 *Sorting Algorithms* (read before Sheet 3).

Section numbers and chapter titles come from the syllabus, which checked them against each book's own table of contents; the explanations in this lecture are this course's own, not the books'. The repository sections linked above were verified for this lecture: their Java code was compiled with JDK 8 and tested against `Arrays.sort`, and corrections were made where claims were wrong (listed in the lab page's note on sources).
