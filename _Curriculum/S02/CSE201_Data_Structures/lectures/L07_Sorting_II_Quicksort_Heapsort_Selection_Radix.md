> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 7 · Previous: [L06 Sorting I](L06_Sorting_I_Merge_Sort_And_The_Lower_Bound.md) · Lab: [Lab 3](../labs/LAB3_Sorting_And_Selection.md) · Exercises: [Sheet 3](../exercises/SHEET3_Sorting.md)

# L07 — Sorting II: Quicksort, Heap Sort, Selection and Radix Sort

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) write a partition routine and state its loop invariant; (2) show with counted comparisons that quicksort with a fixed pivot rule takes n(n−1)/2 comparisons on sorted input, and explain why randomising the pivot removes the bad inputs; (3) derive the expected number of comparisons of randomised quicksort, 2(n+1)H(n) − 4n ≈ 2n ln n, and compare it with measurement; (4) explain why duplicates ruin two-way partitioning and how three-way partitioning fixes it; (5) write heap sort and count its comparisons; (6) select the k-th smallest element in expected linear time and describe how median of medians makes it worst-case linear; (7) write counting sort and LSD radix sort, say why they are not bound by L06's lower bound, and choose the radix. |
| **Prerequisites** | L06 (comparison counting, merge sort, stability, the lower bound); L01 (recurrences, expectation by indicator variables); B1-DISC (harmonic numbers, probability basics) |
| **Reading** | algs4 §2.3 *Quicksort* and §2.5 *Sorting Applications*; ODS Ch 11 *Sorting Algorithms* |
| **Time** | 2 hours lecture, 4 hours reading and lab |
| **Verified on** | Every output below was produced on Windows 11, JDK 1.8.0_211 (`javac`/`java` from Git Bash), Python 3.13, by [`DemoL07.java`](../labs/lab3/DemoL07.java) (`cd labs/lab3 && javac DemoL07.java && java DemoL07`). The demo is deterministic (fixed seeds) and measures counted comparisons or counted array operations, never time. |

---

## 1. Quicksort: partition around a pivot

Merge sort does its hard work *after* the recursive calls (merging). Quicksort inverts this: it does the hard work *before* the calls, so that afterwards no merging is needed. Choose one element, the **pivot**; rearrange the array so that everything smaller than the pivot is to its left and everything larger to its right (this step is called **partitioning**); then the pivot is already in its final position, and the two sides can be sorted independently by recursion. There is nothing left to combine, so the sort happens **in place**, with no auxiliary array.

Everything depends on the partition routine, so write it with its invariant. **Lomuto's scheme** takes the last element as the pivot and scans left to right:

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

The invariant, at the top of every iteration of the loop, is: *`a[lo..i]` contains only elements smaller than `p`; `a[i+1..j−1]` contains only elements at least as large as `p`; `a[j..hi−1]` has not been examined yet; and `a[hi]` is `p`.* At the start `i = lo − 1` and `j = lo`, so the first two regions are empty. In an iteration, if `a[j] < p` the swap moves it to position `i + 1`, which holds the first element of the middle region (or `a[j]` itself if the middle region is empty), and moves that middle element to position `j`, where it stays in the middle region; otherwise the middle region simply grows by one. When the loop ends nothing is unexamined, and swapping `p` into position `i + 1` leaves the smaller elements to its left and the larger-or-equal ones to its right. One partition of m elements makes exactly **m − 1 comparisons**, one per non-pivot element. The same invariant is written out in the repository's [partition-invariant proof](../../../../03_Algorithms/02b_Sorting_Advanced/01_university_proof_corner.md#correctness-quicksort-partition-invariant), and the [visual trace](../../../../03_Algorithms/02a_Sorting_Fundamentals/04_quick_sort.md#visual-trace) there shows the pointers moving on `5 2 8 1 9 3`; read it next to the code above.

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

**How to read this diagram.** The top row is the array in the middle of a partition, split into four regions from left to right; the invariant is the statement of what each region contains. The arrow leads to the final state, where the pivot sits between the small and the large part. The thing to notice is the third region: it shrinks by one element per comparison, so the work of a partition is exactly the length of the part being partitioned, and **the pivot's final position is decided by how many elements are smaller, not by where it started**.

After partitioning, the pivot never moves again, and the remaining problem is two independent smaller sorts. Whether those two are about the same size or wildly different decides everything, which is what the next section measures.

## 2. The worst case, measured

If the pivot is the smallest or the largest element, one side is empty and the other has m − 1 elements. If this happens at every level, the cost obeys

T(n) = T(n − 1) + (n − 1),  T(1) = 0,

so T(n) = (n − 1) + (n − 2) + … + 1 = n(n − 1)/2, and the recursion is n levels deep. With the last element as pivot, a **sorted** array produces exactly this: the pivot is the maximum, the partition moves nothing, and the right part is empty. A reversed array makes the last element the minimum, with the same result. So does an array in which all elements are equal, for a reason Section 4 explains. Run the demo (comparisons counted; the last column is the formula):

```text
== 1. quicksort with the last element as pivot ==
      n   random input         sorted        reverse      all equal
    500          4,891        124,750        124,750        124,750   n(n-1)/2 = 124,750
  1,000          9,778        499,500        499,500        499,500   n(n-1)/2 = 499,500
  2,000         24,946      1,999,000      1,999,000      1,999,000   n(n-1)/2 = 1,999,000
```

Three observations. The three bad inputs cost **exactly** n(n−1)/2, matching the derivation; doubling n multiplies the cost by four. The random input costs 20 to 80 times less. And the bad inputs are not exotic: sorted data, data already sorted by an earlier step, and data with many equal keys are the common case in practice. A quicksort that is fast on random test data and quadratic on real data is a classic production bug; the repository's [sorting pitfalls page](../../../../03_Algorithms/02a_Sorting_Fundamentals/04_quick_sort.md#when-sorting-breaks) lists it next to the others (its text was corrected during this course's verification, because it originally cited an unverifiable incident).

There is a second cost: the **recursion depth** is n on these inputs, which overflows the call stack for large n. The standard repair is to recurse into the *smaller* part and loop on the larger, which bounds the depth by lg n whatever the pivots are; the time bound is unaffected.

Choosing the pivot "cleverly" (median of the first, middle and last elements) helps on sorted input but not in general: for any *fixed, deterministic* rule there is an input on which every pivot is an extreme. The way out is not a cleverer rule but randomness.

## 3. Randomised pivot: the expected number of comparisons

Pick the pivot **uniformly at random** from the part being sorted (swap it to the end, then partition as before). Now no input is bad: whatever the array looks like, each choice of pivot is equally likely to be any rank. The running time is a random variable, and what we compute is its expectation. The derivation is one of the most beautiful in the course because it never writes down a recurrence.

Let z₁ < z₂ < … < zₙ be the elements in sorted order (assume distinct keys). The algorithm's cost is the number of comparisons, and each comparison is between a pivot and another element of its part, so **every pair is compared at most once**: once one of the two is the pivot, they are separated or one is placed. Let Xᵢⱼ = 1 if zᵢ and zⱼ are ever compared, so the cost is the sum of the Xᵢⱼ over all pairs i < j, and by linearity of expectation E[cost] = Σᵢ<ⱼ Pr[zᵢ and zⱼ are compared].

When are zᵢ and zⱼ compared? Consider the set S = {zᵢ, zᵢ₊₁, …, zⱼ}. As long as no element of S has been chosen as a pivot, all of S stays together in one part (every pivot so far is smaller or larger than all of S). The first time a pivot is chosen from S, one of two things happens. If that pivot is zᵢ or zⱼ, the two are compared (the pivot is compared with every other element of its part). If it is any element strictly between them, zᵢ and zⱼ land on opposite sides and are **never** compared. The first pivot chosen from S is uniformly distributed over its j − i + 1 members, so

Pr[zᵢ and zⱼ are compared] = 2 / (j − i + 1).

Sum over all pairs. Group the pairs by d = j − i + 1, which takes values 2 … n, and there are n − d + 1 pairs with a given d:

E[cost] = Σ_{d=2}^{n} (n − d + 1) · 2/d = 2(n + 1) Σ_{d=2}^{n} 1/d − 2(n − 1) = 2(n + 1)(H(n) − 1) − 2(n − 1) = **2(n + 1)H(n) − 4n**,

where H(n) = 1 + ½ + … + 1/n is the harmonic number, H(n) ≈ ln n + 0.5772. Therefore E[cost] ≈ 2n ln n − 2.85n, whose leading term is 2n ln n = 2 ln 2 · n lg n ≈ **1.39 n lg n**. The repository's [expected-quicksort section](../../../../03_Algorithms/02b_Sorting_Advanced/01_university_proof_corner.md#why-randomized-quicksort-is-expected-on-log-n) gives the same argument in compressed form (its final line was tightened to "≤ 2nH(n)" during verification). Check the formula on the smallest cases by solving the recurrence directly: with C(n) = (n − 1) + (2/n)(C(0) + … + C(n−1)), C(2) = 1, C(3) = 8/3, and C(4) = 3 + ½(0 + 0 + 1 + 8/3) = 29/6 ≈ 4.833. The closed form at n = 4 gives 2·5·(25/12) − 16 = 29/6. (Exercise 6 of Sheet 3 asks for n = 5.)

Now measure it. The demo sorts random permutations with a random pivot and compares the average with the exact formula:

```text
== 2. random pivot: measured average vs the derived formula 2(n+1)H_n - 4n ==
      n   trials measured avg      formula    std dev  1.39 n lg n
    100      400          647          648         60          921
  1,000      400       10,981       10,986        628       13,816
 10,000      400      155,772      155,772      6,294      184,207
100,000       50    2,032,491    2,018,053     69,554    2,302,585
random pivot on SORTED input, n = 10000, 5 trials: 154,073, 156,024, 164,564, 152,115, 141,020
```

Read the table in three steps. The measured averages equal the exact formula to within sampling noise (at n = 100,000 with 50 trials the standard error is about 69,554/√50 ≈ 9,800 and the deviation, 14,400, is about 1.5 standard errors, which is ordinary). The column "1.39 n lg n" is the *leading term*, and it overestimates by 18% at n = 10,000, because the lower-order term −2.85n is still large; the ratio of measurement to leading term approaches 1 only slowly (0.85 at n = 10,000, 0.88 at n = 100,000). Use the exact formula for predictions at this size and the leading term for growth rates. And the last line shows what randomness bought: the **same sorted input** that cost 49,995,000 comparisons with the last-element rule costs about 150,000, and the five runs differ because the *algorithm* flipped different coins, not because the input changed.

Two cautions. The formula counts n − 1 comparisons per partition, as the Lomuto code does; a three-way partition that compares every element of the part with the pivot, including the pivot itself, makes n comparisons per partition and so runs somewhat higher (compare Section 4's table). And the standard deviation, about 0.63n in the table, shows that the expectation is not a promise for any single run: one standard deviation is about 3.4% of the mean at n = 10⁵, but any single run is a random variable. The probability of anything near quadratic is astronomically small, which is the sense in which randomised quicksort has "no bad inputs".

---

🔬 **Section Challenge — Quicksort's cost**

**Challenge 7 (Calculation):** With the last element as pivot, how many comparisons does quicksort make on the sorted array of n = 2,000 elements, and how deep does the recursion go? What are the corresponding numbers if the first partition happened to split the array exactly in half and every later one did too?

<details><summary>Answer</summary>

On sorted input each partition removes only the pivot, so there are n − 1 = 1,999 partitions (calls of size at least 2) of sizes 2,000, 1,999, …, 2, costing 1,999 + 1,998 + … + 1 = **1,999,000** comparisons (the third column of the demo table), and the recursion goes about 2,000 levels deep. With perfect halving the cost is about n lg n − n comparisons, which for n = 2,000 is roughly 2,000 · 10.97 − 2,000 ≈ 19,900, one hundred times less, with a recursion depth of about 11. The gap between the two is the difference between a split of 1 : n − 1 and a split of 1 : 1, and the whole analysis of quicksort is the study of how far from the worst split a random pivot lands on average.

</details>

**Challenge 8 (Calculation):** Compute the expected number of comparisons of randomised quicksort for n = 3 by listing the pivot choices, and check it against the formula 2(n+1)H(n) − 4n.

<details><summary>Answer</summary>

For n = 3 the first pivot is the smallest, middle or largest element with probability 1/3 each. A pivot at either end costs 2 comparisons and leaves a part of 2 elements, which needs 1 more comparison: 3 in total. A middle pivot costs 2 comparisons and leaves two parts of one element each, which cost nothing: 2 in total. So E = (3 + 2 + 3)/3 = **8/3** ≈ 2.667. The formula gives 2·4·H(3) − 12 = 8·(11/6) − 12 = 88/6 − 12 = 16/6 = 8/3. They agree. Note that the pair (z₁, z₃) is compared only when z₂ is not the first pivot, which happens with probability 2/3 = 2/(3 − 1 + 1), as the derivation says.

</details>

---

## 4. Duplicates and three-way partitioning

The derivation above assumed distinct keys, and that is where real data misbehaves. Lomuto's partition sends only elements *smaller* than the pivot to the left, so on an array of equal keys *every* element goes to the right, the split is 0 : n − 1, and the cost is quadratic **even with a random pivot**. The demo's all-equal column in Section 2 already showed it for the fixed pivot; here is the random-pivot version, together with two other schemes.

**Hoare's scheme** uses two indices that walk toward each other from the ends, `i` stopping at an element at least as large as the pivot and `j` at an element at most as large, and swaps the two out-of-place elements. It stops on *equal* keys too, which looks wasteful but has the effect that equal elements are split evenly between the two sides. **Three-way partitioning** (Dijkstra's Dutch national flag) divides the part into three regions, *less than*, *equal to* and *greater than* the pivot, and recurses only on the first and the last. Its invariant: *`a[lo..lt−1]` < p, `a[lt..i−1]` = p, `a[i..gt]` is unexamined, `a[gt+1..hi]` > p.*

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

Every element equal to the pivot is finished after the first partition. Run all three on random permutations (n = 10,000, averaged over 20 trials), on all-equal input, and on an input that has only ten distinct keys:

```text
== 3. three partition schemes, random pivot, n = 10000, average of 20 trials ==
scheme                    comparisons          swaps    all equal
Lomuto (2-way)                154,444         84,313   49,995,000
Hoare (2-way)                 192,477         31,462      149,214
Dijkstra (3-way)              162,035        155,381       10,000
10 distinct keys, n = 10000: Lomuto 5039919, Hoare 161916, 3-way 29870
```

On distinct keys all three are within 25% of each other, with different profiles. Hoare's scheme makes **far fewer swaps** (31,462 against Lomuto's 84,313, about 37% as many) at the price of more comparisons in this implementation. The three-way scheme makes *more swaps* (155,381), because it moves many elements two or three times, and about n extra comparisons (the pivot is compared with itself in every partition, 162,035 against Lomuto's 154,444), but on duplicates the picture changes completely: **all-equal input costs exactly n = 10,000 comparisons**, one partition and done, against 49,995,000 for Lomuto (which is n(n−1)/2 again). Hoare's scheme is not quadratic there (149,214, close to n lg n) because it splits equal elements down the middle, but with ten distinct keys it needs 161,916 comparisons against 29,870 for the three-way scheme: roughly 3n, because after a few levels every part consists of one key and is finished. In general, with k distinct keys the three-way quicksort does O(n log k) work (stated here without proof; the demo shows the effect). The algorithm you implement in the lab is this one, **randomised quicksort with three-way partitioning**, because it is correct and efficient on all the adversarial inputs of the lab's grader: sorted, reversed, all equal and heavy duplicates.

How do real libraries cope? Java's `Arrays.sort` for `int[]` is a dual-pivot quicksort, and its details differ between JDK releases, so they are not part of this course. The robust general technique is **introsort**: run quicksort, and if the recursion depth exceeds about 2 lg n, switch that part to heap sort (next section), which guarantees O(n log n) in the worst case at a modest constant cost.

## 5. Heap sort

Quicksort's worst case is avoided with probability, not with certainty. **Heap sort** guarantees O(n log n) comparisons and uses no extra memory. It relies on one data structure, the binary heap, which L08 studies in depth; here we need only its array layout and two operations.

A **max-heap** stores the elements in an array so that `a[i] ≥ a[2i+1]` and `a[i] ≥ a[2i+2]` for every node i (the children of i are at 2i + 1 and 2i + 2, so the array is a complete binary tree read level by level). The largest element is `a[0]`. The operation `siftDown(i)` repairs the heap property when the element at i may be smaller than a child: swap it with the larger child, repeat from there, and stop when it is at least as large as both children or has none. Each step moves one level down, so it costs at most lg n steps with **two comparisons each** (child against child, then the larger child against the sinking element).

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

The two phases. **Building** the heap calls `siftDown` for each of the n/2 nodes that have children, starting from the last one; a node at height h sinks at most h levels, and at most n/2^(h+1) nodes have height h, so the total work is at most Σₕ (n/2^(h+1))·h·2 = O(n) comparisons, linear, not n log n, because most nodes are near the bottom. **Sorting down** then performs n − 1 swaps and sifts, each at most lg n levels at two comparisons per level, so at most about **2n lg n** comparisons. The array ends sorted ascending, because the maximum is placed last, then the next largest just before it, and so on. The repository's [heap sort section](../../../../03_Algorithms/02b_Sorting_Advanced/02_the_idea.md#code) has the same algorithm with a recursive `heapify`; its step-by-step trace (the [Visual Trace](../../../../03_Algorithms/02b_Sorting_Advanced/02_the_idea.md#visual-trace)) was checked by hand and the code was tested against `Arrays.sort`. Its comment `SPACE: O(1)` was corrected to mention the O(log n) recursion stack of that version.

```text
== 4. heap sort comparisons ==
      n       random       sorted      reverse       2 n lg n
  1,000       16,827       17,583       15,965         19,932
 10,000      235,238      244,460      226,682        265,754
100,000    3,019,584    3,112,517    2,926,640      3,321,928
```

Heap sort is almost indifferent to the input (sorted costs 4% more than random), like merge sort, and stays below its 2n lg n bound. It is also **expensive in comparisons**: at n = 1,000 on random input it makes 16,827 comparisons against merge sort's 8,707 (L06) and randomised quicksort's 10,981 (Section 3). The reason is the two comparisons per level, and that the element sifted down from the end of the array almost always ends up near the bottom again, so the early exit rarely helps. Heap sort is **not stable**: sorting the two records `2a 2b` by key leaves them as `2b 2a`, because the maximum is swapped to the end. It also jumps around memory (a node and its children are far apart in a big array), which makes it slow in practice relative to its comparison count; that statement is a known property of caches, not measured here. Its virtues are the guarantee and the O(1) extra array space, which is why it serves as the fallback in introsort.

## 6. Selection: the k-th smallest element in expected linear time

Sometimes you do not need the whole order, only the **median**, the 90th percentile, or the k smallest. Sorting costs n lg n; can you do less? Yes, by the same partitioning idea with one change: after partitioning around a pivot, the k-th smallest is in only **one** of the parts, so recurse into one side only.

```java
static int quickSelect(int[] a, int k) {                // k-th smallest (0-based), random pivot, 3-way
    int lo = 0, hi = a.length - 1;
    while (lo < hi) {
        int p = a[lo + rnd.nextInt(hi - lo + 1)];
        int lt = lo, i = lo, gt = hi;
        while (i <= gt) {                               // three-way partition, as in Section 4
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

**How to read this diagram.** Start at the top box: the algorithm always holds a range that contains the answer. It partitions, then asks one question: on which side of the pivot's block is rank k? Two of the three exits shrink the range and return to the top; the third ends the search. The thing to notice is that **unlike quicksort, only one branch is followed**, so the work is a *geometric* series of partition costs rather than a tree in which every level costs n.

**Expected cost: at most 8n comparisons.** Let T(n) be the largest expected number of comparisons over all inputs of size n and all ranks k. A partition costs at most n comparisons. With probability at least ½ the pivot has rank in the middle half of the part (between n/4 and 3n/4), and then the part we continue with has at most 3n/4 elements; otherwise it has at most n − 1. So

T(n) ≤ n + ½·T(3n/4) + ½·T(n − 1).

Suppose T(m) ≤ 8m for all smaller m. Then T(n) ≤ n + ½·8·(3n/4) + ½·8n = n + 3n + 4n = 8n, so T(n) ≤ 8n for all n, by induction (and T(1) = 0). The expected cost is **linear, with no bad inputs**, because the randomness is in the algorithm. A sharper analysis gives 2(1 + ln 2)n ≈ 3.39n for the median and about 2n for the minimum or maximum; we state this without proof, and the demo compares it with measurement. The worst case is still quadratic, with negligible probability.

```text
== 5. selecting the median, n = 10000 (random permutations, 200 trials) ==
quickselect:        average 33,258 comparisons (3.33 n), worst of 200 trials 63,878 (6.39 n)
median of medians:  average 81,084 comparisons (8.11 n), worst of 200 trials 84,012 (8.40 n)
sorting instead (random-pivot quicksort, one run): 157,390 comparisons (15.74 n)
formula for the median: 2(1+ln 2) n = 3.39 n
quickselect on SORTED input (random pivot), one run: 31290 comparisons (3.13 n)
```

The measured 3.33n matches the sharper formula (3.39n); the proven bound 8n is loose, as bounds by induction tend to be. Finding the median this way costs about a fifth of sorting. Sorted input is not special, because the pivot is random (3.13n). The single worst of 200 trials, 6.39n, is a reminder that this is expected, not guaranteed, cost.

**Median of medians: how to make it worst-case linear.** The only way quickselect goes quadratic is by choosing a pivot at one extreme again and again. The *deterministic* fix is to choose a pivot that is guaranteed to be near the middle, without sorting. (1) Split the part into groups of 5 elements and find the median of each group (constant time per group, by sorting 5 elements). (2) Take the **median of those n/5 medians**, found by calling the selection algorithm recursively on the n/5 medians. (3) Use it as the pivot. At least half of the n/5 group medians are ≤ the pivot, and each of those groups has three elements ≤ its median, so at least 3·(n/10) = 3n/10 elements are ≤ the pivot (up to rounding); symmetrically at least 3n/10 are ≥ it. So each side has at most about 7n/10 elements. The cost then satisfies T(n) ≤ T(n/5) + T(7n/10 + O(1)) + O(n) for the recursive pivot search, the single recursion into one side, and the grouping and partition work; because 1/5 + 7/10 = 9/10 < 1, the sizes of all recursive calls add up to less than n, which solves to T(n) = O(n) (the recursion tree's cost per level shrinks geometrically with ratio 9/10). The demo includes an implementation (groups of 5, insertion sort inside a group, three-way partition around the pivot): it uses **8.1n** comparisons on average and at most 8.4n, a narrow range, against quickselect's 3.3n average: a guaranteed bound that is about 2.4 times as expensive on average. That is why practical selection uses quickselect and keeps median of medians as the theoretical guarantee (hybrids that fall back to it when quickselect misbehaves exist).

---

🔬 **Section Challenge — Duplicates, heaps and selection**

**Challenge 9 (Debug):** A library sort uses Lomuto partitioning with a random pivot and passes every test on arrays of random distinct integers. In production it sorts a column of country codes (200 distinct values among 5 million rows) and takes minutes. Diagnose and fix.

<details><summary>Answer</summary>

With 200 distinct values each value occurs about 25,000 times. Lomuto's scheme sends every element equal to the pivot to the right, so once a part consists only of copies of one value (after a few levels), partitioning peels off a single element at a time: a part of m equal elements costs m(m−1)/2 comparisons. For 25,000 equal elements that is about 3·10⁸ per value, 200 values, so on the order of 6·10¹⁰ comparisons: minutes. (The demo's ten-distinct-key row, 5,039,919 for Lomuto against 29,870 for the three-way scheme, is the same effect on a small scale.) The fix is a **three-way partition** (or Hoare's scheme, which splits equal keys evenly): a part of equal keys is then finished by one pass, so the total is O(n log k) with k = 200 distinct values, around 3·10⁷ comparisons.

</details>

**Challenge 10 (Reasoning):** Why is heap sort not stable, and why does making it stable by comparing (key, original position) pairs defeat the point of choosing it?

<details><summary>Answer</summary>

`siftDown` and the final swaps move an element across the array without regard to equal keys: with the two records `2a 2b`, the heap is built unchanged (the child is not strictly larger than the parent), then the maximum `2a` is swapped with the last element, giving `2b 2a`. Equal keys leave in reversed order. Breaking ties on the original position makes all keys distinct, so the order of equal keys is correct, but it needs an extra integer per record (the heap sort's advantage was O(1) extra space, so now it uses O(n)) and a comparison that is somewhat more expensive. If stability is required and memory allows, merge sort does it directly and with half the comparisons.

</details>

**Challenge 11 (Calculation):** To find the median of n = 10,000 elements, quickselect makes about 3.4n comparisons on average and median of medians about 8.1n, but quickselect has a quadratic worst case. How many comparisons does the quadratic worst case of quickselect cost at n = 10,000 (the pivot is always the minimum and k = n/2), and how many would a full sort by randomised quicksort cost on average (use the exact formula)?

<details><summary>Answer</summary>

The worst case removes one element per partition, so the comparisons are 9,999 + 9,998 + … until the target is reached: with k = n/2 the part always contains the target until about half the elements are gone, which costs 9,999 + 9,998 + … + 5,000 ≈ 37.5 million comparisons (roughly three quarters of n(n−1)/2 = 49,995,000). A full randomised quicksort costs 2(n+1)H(n) − 4n = 155,772 on average at n = 10,000 (Section 3's table). So even the *worst* quickselect, at about 37 million, is far more than a full sort, which is why you must never let the pivot rule be deterministic on structured data; but the *expected* quickselect cost of 33,000 is about a fifth of the sort.

</details>

---

## 7. Beating the lower bound: counting sort and radix sort

L06 proved that a comparison sort needs at least ⌈lg n!⌉ ≈ n lg n − 1.44n comparisons. For n = 1,000,000 that is about 18.5 million. Now sort 1,000,000 integers in 3 million operations. There is no contradiction, because the proof had one premise: the algorithm learns about the keys only by comparing them. These algorithms never compare two keys; they use a key *as an array index*, an operation with as many outcomes as the array has cells, and the decision tree stops being binary.

**Counting sort** sorts n integers from a known range 0 … k − 1, stably, in three passes. (1) *Count*: `count[x + 1]++` for every element x. (2) *Prefix sums*: after `count[v + 1] += count[v]` for every v, `count[v]` is the number of elements smaller than v, which is the **index of the first output slot for key v**. (3) *Place*: for each element x in input order, write it to `out[count[x]++]`. Reading the input left to right and bumping the slot counter keeps equal keys in their input order, so the sort is stable.

```java
static int[] countingSort(int[] a, int k) {          // keys in 0..k-1
    int[] count = new int[k + 1], out = new int[a.length];
    for (int x : a) count[x + 1]++;                  // histogram, shifted by one
    for (int v = 0; v < k; v++) count[v + 1] += count[v];   // count[v] = first slot of key v
    for (int x : a) out[count[x]++] = x;             // place in input order: stable
    return out;
}
```

The repository's [counting-sort section](../../../../03_Algorithms/02b_Sorting_Advanced/03_non_comparison_sorting_algorithms.md#counting-sort) shows the same method with a worked example (its code was compiled and tested against `Arrays.sort`, including negative numbers). The cost is n + k + n operations: **O(n + k) time and O(n + k) space**, with zero key comparisons. The demo counts array operations (each histogram increment, prefix-sum step, read and write):

```text
== 6. counting sort and radix sort: zero key comparisons ==
counting sort, n = 1,000,000 keys in 0..999: correct = true, array operations = 3,001,000 (= 3n + k = 3,001,000)
a comparison sort needs at least ceil(log2 n!) ~ n lg n - 1.44 n = 18,488,869 comparisons for n = 1,000,000
```

About 3 operations per element, against 18.5 comparisons per element as a floor for any comparison sort. The catch is k: counting sort is only sensible when the key range is not much larger than n. For arbitrary 31-bit keys the count array would need 2³¹ = 2,147,483,648 entries.

**LSD radix sort** extends the idea to wide keys by sorting one *digit* at a time, from the **least** significant digit to the most, with a stable counting sort for each pass. Take the repository's example `170 45 75 90 802 24 2 66`, decimal digits (traced by hand and compared with a run):

```mermaid
flowchart LR
    A["170 45 75 90 802 24 2 66"] -->|"stable sort by units digit"| B["170 90 802 2 24 45 75 66"]
    B -->|"stable sort by tens digit"| C["802 2 24 45 66 170 75 90"]
    C -->|"stable sort by hundreds digit"| D["2 24 45 66 75 90 170 802"]
```

**How to read this diagram.** Each arrow is one pass of counting sort on one digit, applied to the output of the previous pass. After the first arrow the numbers are ordered by their last digit only; after the second, by their last two digits; after the third, completely. The thing to notice is that the second pass puts `802` before `170` even though 802 is the larger number: after that pass only the tens digit and below are meaningful, and **it is the last pass that decides**, which is why the digits must be processed from the least significant end.

The reason this works is **stability**, the property from L06 Section 4. When a later pass meets two numbers with the *same* digit, their order from the earlier passes must survive, because that order is the only information about the lower digits that is left. A two-digit example: sort `21 11 22 12`. After the units pass the order is `21 11 22 12`; after a **stable** tens pass it is `11 12 21 22`, correct (the tens digit is 1 for 11 and 12 and 2 for 21 and 22, and within each group the units order is kept); an unstable tens pass could emit `12 11 22 21`, which is wrong in the units digit. Each pass is a stable sort on one digit, and the sequence of passes is exactly "sort by the least significant key first", the multi-key technique of L06.

**Choosing the radix.** Treat each key as b bits and process r bits per pass, so each pass is a counting sort with k = 2^r buckets and there are d = ⌈b/r⌉ passes. One pass costs about 3n + 2^r operations, so the total is **d(3n + 2^r)**. A large r means few passes but a big count array; a small r means a tiny array and many passes. The demo counts operations for n = 1,000,000 random 31-bit keys:

```text
LSD radix, 31-bit keys       passes   array operations      correct
bits per pass = 1 (radix 2)       31         93,000,062         true
bits per pass = 4 (radix 16)        8         24,000,128         true
bits per pass = 8 (radix 256)        4         12,001,024         true
bits per pass = 11 (radix 2048)        3          9,006,144         true
bits per pass = 16 (radix 65536)        2          6,131,072         true
counting sort directly on 31-bit keys would need a count array of 2^31 = 2,147,483,648 entries
```

The best row is r = 16, with two passes (6.1 million operations, about 6 per element, against the comparison floor of 18.5 per element). The rule of thumb is **2^r about n or slightly less**, so the count array is not larger than the data: with n = 10⁶ the best r is around 16 to 20 (for r = 20, d = 2 and the bound is 2·(3·10⁶ + 2²⁰) ≈ 8.1 million, worse than r = 16 because the count array is no longer negligible). In symbols, radix sort costs O(n · b / lg n) for b-bit keys when r ≈ lg n: **linear in n when b is a constant** and the keys are, say, 32-bit. The repository's [radix sort section](../../../../03_Algorithms/02b_Sorting_Advanced/03_non_comparison_sorting_algorithms.md#radix-sort) shows the decimal version; note that its code, as originally written, failed on negative numbers (a negative digit indexes the count array out of bounds), which was found by testing and is now stated there, so negative keys need a shift by the minimum or separate handling of the sign.

Neither algorithm is a universal replacement. They need keys with a known, bounded structure (small integers, fixed-width integers, fixed-length strings); they use O(n + 2^r) auxiliary memory; they cannot sort by an arbitrary comparator; and their advantage over n lg n shrinks as the keys get wider: for b-bit keys you do about b/lg n passes against lg n levels of comparison sorting. They are the right tool for sorting a million 32-bit identifiers, or ages, or postcodes, and the wrong one for sorting records by a caller-supplied `Comparator`.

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

**How to read this diagram.** Start at the top and answer the questions about your data and requirements; each leaf names the sort to use. The first question asks whether you need the whole order at all; the second separates algorithms that exploit the keys from those that only compare them. The next two separate the comparison sorts by what you need: stability or sequential access points to merge sort, a hard guarantee in constant extra space to heap sort, and otherwise the fast in-memory default is quicksort. The thing to notice is that **no single algorithm wins on every axis**: the choice is made by constraints (order of equal keys, worst-case guarantee, memory, key structure), which is the point of constraint-first selection.

---

🔬 **Section Challenge — Radix and choosing a sort**

**Challenge 12 (Calculation):** You must sort n = 2¹⁶ = 65,536 keys of 32 bits with LSD radix sort. Compare r = 8, r = 16 and r = 32 using the cost d(3n + 2^r), and say which you would choose.

<details><summary>Answer</summary>

For r = 8: d = 4 passes, each 3·65,536 + 256 = 196,864, total **787,456**. For r = 16: d = 2 passes, each 3·65,536 + 65,536 = 262,144, total **524,288**. For r = 32: d = 1 pass, but the count array has 2³² = 4,294,967,296 entries, so the cost is about 3n + 2³² ≈ 4.3 billion, absurd. So r = 16 wins on operations: its count array is as large as the input (2^r = n) and it needs only two passes. In practice r = 8 is often chosen when the count array of 65,536 entries would not fit in the processor cache, a consideration outside this counting model and not measured here.

</details>

**Challenge 13 (Design):** Choose a sorting method for each case and justify it from constraints: (a) 20 million ages in years (0 to 120); (b) 5 million employee records that must be ordered by department while keeping the earlier alphabetical order within each department; (c) a hard real-time system where a sort must never exceed 3n lg n comparisons and no extra array may be allocated; (d) the median response time of a million requests.

<details><summary>Answer</summary>

(a) **Counting sort**: k = 121 is tiny against n = 2·10⁷, so it takes about 3n operations and 121 counters. (b) **Merge sort** (or any stable sort): the earlier order within a department must survive, which is exactly stability; a stable radix or counting sort on the department code would also work if the departments are small integers. (c) **Heap sort**: it guarantees at most about 2n lg n comparisons and uses O(1) extra array space; randomised quicksort has no hard guarantee and merge sort needs an auxiliary array. (d) **Quickselect** for rank n/2: expected about 3.4n comparisons and no need to sort; if even the expected-case randomness is unacceptable, median of medians gives a guarantee at about 8n.

</details>

---

## 8. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Quicksort is fast in tests, quadratic in production | Fixed pivot (first, last or even median of three) on sorted, reversed or organ-pipe data | Count comparisons on sorted, reversed and all-equal inputs, not only on random ones | Random pivot; three-way partition; introsort fallback |
| Quadratic time on a column with few distinct values | Two-way partition sends all equal keys to one side | Count comparisons on an input with 10 distinct keys | Three-way (or Hoare) partition |
| `StackOverflowError` on large sorted input | Recursion depth n with a bad pivot rule | Print the maximum depth | Recurse into the smaller part and loop on the larger; random pivot |
| Radix sort returns garbage for negative numbers | A negative digit indexes the count array out of bounds, or the sign bit sorts last | Test with negative keys and `Integer.MIN_VALUE` | Shift keys by the minimum, or flip the sign bit before the top pass |
| Radix sort output is wrong in the low digits | An unstable pass (for example, counting sort that places elements in reverse order) | Sort `21 11 22 12`-style inputs with ties in the low digit | Place elements in input order (or scan backwards with decrementing counters) |
| Quickselect answer is right but the lab's comparison count is too high | Two `compare` calls per element, or recursing into both sides | Count compare calls per partition: it should be the part's size | Call `compare` once per element and keep the result; continue in one side |
| Heap sort result unstable, someone relies on order of ties | Heap sort is not stable | Carry original positions in test records | Use merge sort, or sort (key, position) pairs |

## 9. Summary

- **Quicksort** partitions around a pivot and recurses on both sides, in place. With a fixed pivot rule it makes exactly n(n−1)/2 comparisons on sorted, reversed or all-equal input (measured: 499,500 for n = 1,000).
- **Random pivots** remove the bad inputs: the expected number of comparisons is 2(n+1)H(n) − 4n ≈ 2n ln n ≈ 1.39 n lg n, derived from "a pair is compared with probability 2/(j−i+1)" and confirmed by measurement (155,772 at n = 10,000).
- **Duplicates** make two-way partitioning quadratic; **three-way partitioning** finishes a block of equal keys in one pass (all-equal input costs n comparisons) and is the scheme the lab asks for.
- **Heap sort** gives a guaranteed ~2n lg n comparisons in place, not stable, with a larger constant than quicksort or merge sort.
- **Quickselect** finds the k-th smallest in expected O(n) (proved ≤ 8n, measured 3.3n for the median) by following one side only; **median of medians** makes it worst-case linear at a cost of about 8n.
- **Counting sort** (O(n + k)) and **LSD radix sort** (O(d(n + 2^r))) beat n lg n by using keys as indices, not comparisons; each pass must be stable, and the radix should be about lg n bits.

**Next:** L08 builds the binary heap properly (insert, delete-min, decrease-key) and compares it with other priority queues; heap sort is its simplest application.

## Reading

- algs4 §2.3 *Quicksort* and §2.5 *Sorting Applications* (read before Lab 3).
- ODS Ch 11 *Sorting Algorithms* (read before Sheet 3).

Section numbers and chapter titles come from the syllabus, which checked them against each book's own table of contents; the explanations in this lecture are this course's own, not the books'. The repository sections linked above were verified for this lecture: their Java code was compiled with JDK 8 and tested against `Arrays.sort`, and corrections were made where claims were wrong (listed in the lab page's note on sources).
