> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 6 · Lab: [Lab 3](../labs/LAB3_Sorting_And_Selection.md) · Exercises: [Sheet 3](../exercises/SHEET3_Sorting.md)

# L06 — Sorting I: Merge Sort and the Lower Bound

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) state exactly how many comparisons insertion, selection and bubble sort make on sorted, reversed and random input, and explain the differences; (2) write merge sort, prove it correct, derive its recurrence and bound it by n⌈log₂ n⌉; (3) define stability, say which of these sorts are stable and why, and find the one-character bug that breaks it; (4) prove that every comparison sort needs at least ⌈log₂ n!⌉ comparisons, which is Ω(n log n); (5) say precisely what that bound does and does not claim. |
| **Prerequisites** | L01 (counting operations, Landau notation, recurrences); B1-PROG (Java arrays and recursion); B1-DISC (induction, logarithms, factorials) |
| **Reading** | algs4 §2.1 *Elementary Sorts* and §2.2 *Mergesort*; ODS Ch 11 *Sorting Algorithms* |
| **Time** | 2 hours lecture, 4 hours reading and exercises |
| **Verified on** | Every output below was produced on Windows 11, JDK 1.8.0_211 (`javac`/`java` from Git Bash), Python 3.13, by [`DemoL06.java`](../labs/lab3/DemoL06.java) (`cd labs/lab3 && javac DemoL06.java && java DemoL06`). The demo is deterministic: fixed seeds, comparisons counted, no clocks. |

---

## 1. The problem, and what we count

**Sorting** takes a sequence of n records, each with a key, and rearranges it so the keys are in non-decreasing order. Almost everything else in this course (binary search, merging, duplicate detection, building a search tree in order, Kruskal's algorithm in L12) is easier on sorted data, so the cost of sorting is paid by many other algorithms.

This lecture and the next study **comparison sorts**: algorithms that learn about the order of the keys *only* by asking "is `a` smaller than `b`?" and acting on the answer. Every sort in the Java standard library for objects works this way, and so does every algorithm below except the ones in L07 Section 7. Because the only information source is the comparison, the number of comparisons is the natural cost measure, and we can count it exactly. The lab does the same: a provided `CountingComparator` increments a counter on every call, so your algorithm's cost is a number that does not depend on the machine, the JVM warm-up or the clock. L01 introduced the RAM model; here we refine it with the observation that, for sorting, comparisons dominate: the other work (moving elements, loop bookkeeping) is proportional to them or smaller.

A warning about the measure before we rely on it. Counting comparisons ignores the memory system: a comparison of two adjacent array cells is far cheaper than a comparison that touches two cache lines far apart, and a comparison through a `Comparator` object costs a method call. Two algorithms with the same comparison count can therefore differ in running time by a constant factor, and the repository chapters make claims about which wins in practice that this course did not measure; treat them as hypotheses until a benchmark with a proper harness confirms them. What the count *does* give is a machine-independent statement of how the work grows with n, which is the question this lecture asks, and a number a grader can check without a stopwatch.

Two definitions are used throughout.

- An **inversion** is a pair of positions i < j with `a[i] > a[j]`. A sorted array has none; a reversed array of n distinct keys has n(n−1)/2, the maximum, because every pair is out of order. A random permutation has n(n−1)/4 on average: each of the n(n−1)/2 pairs is inverted with probability ½, and expectations add.
- A sort is **stable** if records with equal keys leave in the same relative order as they entered. Section 4 explains why that matters and what breaks it.

## 2. Three simple sorts, with exact counts

Start with the algorithms everyone writes first, and count instead of guessing. The reusable sections in the repository teach each one with a trace ([bubble sort](../../../../03_Algorithms/02a_Sorting_Fundamentals/03_why_learn_sorting.md#-part-2-bubble-sort), [selection sort](../../../../03_Algorithms/02a_Sorting_Fundamentals/03_why_learn_sorting.md#-part-3-selection-sort), [insertion sort](../../../../03_Algorithms/02a_Sorting_Fundamentals/03_why_learn_sorting.md#-part-4-insertion-sort)); read the traces there, and note that the code in those sections compiles and sorts correctly. The demo uses the same algorithms with a counter in the comparison.

**Selection sort** finds the smallest remaining element and swaps it into place. Finding the minimum of m elements takes m−1 comparisons whatever the order of the elements, so the total is (n−1) + (n−2) + … + 1 = n(n−1)/2 on *every* input. It never adapts. Its one virtue is that it makes at most n−1 swaps, which matters only when writing an element is far more expensive than comparing two.

**Insertion sort** keeps a sorted prefix and slides each new element left past every larger element until it meets one that is not larger. Element i is compared against every larger predecessor, and each such pair is an inversion, plus one more comparison with the element that stops it, unless it slides all the way to the front. So the comparisons total (number of inversions) + (n−1) − (number of elements that reach the front). On sorted input there are no inversions and no element reaches the front: n−1 comparisons. On reversed input every element reaches the front and all pairs are inversions: n(n−1)/2. The cost is *proportional to the disorder*, which is why insertion sort is the right tool for small or nearly sorted arrays, and why library sorts use a variant of it for short runs.

**Bubble sort** repeatedly swaps adjacent out-of-order neighbours. With the usual early exit (stop after a pass with no swap) it makes n−1 comparisons on sorted input, but on a random permutation it still needs almost n passes, because an element that must move left travels only one position per pass.

**Predict, then run.** Take the five keys `4 3 2 1 5`. Count the inversions by hand: the pairs (4,3), (4,2), (4,1), (3,2), (3,1), (2,1) are out of order, so there are 6. Elements 3, 2 and 1 each slide all the way to the front, so f = 3 of the four candidates reach the front. The formula predicts 6 + (5 − 1) − 3 = 7 comparisons. Now take `2 4 1 3 5`: inversions (2,1), (4,1), (4,3) give 3, and only the `1` reaches the front, so 3 + 4 − 1 = 6. Running the algorithm with a counter gives 7 and 6. The formula is not a rule of thumb: it is an exact accounting of what the inner loop does, and you can use it to predict the cost of insertion sort from the *disorder* of the input before running anything.

The gap between quadratic and n log n is not a matter of constants. Using the counts these formulas give, sorting n = 1,000 elements takes about 500 thousand comparisons with a quadratic sort and 10 thousand with n lg n, a factor of 50. For n = 10⁶ the quadratic sort needs 5·10¹¹ comparisons against 2·10⁷, a factor of about 25,000. For n = 10⁹ the factor is about 17 million. A hundred-fold faster machine moves you from one size to the next by a factor of about ten at most under a quadratic algorithm; with n lg n it moves you by nearly a factor of a hundred.

Run the demo's first section (n = 1000):

```text
== 1. simple sorts, n = 1000: comparisons counted ==
                 sorted      reverse       random
selection       499,500      499,500      499,500
insertion           999      499,500      246,650
bubble              999      499,500      499,175
n(n-1)/2 = 499,500   n-1 = 999   n^2/4 = 250,000
```

Selection sort's three columns are identical, as derived. Insertion sort's random column, 246,650, sits near n²/4 = 250,000, as the inversion average predicts (the standard deviation of the inversion count for n = 1000 is about 5,300, so the measured value is within one standard deviation). Bubble sort is nearly as bad on random input as on reversed input. All three are Θ(n²) in the worst case. For n = 10⁶ that is 5·10¹¹ comparisons, which is the practical reason we need something better.

## 3. Merge sort

The better idea is divide and conquer (L01): split the array in half, sort each half recursively, and **merge** the two sorted halves. Everything depends on one observation: *merging two sorted runs is cheap.*

```java
static void mergeSort(int[] a) {
    if (a.length > 1) sort(a, new int[a.length], 0, a.length);
}

static void sort(int[] a, int[] aux, int lo, int hi) {   // sorts a[lo..hi)
    if (hi - lo < 2) return;                              // 0 or 1 element: already sorted
    int mid = lo + (hi - lo) / 2;
    sort(a, aux, lo, mid);                                // left run:  a[lo..mid)
    sort(a, aux, mid, hi);                                // right run: a[mid..hi)
    int i = lo, j = mid, k = lo;
    while (i < mid && j < hi)                             // merge
        aux[k++] = less(a[j], a[i]) ? a[j++] : a[i++];    // take the right element only if STRICTLY smaller
    while (i < mid) aux[k++] = a[i++];                    // one run is exhausted: copy the other
    while (j < hi)  aux[k++] = a[j++];
    System.arraycopy(aux, lo, a, lo, hi - lo);
}
```

(`less` is the demo's counting comparison; the half-open range `[lo, hi)` avoids the off-by-one errors that closed ranges invite.) The [merge sort section](../../../../03_Algorithms/02a_Sorting_Fundamentals/03_why_learn_sorting.md#-part-5-merge-sort) of the repository chapter traces the same algorithm on four elements, with pointers moving through both runs; read it next to this code.

**The merge, step by step.** Two pointers, `i` into the left run and `j` into the right run, start at the first element of each. Each step compares the two elements they point to, copies the smaller into `aux`, and advances that pointer. When one run is exhausted, the rest of the other run is copied without any comparison. Every comparison therefore places exactly one element into its final position within the merged run, so merging runs of sizes p and q takes **at most p + q − 1** comparisons (the last element is placed for free) and **at least min(p, q)** (the shorter run must be exhausted).

Two small cases show the extremes. Merging the runs `2 5` and `1 8`: compare 2 with 1 and take 1; compare 2 with 8 and take 2; compare 5 with 8 and take 5; the left run is exhausted and `8` is copied without a comparison. That is 3 = p + q − 1 comparisons, the maximum for p = q = 2, because the two runs interleave. Merging `1 2 3` with `4 5 6` takes 3 = min(p, q) comparisons: each of 1, 2, 3 is compared with 4 and taken, then the left run is exhausted and `4 5 6` are copied for free. The cost of a merge depends on how the runs interleave; the recursion is the same either way.

Two implementation details are worth a sentence each. The merge writes into `aux` and then copies the result back with `System.arraycopy`; a common refinement avoids the copy by letting the two arrays swap roles at each level of the recursion, which removes the copy-back without changing a single comparison. And the *top-down* recursion above has a *bottom-up* twin that loops over run lengths 1, 2, 4, … and merges neighbouring runs; it performs the same merges (when n is a power of two) and avoids the call stack, which is how many library implementations are written.

**Why it is correct.** Merge has the loop invariant *at the top of every iteration, `aux[lo..k)` holds the k − lo smallest elements of the two runs in sorted order, and the unmerged remainders `a[i..mid)` and `a[j..hi)` are sorted and contain only elements that are at least as large as every element of `aux[lo..k)`.* It holds initially (empty prefix). In an iteration the smaller of the two run heads is the smallest of everything unmerged, because each run is sorted; appending it keeps the invariant. When one run empties, the other is sorted and larger than everything copied, so appending it finishes the job. For the whole algorithm use induction on the length m = hi − lo: runs of length 0 or 1 are sorted; for m ≥ 2 both halves are shorter than m, so by the hypothesis the recursive calls sort them, and a correct merge of two sorted runs is sorted.

**The cost.** Let W(n) be the worst-case number of comparisons. Both halves have sizes ⌊n/2⌋ and ⌈n/2⌉, so

W(1) = 0,  W(n) = W(⌊n/2⌋) + W(⌈n/2⌉) + (n − 1).

Draw the recursion tree for n = 8 to see where the work goes (the numbers on the edges of the next diagram are the comparisons that each merge made on the input `7 3 5 1 8 2 6 4`, produced by tracing the demo's algorithm):

```mermaid
flowchart TD
    A["sort 7 3 5 1 8 2 6 4"] --> B["sort 7 3 5 1"]
    A --> C["sort 8 2 6 4"]
    B --> D["sort 7 3"]
    B --> E["sort 5 1"]
    C --> F["sort 8 2"]
    C --> G["sort 6 4"]
    D --> D1["7"]
    D --> D2["3"]
    E --> E1["5"]
    E --> E2["1"]
    F --> F1["8"]
    F --> F2["2"]
    G --> G1["6"]
    G --> G2["4"]
    D -. "merge: 1 comparison, gives 3 7" .-> B
    E -. "merge: 1 comparison, gives 1 5" .-> B
    B -. "merge: 3 comparisons, gives 1 3 5 7" .-> A
    F -. "merge: 1 comparison, gives 2 8" .-> C
    G -. "merge: 1 comparison, gives 4 6" .-> C
    C -. "merge: 3 comparisons, gives 2 4 6 8" .-> A
```

**How to read this diagram.** Solid arrows go down: each call splits its range in half until single elements remain (the bottom row). Dotted arrows go back up and carry the merge that happens when the two recursive calls return, labelled with what that merge did on this particular input. The thing to notice is the cost per *level*: the four bottom merges handle two elements each, the two middle merges four elements each, and the root merge all eight, so **every level of the tree merges n elements in total and therefore costs fewer than n comparisons, however the keys are arranged**. The total here is 1 + 1 + 3 + 1 + 1 + 3 + 7 = 17, and the tree has lg 8 = 3 levels of merging.

That level argument is the whole proof sketch: there are about lg n levels and each costs at most n comparisons. Make it rigorous for the exact recurrence by induction.

For n = 2^k the recurrence can be unrolled directly. W(2^k) = 2·W(2^(k−1)) + 2^k − 1. Expanding once more, W(2^k) = 4·W(2^(k−2)) + (2^k − 2) + (2^k − 1), and after j expansions the sum of the added terms is j·2^k minus (1 + 2 + … + 2^(j−1)) = j·2^k − (2^j − 1). Stop at j = k, where the subproblems have size 1 and cost nothing: W(2^k) = k·2^k − 2^k + 1, which is **n lg n − n + 1**. For n = 8 that is 24 − 8 + 1 = 17, the value in the trace above. The "−n + 1" is the saving that comes from the last element of every merge being placed without a comparison.

**Claim: W(n) ≤ n⌈lg n⌉ for all n ≥ 1.** (Here lg = log₂.) For n = 1 both sides are 0. For n ≥ 2 let k = ⌈lg n⌉, so 2^(k−1) < n ≤ 2^k. Then ⌈n/2⌉ ≤ 2^(k−1), and ⌊n/2⌋ ≤ ⌈n/2⌉, so both halves have ⌈lg⌉ at most k − 1. By the induction hypothesis, W(n) ≤ ⌊n/2⌋(k−1) + ⌈n/2⌉(k−1) + n − 1 = n(k−1) + n − 1 = nk − 1 < n⌈lg n⌉. ∎

The recurrence even has a closed form, W(n) = n⌈lg n⌉ − 2^⌈lg n⌉ + 1, which the demo checked against the recurrence for every n from 1 to 100,000. The lab grader uses the simpler bound n⌈lg n⌉ as its limit, so a correct merge sort cannot be flagged. Compare the formula, the best case (the input already sorted: every merge ends after the shorter run, which is half of the merged size) and a random input:

```text
== 2. merge sort comparisons vs n*ceil(log2 n) ==
      n best(sorted)     random      worst    formula n*ceil(lg n)
      2            1          1          1          1            2
      8           12         16         17         17           24
    100          316        551        573        573          700
  1,000        4,932      8,707      8,977      8,977       10,000
  1,024        5,120      8,945      9,217      9,217       10,240
1,000,000    9,884,992 18,673,532 18,951,425 18,951,425   20,000,000
```

The "worst" column was measured on a constructed input (each merge's runs take alternate elements of the sorted order, so no merge can finish early) and equals the closed form in every row. Three things stand out. First, merge sort is **almost insensitive to the input**: for n = 1,000,000 the random input costs 98.5% of the worst case and even sorted input costs 52%, so it neither has a catastrophic input nor a big reward for helpful ones. Second, n⌈lg n⌉ is an upper bound that overestimates when n is not a power of two (for n = 1,000, 10,000 against 8,977). Third, at n = 1,024 = 2¹⁰ the sorted input costs exactly (n/2)·lg n = 5,120.

Merge sort's costs in other resources: it needs an auxiliary array of n elements (**O(n) extra space**), it is **stable** (Section 4), and its access pattern is sequential, which is why it is the basis of external sorting and of the stable object sort in Java (`Arrays.sort(Object[])` uses TimSort, a merge sort that first finds already-sorted runs, so it needs only about n comparisons on sorted input). A bottom-up variant (merge runs of 1, then 2, then 4, …) avoids recursion and does the same merges.

Three variations are worth knowing because they show how general the idea is. *Why not merge in place?* Merging two adjacent runs without an auxiliary array is possible, but the known in-place merges are far more complicated and slower by a large constant, so in practice we pay for n extra cells and keep the simple algorithm. *Merging linked lists* needs no auxiliary array at all, because the merge only relinks nodes, which is why merge sort is the usual sort for linked lists (L03's lists have no random access, which rules out quicksort's partition and heap sort). *Counting inversions as a by-product*: when the merge takes an element from the right run while k elements remain in the left run, that right element is smaller than all k of them, and these are exactly k inversions. Adding up k at every such step counts all the inversions of the input in O(n log n), instead of the Θ(n²) of checking every pair; the repository's [variations page](../../../../03_Algorithms/02b_Sorting_Advanced/04_sorting_algorithm_variations.md) shows this modification, and its Java code agrees with a brute-force count on 300 random arrays with duplicates. Finally, the **n⌈lg n⌉ bound does not use the input at all**: that is both merge sort's strength (no bad inputs, so no adversary can slow it down) and its weakness (no good inputs either, which TimSort fixes by detecting runs).

---

🔬 **Section Challenge — Counting the simple sorts and merge sort**

**Challenge 1 (Calculation):** An array holds 1, 2, …, 999 followed by 0 (sorted except for one element at the end). How many comparisons does insertion sort make? How many does selection sort make? Compare with the sorted array.

<details><summary>Answer</summary>

Insertion sort: each of the elements at positions 1 to 998 is compared once with its predecessor and stays (998 comparisons); the final 0 is compared with all 999 predecessors and slides to the front (999 comparisons, which are exactly its 999 inversions, with no extra comparison because it reaches the front). Total **1,997** (checked by running the algorithm). That is twice the sorted-array cost of 999, though the array is "almost sorted": a single misplaced element is cheap, but a *far-travelling* element costs a comparison per position travelled. Selection sort makes **499,500** comparisons regardless, as shown in the first table.

</details>

**Challenge 2 (Calculation):** Use the recurrence to compute W(3), W(5) and W(6), and check W(5) against the table's formula.

<details><summary>Answer</summary>

W(2) = 0 + 0 + 1 = 1. W(3) = W(1) + W(2) + 2 = 0 + 1 + 2 = **3**. W(4) = 2·W(2) + 3 = 5. W(5) = W(2) + W(3) + 4 = 1 + 3 + 4 = **8**. W(6) = 2·W(3) + 5 = **11**. Formula for n = 5: ⌈lg 5⌉ = 3, so 5·3 − 8 + 1 = 8, equal. These are the "merge sort worst" values that the exhaustive search in Section 5 compares with the best possible: for n = 5 and n = 6 merge sort's worst case (8 and 11) is **one more** than the optimum (7 and 10).

</details>

---

## 4. Stability

Records usually have more than one field. Suppose a list of employees is sorted by name, and now you sort it by department. A stable sort keeps employees within each department in name order; an unstable one may scramble them, and the earlier sort was wasted. Stability is what makes **multi-key sorting by repeated sorting** work: sort by the least significant key first, then by the next, and each later sort preserves the work of the earlier ones. L07's radix sort is exactly this idea.

Which of our algorithms are stable? The demo sorts five records, written as key and label, `2a 1b 2c 1d 2e`, by the digit only:

```text
== 3. stability (sort by the digit only) ==
input            : 2a 1b 2c 1d 2e
selection sort   : 1b 1d 2c 2a 2e
insertion sort   : 1b 1d 2a 2c 2e
merge, take right only if strictly smaller : 1b 1d 2a 2c 2e
merge, take left only if strictly smaller  : 1d 1b 2e 2c 2a
```

- **Selection sort is not stable.** The first swap moves `1b` to the front by exchanging it with `2a`, which jumps over `2c`; the output has `2c` before `2a`. A swap moves an element a long distance past equal keys.
- **Insertion sort is stable** as written: an element slides left past *strictly larger* keys only (`key < a[j]`), so it stops behind equal keys and never passes them.
- **Merge sort is stable if the merge prefers the left run on ties**: the right element is taken only if it is *strictly* smaller. The last row is the classic bug: taking the left element only if it is strictly smaller means that, on a tie, the right element goes first, and the equal records come out in **reverse** order of their runs.

To see why a stable sort is a *tool* and not a nicety, sort six records by two keys. First sort by the secondary key (name), then **stably** by the primary key (department): within every department the names stay in order, because the second sort never reorders records it considers equal. Do the two sorts in the opposite order, or use an unstable second sort, and the names inside a department come out in an arbitrary order. This least-significant-key-first scheme is the entire idea of radix sort in L07, where each pass is a stable sort on one digit. It is also why Java's `Arrays.sort` for objects is documented as stable, while the sort for primitive `int` arrays need not be: two equal `int` values are indistinguishable, so no one can observe the order in which they leave.

That bug is a single character (`<` against `<=`, or a swapped argument), is invisible on inputs without duplicates, and yields perfectly sorted output, so ordinary correctness tests pass. The lab grader catches it by giving each record its input position and checking, for equal keys, that positions increase. Stability does not come for free in quicksort and heap sort (L07), which move elements across long distances. If you need stability from an unstable sort there is a standard fix: sort pairs (key, original position) and break ties on the position, at the price of n extra integers. The repository's [common-mistakes list](../../../../03_Algorithms/02a_Sorting_Fundamentals/04_quick_sort.md#when-sorting-breaks) shows what silent reordering looks like in a multi-key sort.

---

🔬 **Section Challenge — Stability**

**Challenge 3 (Debug):** A colleague changes `less(a[j], a[i]) ? a[j++] : a[i++]` to `less(a[i], a[j]) ? a[i++] : a[j++]` "to make it read left to right". The unit tests, which sort arrays of distinct integers, still pass. What is wrong, and what input exposes it?

<details><summary>Answer</summary>

The two expressions agree whenever `a[i] != a[j]`. When the keys are **equal**, the original takes the left element (`less(a[j], a[i])` is false), the new version takes the right one (`less(a[i], a[j])` is false). The output is still sorted, but equal keys now leave in reverse run order, so the sort is no longer stable. Any input with duplicate keys and distinguishable records exposes it, for example the five records of the demo (last row of the table above); inputs of distinct integers cannot, because no two records are equal. The grader's `dups` and `equal` inputs carry the original position in each record and catch it.

</details>

**Challenge 4 (Design):** Name two ways to make selection sort stable, and say what each costs.

<details><summary>Answer</summary>

(1) Instead of swapping the minimum into position i, **shift**: remove the minimum and move the elements in between one place right (a rotation), then place it at i. Equal keys never pass each other. Cost: up to n moves per round instead of one, so Θ(n²) element moves instead of n − 1 swaps, while the comparison count is unchanged. (2) Sort the pairs (key, original index) and use the index to break ties; the result is stable for the original order. Cost: n extra integers and a slightly more expensive comparison. In both cases selection sort's remaining selling point, few writes, is lost.

</details>

---

## 5. Why n log n is the best a comparison sort can do

Merge sort uses about n lg n comparisons. Could a cleverer algorithm do much better, say 10n? The answer is no, and the proof is one of the most elegant in the course: it needs no knowledge of any particular algorithm.

Think of the algorithm as playing Twenty Questions against an adversary who has secretly chosen one of the n! orderings. Each answer carries at most one bit of information, since the answer is yes or no. To single out one ordering among n! the algorithm must collect lg n! bits, so it needs at least that many questions. The proof below makes this intuition exact; the quantity lg n! is the **information-theoretic minimum**. For n = 10⁶ it is about 18.5 million comparisons, roughly 18.5 per element, which is also what the 1,000,000-row of the merge sort table shows is nearly attained.

**The model.** A comparison sort, for inputs of one fixed size n, is a program whose only access to the keys is "compare `a[i]` with `a[j]` and branch". Unroll everything it does into a tree. Each internal node is one comparison and has two children, one for each outcome (for now assume distinct keys). Each path from the root records the answers received so far, and each leaf is a point where the algorithm stops and outputs a permutation: "the sorted order is position 3, then 1, then 2". The number of comparisons the algorithm makes on an input is the length of the path that input follows; the worst case over all inputs is the **height** of the tree.

Here is the tree for n = 3 that the demo implements and runs on all six permutations (a node asks "is x < y?", left is yes):

```mermaid
flowchart TD
    R["a < b ?"]
    R -->|"yes"| Y1["b < c ?"]
    R -->|"no"| N1["a < c ?"]
    Y1 -->|"yes"| L1["a b c"]
    Y1 -->|"no"| Y2["a < c ?"]
    Y2 -->|"yes"| L2["a c b"]
    Y2 -->|"no"| L3["c a b"]
    N1 -->|"yes"| L4["b a c"]
    N1 -->|"no"| N2["b < c ?"]
    N2 -->|"yes"| L5["b c a"]
    N2 -->|"no"| L6["c b a"]
```

**How to read this diagram.** Start at the root and answer each question about the three input values `a`, `b`, `c`; the leaf you reach is the sorted order of the three. The six leaves are the six permutations of three elements, and no two inputs with different sorted orders can share a leaf, because a leaf prints a single answer. The thing to notice is that the deepest leaves are three comparisons down and the shallowest two, matching the demo's output (inputs 012 and 102 need two comparisons, the other four need three): **a tree with six leaves cannot have height two, because a binary tree of height 2 has at most 2² = 4 leaves.**

That is the proof for n = 3; the general argument is the same counting.

**Theorem.** Every comparison sort needs at least ⌈lg n!⌉ comparisons in the worst case, and lg n! = n lg n − Θ(n); in particular it is Ω(n log n).

*Proof.* (1) *The tree needs at least n! leaves.* If two different input orderings reached the same leaf, the algorithm would output the same permutation for both, but each ordering has exactly one correct output permutation (for distinct keys), so one of the two outputs would be wrong. There are n! orderings, so there are at least n! leaves. (2) *A binary tree of height h has at most 2^h leaves*, since each level at most doubles the number of nodes. (3) So 2^h ≥ n!, i.e. **h ≥ lg n!**, and the worst case is the height. (4) *Estimate lg n!.* From e^n = Σₖ nᵏ/k! ≥ nⁿ/n! (one term of the series), n! ≥ (n/e)ⁿ, hence lg n! ≥ n lg n − n lg e ≈ n lg n − 1.4427 n. Alternatively, at least n/2 of the factors in n! = n(n−1)⋯1 are ≥ n/2, so n! ≥ (n/2)^(n/2) and lg n! ≥ (n/2) lg(n/2), which is already Ω(n log n) without Stirling. ∎

**How big is lg n! really?** Three estimates, checked for n = 1,000, where the exact value is lg 1000! = 8,529.4. The crude bound (n/2) lg(n/2) gives 4,483, which has the right growth rate but only about half the size. The bound n lg n − n lg e from n! ≥ (n/e)ⁿ gives 8,523.1, within 0.1% of the truth. For n = 10⁶ the same two estimates give 9.5 million and 18,488,874 against an exact 18,488,885 (rounded up). The second estimate is the one to remember: **lg n! ≈ n lg n − 1.44 n**. It also explains why merge sort's measured counts are so close to the floor: n⌈lg n⌉ − 2^⌈lg n⌉ + 1 has the same leading term n lg n, and differs from the floor only in the linear term.

Duplicates cannot help the algorithm: the permutations of *distinct* keys are a subset of all possible inputs, and the argument applies to that subset. Redundant comparisons only make the tree taller. Randomisation does not help either: a randomised comparison sort is a probability distribution over such trees, and its *expected* number of comparisons on a random input is at least the **average** leaf depth, which for a binary tree with L leaves is at least lg L (Sheet 3, Exercise 7 proves it). So both the worst case and the average case are bounded below by about n lg n − 1.44n. The lab grader uses this fact in reverse: a correct, honestly counted sort of 1,000 distinct keys *must* make at least ⌈lg 1000!⌉ = 8,530 comparisons, so a count below that means your algorithm is comparing without going through the counter.

```mermaid
flowchart LR
    A["Any comparison sort, fixed n"] --> B["Unrolls into a binary tree: node = one comparison"]
    B --> C["Needs a distinct leaf for each of the n! orderings"]
    C --> D["Height h: at most 2 to the h leaves"]
    D --> E["2 to the h is at least n!, so h is at least lg of n!"]
    E --> F["lg of n! is n lg n minus 1.44 n, which is Omega of n log n"]
```

**How to read this diagram.** Follow the boxes left to right: one chain of consequences, each box implied by the one before. The assumption is only in the first box (the algorithm learns about the order by comparisons, and nothing else); the second box turns it into a tree, the third uses the fact that different orderings need different answers, and the last two are arithmetic. The thing to notice is that the conclusion does not mention any algorithm: **it is a statement about the information available, which is why no cleverness inside the comparisons can beat it.**

How tight is the bound for small n? The demo does an **exhaustive search**: for each n it enumerates all n! orderings and finds the smallest d such that some decision tree of height d separates all of them (trying every possible comparison at every node, with memoisation). The result is the true optimum:

```text
== 5. minimum worst-case comparisons by exhaustive search vs the information bound ==
 n       n!  ceil(log2 n!) best possible (search) merge sort worst
 2        2              1                  1              1
 3        6              3                  3              3
 4       24              5                  5              5
 5      120              7                  7              8
 6      720             10                 10             11
```

For n ≤ 6 the information bound ⌈lg n!⌉ is exactly achievable, which shows the counting argument can be tight. The last column is merge sort's worst case from Section 3: it is optimal for n ≤ 4 but **not exactly optimal** from n = 5 on. "Asymptotically optimal" means W(n) = Θ(n log n), not that no algorithm can save a few comparisons. At n = 1,000 the numbers are ⌈lg 1000!⌉ = 8,530 against merge sort's 8,977 (5% above); at n = 10⁶ they are 18,488,885 against 18,951,425 (2.5% above).

**Typical errors when this proof is written down.** (1) Saying "the tree has n! leaves, so its height is n!": height is the *logarithm* of the number of leaves, not the number. (2) Dividing by something: the bound is lg n!, not (lg n)!, and not n lg n exactly; the proof shows Ω(n log n), and the sharper statement n lg n − 1.44n is a lower bound on the count, not a formula for it. (3) Forgetting why the leaves must be distinct: it is the correctness of the *output*, not the algorithm's efficiency, that forces one leaf per permutation. (4) Applying the bound to an algorithm that does arithmetic on keys or uses them as indices, which leaves the model. (5) Claiming the bound for the average case without noting that the proof of the average case needs the extra fact about average leaf depth (Sheet 3, Exercise 7); the worst-case argument alone does not give it.

### What the theorem does not say

- It does **not** say sorting takes n log n *time*. It bounds comparisons. An algorithm that learns more than one bit per step by using the *values* of the keys, such as indexing an array by a key, is outside the model. L07 sorts n integers in O(n) array operations that way.
- It does **not** say every input costs n log n: insertion sort needs n − 1 comparisons on sorted input, and TimSort exploits such structure. The bound is for the worst case (and, as shown, the average case).
- It does **not** apply to problems with fewer outcomes. Finding the minimum has only n possible answers, so the same argument only gives Ω(log n), and the true cost, n − 1 comparisons, needs a different argument. *Sorting* is hard because it has n! outcomes.
- "A lower bound is a statement about a *model*": change the allowed operations and the floor moves. The repository's [decision-tree section](../../../../03_Algorithms/02b_Sorting_Advanced/01_university_proof_corner.md#why-no-comparison-sort-can-beat-n-log-n--building-the-floor-from-scratch) and the [comparison-model section of the lower-bounds chapter](../../../../02_Data_Structures/A3_DS_Lower_Bounds/01_why_ds_lower_bounds_are_harder.md#2-comparison-model--bst-sorted-array-and-heap-lower-bounds) tell the same story in a different voice; read one of them after this section.

---

🔬 **Section Challenge — The lower bound**

**Challenge 5 (Proof):** Show that no comparison sort can sort every array of 4 elements in 4 comparisons, but that 5 might suffice. How many comparisons does the information bound give for 8 elements?

<details><summary>Answer</summary>

With 4 comparisons the tree has height 4 and at most 2⁴ = 16 leaves, but there are 4! = 24 orderings that need distinct leaves, and 24 > 16, so it is impossible. With 5 comparisons the capacity is 32 ≥ 24, so the argument does not rule it out, and the exhaustive search in the table confirms that 5 suffice. For n = 8: 8! = 40,320 and lg 40,320 = 15.3, so at least **16** comparisons are needed in the worst case (the demo's formula for merge sort's worst case gives 17 for n = 8, so merge sort is one above the information bound there).

</details>

**Challenge 6 (Reasoning):** (a) A teammate says "your lower bound proves that sorting 1,000,000 integers between 0 and 999 needs about 18 million operations." Is that right? (b) Why does the argument fail if the algorithm may inspect the key's bits?

<details><summary>Answer</summary>

(a) No. The theorem bounds the number of *comparisons* a comparison-only algorithm makes; with 10⁶ numbers in a range of 1,000 the counting sort of L07 needs about 3·10⁶ array operations and no comparison at all. The ⌈lg n!⌉ comparisons (≈ 18.5 million) are the floor only for algorithms restricted to the model. (b) The proof's second step says a *comparison* has two outcomes and so can at most halve the set of remaining candidate orderings. An operation such as "use the key as an array index" has as many outcomes as the array has cells, so one step can split the candidates many ways and the tree is no longer binary; the bound 2^h ≥ n! becomes (branching factor)^h ≥ n!, which only forces h ≥ lg n!/lg(branching factor).

</details>

---

## 6. What goes wrong in practice

Which of the algorithms of this lecture would you reach for? Use **insertion sort** when n is small (a few dozen elements) or the input is known to be nearly sorted, because its cost is n − 1 plus the number of inversions and it has almost no overhead. Use **merge sort** when you need a *stable* result, a guaranteed n lg n bound regardless of input, a linked list, or data that does not fit in memory (merge sequential runs from disk). Do not use selection or bubble sort except to teach; selection sort is useful only where writes are very expensive. The next lecture adds quicksort, which wins on raw speed in memory at the price of an unlucky worst case and instability, and heap sort, which guarantees n lg n with no extra space and also gives up stability.

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Output sorted, but records with equal keys appear in a different order than before | Unstable algorithm, or `<` and `<=` swapped in the merge | Carry the original position in every test record and check that it increases within equal keys | Prefer the left run on ties; sort (key, position) pairs if the algorithm is inherently unstable |
| Merge sort allocates an array at every recursive call and is slow | `new int[...]` inside `sort` instead of one shared `aux` | Count allocations, or read the stack in a profiler | Allocate `aux` once in the caller and pass it down |
| `ArrayIndexOutOfBounds` or a lost element at run boundaries | Off-by-one between closed `[lo, hi]` and half-open `[lo, hi)` ranges, or `(lo + hi) / 2` overflow for huge arrays | Test sizes 0, 1, 2, 3 and odd sizes | Use half-open ranges and `lo + (hi - lo) / 2` |
| Insertion sort is "fast in tests" and slow in production | The tests used sorted or nearly sorted data | Count comparisons on reversed and random input, not only on the data at hand | Use it only for small arrays, or where the disorder is known to be small |
| "My sort uses fewer than n log n comparisons on random input" | Comparisons not going through the counter, or a bug that skips elements | Compare the count with ⌈lg n!⌉; verify that the output is a permutation of the input | Route every comparison through one method; test correctness separately from counts |
| Comparator inconsistent, so sort throws or misorders | `compare` returns `a - b` and overflows, or is not transitive | Test with extreme values (`Integer.MIN_VALUE`) | Use `Integer.compare(a, b)` and keep the comparator a total order |

**A checklist for the exam.** From this lecture you should be able to do each of the following without notes: count the comparisons insertion and selection sort make on a given small array; merge two runs and say how many comparisons the merge took; write the recurrence for a merge-sort variant (for example, splitting into three parts) and bound it by the level argument; say whether a given sort is stable and give a three-record example if it is not; compute ⌈lg n!⌉ for a small n and state what it means; and explain in five sentences why no comparison sort can do better than n lg n − 1.44n. Sheet 3, Exercises 1 to 5 and 7 practise exactly these.

## 7. Summary

- Comparison sorts are measured by **counted comparisons**. Selection sort always makes n(n−1)/2; insertion sort makes about (inversions + n − 1), from n−1 to n(n−1)/2; bubble sort is Θ(n²) on random input.
- **Merge sort** splits, sorts both halves recursively, and merges in at most n − 1 comparisons; its worst case obeys W(n) = W(⌊n/2⌋) + W(⌈n/2⌉) + n − 1 ≤ n⌈lg n⌉ and it needs O(n) extra space. It is almost insensitive to input order.
- **Stability** (equal keys keep their order) is what makes sorting by several keys in turn work. Insertion and merge sort are stable (merge only if ties go left); selection sort is not. The classic bug is one comparison operator.
- **Every comparison sort needs at least ⌈lg n!⌉ = n lg n − Θ(n) comparisons**, from a decision tree with n! leaves and height h ≥ lg n!. Merge sort is within a few percent of it; for n ≤ 6 the bound is exactly attainable; the bound says nothing about algorithms that use key values.

**Next:** L07 sorts in place with quicksort (and shows why its worst case matters), heap sort, selects the k-th smallest element in expected linear time, and then breaks the lower bound legally with counting sort and radix sort.

## Reading

- algs4 §2.1 *Elementary Sorts* and §2.2 *Mergesort* (read before Lab 3).
- ODS Ch 11 *Sorting Algorithms* (read before Sheet 3).

Section numbers and chapter titles come from the syllabus, which checked them against each book's own table of contents; the explanations in this lecture are this course's own, not the books'. The repository sections linked above were verified for this lecture: their Java code was compiled with JDK 8 and tested against `Arrays.sort`, and corrections were made where claims were wrong.
