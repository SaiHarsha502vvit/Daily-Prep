> **Navigation**: [← B2-ADS syllabus](../README.md) · Weeks 6–7 · Lectures: [L06](../lectures/L06_Sorting_I_Merge_Sort_And_The_Lower_Bound.md), [L07](../lectures/L07_Sorting_II_Quicksort_Heapsort_Selection_Radix.md) · Lab: [Lab 3](../labs/LAB3_Sorting_And_Selection.md)

# Exercise Sheet 3 — Sorting and Selection

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md); outcome 4 is "implement and analyse merge sort, quicksort, heap sort and radix sort, prove the Ω(n log n) bound, and select the k-th smallest in expected linear time", outcome 1 is analysis in the RAM model, outcome 10 is comparing by counted operations) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Every number in a solution was reproduced by running code: the counts for the hand traces by [`../labs/lab3/sheet3_check.py`](../labs/lab3/sheet3_check.py) (run `python sheet3_check.py`; it prints one line per exercise and ends with `all sheet 3 answers reproduced`), and the larger counts by the demos [`DemoL06.java`](../labs/lab3/DemoL06.java) and [`DemoL07.java`](../labs/lab3/DemoL07.java).

---

## Exercise 1 ★ — Counting the simple sorts (outcome 1; L06)

Sort `5 2 4 6 1 3` ascending. (a) How many comparisons do insertion sort, selection sort and bubble sort (with the early-exit check) make? (b) How many inversions does the array have, and how does that number explain the insertion-sort count? (c) What are the three counts for the sorted array `1 2 3 4 5 6`?

<details><summary>Solution</summary>

(a) **Insertion 12, selection 15, bubble 15.** Selection sort always makes n(n−1)/2 = 15. Bubble sort needs all 5 passes (the array is far from sorted: the element `1` moves left one place per pass), so it makes 5 + 4 + 3 + 2 + 1 = 15.

(b) The inversions are (5,2), (5,4), (5,1), (5,3), (4,1), (4,3), (2,1), (6,1), (6,3): **9**. Insertion sort makes (inversions) + (n − 1) − (elements that reach the front): the elements `2` and `1` slide all the way to position 0, so 9 + 5 − 2 = **12**.

(c) Sorted input: insertion **5**, selection **15**, bubble **5** (one pass, no swap, stop).

**Grading.** Full: all nine counts, with the inversion accounting in (b). Partial: seven or eight of the counts right, or counts right without the explanation. None: n² or n log n given as an answer to a request for an exact count.

</details>

## Exercise 2 ★ — Merging and merge sort by hand (outcome 4; L06)

(a) Merge the sorted runs `2 7 9 14` and `1 8 10 11 15` with the standard merge and count the comparisons. (b) Give two sorted runs of sizes 4 and 5 for which the merge needs only the minimum number of comparisons, and say what that minimum is. (c) Sort `6 2 9 4 1 8 3 5` with top-down merge sort (split in the middle), listing each merge and its comparison count. What is the total? (d) How many would the sorted array `1 2 … 8` need?

<details><summary>Solution</summary>

(a) Result `1 2 7 8 9 10 11 14 15`, **8 comparisons** = p + q − 1 with p = 4, q = 5: the runs interleave so neither is exhausted early, and only the last element is placed for free. (b) The minimum is min(p, q) = **4**: put all of one run before the other, e.g. `1 2 3 4` and `5 6 7 8 9`: each of 1, 2, 3, 4 is compared once with 5, and then the left run is exhausted.

(c) The merges, in the order the algorithm performs them (positions are 0-based half-open): `[0,2)` → `2 6` (1 comparison); `[2,4)` → `4 9` (1); `[0,4)` → `2 4 6 9` (3); `[4,6)` → `1 8` (1); `[6,8)` → `3 5` (1); `[4,8)` → `1 3 5 8` (3); `[0,8)` → `1 2 3 4 5 6 8 9` (7). Total 1 + 1 + 3 + 1 + 1 + 3 + 7 = **17**, which is the worst case for n = 8 (the closed form n⌈lg n⌉ − 2^⌈lg n⌉ + 1 = 17). (d) The sorted array needs **12**: each merge ends when the left run is exhausted, after min(p, q) comparisons (1 + 1 + 1 + 1 + 2 + 2 + 4 = 12).

**Grading.** Full: (a) to (d) with the three-way reading "p + q − 1 maximum, min(p, q) minimum". Partial: (c) right in total but the individual merges not listed. None: the number of comparisons given as n log n without counting.

</details>

## Exercise 3 ★★ — Which sorts are stable? (outcome 4; L06, L07)

For each of the following, say whether it is stable, and if not give a smallest counterexample using records written as key and label: (a) insertion sort that shifts while `key < a[j]`; (b) selection sort that swaps the minimum into place; (c) merge sort whose merge takes the right element only if it is *strictly smaller*; (d) merge sort whose merge takes the *left* element only if it is strictly smaller; (e) quicksort with Lomuto partitioning (last element as pivot); (f) heap sort.

<details><summary>Solution</summary>

(a) **Stable**: the element slides past strictly larger keys only, so it stops behind equal keys. (b) **Not stable**: `2a 2b 1c` becomes `1c 2b 2a` (the first swap moves `2a` past `2b`). (c) **Stable**: on a tie the left (earlier) element goes first. (d) **Not stable**: on a tie the right element goes first, so equal keys that come from different runs are reversed; the smallest example is `2a 2b` (two runs of one element each), which becomes `2b 2a`. (e) **Not stable**: for `1a 1b` nothing is smaller than the pivot `1b`, so the last swap carries it to the front, and the output is `1b 1a`. (f) **Not stable**: `2a 2b` is a valid heap, the maximum `2a` is swapped to the end, and the result is `2b 2a`. All counterexamples were checked by running the algorithms.

**Grading.** Full: six correct verdicts with a valid counterexample for each unstable one. Partial: verdicts right, one or two counterexamples missing or not actually breaking the algorithm. None: "quicksort is stable because it is a divide-and-conquer sort", or claiming selection sort is stable.

</details>

## Exercise 4 ★★ — An unbalanced split (outcome 1; L06, L07)

A sorting algorithm splits n elements into parts of sizes n/3 and 2n/3, sorts both recursively, and combines them with at most n − 1 comparisons, so T(n) ≤ T(n/3) + T(2n/3) + n − 1 and T(x) = 0 for x ≤ 1 (treat the sizes as real numbers; ignore rounding). (a) Show that T(n) ≤ n·⌈log_{3/2} n⌉. (b) Express the bound as a multiple of n lg n. (c) What multiple would a 1 : 9 split (n/10 and 9n/10) give? What does this say about quicksort whose pivot always lands in the middle third of the ranks?

<details><summary>Solution</summary>

(a) Look at the recursion tree. The subproblems at one depth are disjoint parts of the original n elements, so their sizes add up to at most n, and the work of a call is at most its size, so **each depth costs at most n**. A subproblem at depth d has size at most (2/3)^d · n, and the recursion stops at size ≤ 1, so the depth is at most ⌈log_{3/2} n⌉. Therefore T(n) ≤ n·⌈log_{3/2} n⌉. (b) Since log_{3/2} n = lg n / lg(3/2) and 1/lg(3/2) = 1.7095, the bound is about **1.71 · n lg n**, at most 1.71 times the cost of perfectly balanced splitting. (c) For 1 : 9 the longest path shrinks by a factor 9/10 per level, so the depth is ⌈log_{10/9} n⌉ = lg n / lg(10/9) and 1/lg(10/9) = **6.58**, giving about 6.58 n lg n. Both are Θ(n log n): **any split with a constant ratio costs n log n**; only the constant changes. This is why quicksort needs a pivot in the middle *third* (or any fixed fraction) of the ranks at most levels, not the exact median, and why random pivots, which land there with probability 1/3, work.

**Grading.** Full: the per-level argument with the decreasing sizes, the multiple 1.71 and 6.58, and the conclusion about constant ratios. Partial: right depth but no justification that a level costs at most n. None: a guess of "n log n" without a bound on the depth.

</details>

## Exercise 5 ★★ — Numbers from the lower bound (outcome 4; L06)

(a) What is the smallest number of comparisons a comparison sort could possibly need in the worst case to sort 7 elements, according to the decision-tree bound? Show that 12 is impossible. (b) Merge sort's worst case for n = 7 is W(7). Compute it and compare. (c) Give ⌈lg n!⌉ for n = 4, 5, 8, 10 and the merge sort worst cases for 8 and 10. (d) For n = 1,000 the bound is 8,530 and merge sort's worst case 8,977. In which sense is merge sort then "optimal"?

<details><summary>Solution</summary>

(a) 7! = 5,040 orderings need distinct leaves; a tree of height 12 has at most 2¹² = 4,096 < 5,040 leaves, so **12 comparisons cannot suffice**; 2¹³ = 8,192 ≥ 5,040, so the bound is **13**. (b) W(7) = W(3) + W(4) + 6 = 3 + 5 + 6 = **14**, one above the bound. (c) ⌈lg 4!⌉ = **5**, ⌈lg 5!⌉ = **7**, ⌈lg 8!⌉ = **16**, ⌈lg 10!⌉ = **22**; merge sort's worst case is **17** for n = 8 and **25** for n = 10. (d) It is 5% above the bound (8,977 / 8,530 = 1.05): **asymptotically optimal**, meaning W(n) = Θ(n log n) and both have the same leading term n lg n; it is not exactly optimal, and for n = 5 the gap is already visible (8 against 7).

**Grading.** Full: all parts, with the leaf-counting argument in (a). Partial: numbers right without the argument for (a), or (d) answered with "it matches the bound exactly". None: stating the bound as n log n without the factorial.

</details>

## Exercise 6 ★★ — Expected comparisons of randomised quicksort for n = 5 (outcome 4; L07)

(a) Using the recurrence C(n) = (n − 1) + (2/n)(C(0) + C(1) + … + C(n−1)) with C(0) = C(1) = 0, compute C(5). (b) Compute it again as the sum over pairs of 2/(j − i + 1), grouping the pairs by distance. (c) Check the closed form 2(n+1)H(n) − 4n.

<details><summary>Solution</summary>

(a) C(2) = 1; C(3) = 2 + (2/3)(0 + 0 + 1) = 8/3; C(4) = 3 + (1/2)(0 + 0 + 1 + 8/3) = 29/6; C(5) = 4 + (2/5)(0 + 0 + 1 + 8/3 + 29/6) = 4 + (2/5)(1 + 16/6 + 29/6) = 4 + (2/5)(51/6) = 4 + 17/5 = **37/5 = 7.4**. (b) Pairs at distance 1 (four pairs, j − i + 1 = 2): probability 1 each, total 4. Distance 2 (three pairs, probability 2/3): total 2. Distance 3 (two pairs, probability 1/2): total 1. Distance 4 (one pair, probability 2/5): 2/5. Sum 4 + 2 + 1 + 2/5 = **7.4**. (c) H(5) = 137/60, so 2·6·137/60 − 20 = 1644/60 − 20 = 27.4 − 20 = **7.4**. All three agree.

**Grading.** Full: all three methods give 37/5. Partial: one method correct and one arithmetic slip in another. None: using n lg n or 2n ln n directly as the "expected" value for n = 5.

</details>

## Exercise 7 ★★★ — The average case of the lower bound (outcome 4; L06)

Let a binary tree have L leaves, with every internal node having two children, and let D be the sum of the depths of its leaves. (a) Prove D ≥ L lg L. (b) A comparison sort is run on all n! orderings of distinct keys, each equally likely. Conclude a lower bound on the *average* number of comparisons.

<details><summary>Solution</summary>

(a) By strong induction on L. For L = 1 the single leaf has depth 0 and L lg L = 0. For L ≥ 2 the root has two subtrees with a and b = L − a leaves (a, b ≥ 1), and every leaf is one level deeper in the whole tree than in its subtree, so D = D₁ + D₂ + L. By the hypothesis D ≥ a lg a + b lg b + L. The function f(x) = x lg x is convex, so a lg a + b lg b ≥ 2 f((a + b)/2) = L lg(L/2) = L lg L − L (the average of f at a and b is at least f at their mean). Therefore D ≥ L lg L − L + L = **L lg L**. (b) The decision tree of the algorithm restricted to the n! orderings reached has at least n! leaves, and the number of comparisons on an input is its leaf's depth. Removing branches no input reaches does not increase any depth, so the sum of depths over the n! inputs is at least n! lg n!, and the average is at least **lg n!**, which is n lg n − Θ(n). So even the *average* case of any comparison sort cannot beat n lg n − 1.44n, and randomised algorithms (distributions over trees) are bound as well.

**Grading.** Full: induction with the convexity step stated, and the pruning remark in (b). Partial: the right idea (balanced trees minimise depth) but the convexity step is asserted without justification. None: using "height ≥ lg L" for the average, which only bounds the worst leaf.

</details>

## Exercise 8 ★★ — Quickselect by hand (outcome 4; L07)

Find the sixth smallest element (k = 5 in 0-based ranks) of `7 2 9 4 4 1 8 4` with quickselect and three-way partitioning. Use as pivot values, in this order, 4, then 9, then 8 (assume the random choices happen to give these). Show the array after each partition, say which side you continue in, and count comparisons (one per element of the current part, including the pivot itself).

<details><summary>Solution</summary>

Partition 1 on positions 0–7 with pivot 4: result `2 1 4 4 4 8 9 7`; the elements less than 4 occupy positions 0–1, the block equal to 4 positions 2–4, the larger ones positions 5–7; **8 comparisons**. Rank 5 lies above the equal block, so continue with positions 5–7 (`8 9 7`). Partition 2, pivot 9: result `8 7 9` (array `2 1 4 4 4 8 7 9`), the equal block is position 7 alone; **3 comparisons**. Rank 5 is below the block, so continue with positions 5–6 (`8 7`). Partition 3, pivot 8: result `7 8` (array `2 1 4 4 4 7 8 9`), the equal block is position 6; **2 comparisons**. Rank 5 is below the block and the range is one element, position 5, which holds **7**. Total **13** comparisons. Check: the sorted array is `1 2 4 4 4 7 8 9`, whose element at position 5 is 7. Sorting the array fully with the same method would need more comparisons than this selection in expectation (about 2n ln n against about 3.4n for the median).

**Grading.** Full: correct arrays after each partition, correct side chosen each time, answer 7. Partial: right answer with errors in the traces, or counting only n − 1 per partition (acceptable if stated). None: sorting the whole array and reading position 5.

</details>

## Exercise 9 ★★ — Heap sort by hand (outcome 4; L07)

Run heap sort (max-heap, bottom-up build, `siftDown` as in L07) on `4 10 3 5 1`. Show the array after the build and after each of the four extractions, and count comparisons (two per level when a node has two children, one when it has one child). Then show that heap sort is not stable.

<details><summary>Solution</summary>

Build: the nodes with children are positions 1 and 0. `siftDown(1)`: children 5 and 1, the larger is 5 > 10? No, 10 ≥ 5: 2 comparisons, no swap. `siftDown(0)`: children 10 and 3, larger 10 > 4, swap: array `10 4 3 5 1`; now at position 1 children 5 and 1, 5 > 4, swap: `10 5 3 4 1`; at position 3 no children. Comparisons for this node: 2 + 2 = 4, plus 2 for the first node = **6**; heap `10 5 3 4 1`. Extractions (swap the root with the last cell of the heap, then sift the new root down inside the shortened heap): first swap gives `1 5 3 4 | 10`, and the sift ends with `5 4 3 1 | 10` after 3 comparisons; second swap gives `1 4 3 | 5 10`, sift to `4 1 3 | 5 10`, 2 comparisons; third swap gives `3 1 | 4 5 10`, 1 comparison, no move; the last swap gives `1 | 3 4 5 10`, 0 comparisons. Total 6 + 3 + 2 + 1 + 0 = **12**, final `1 3 4 5 10`. Instability: `2a 2b` is a valid heap (no child strictly larger), then the maximum `2a` is swapped to the last position, giving `2b 2a`.

**Grading.** Full: all five arrays and a total of 12 (or a stated alternative counting convention applied consistently), plus the instability example. Partial: correct arrays, wrong count, or the example missing. None: sorting the array without following the heap structure.

</details>

## Exercise 10 ★★★ — Counting sort and the choice of radix (outcome 4; L07)

(a) Run counting sort on the keys `4 2 2 8 3 3 1` (k = 9, keys 0 to 8). Give the array of first-slot indices after the prefix sums and the output. (b) You must sort n = 2²⁰ records with 64-bit keys by LSD radix sort with r bits per pass, cost d(3n + 2^r) with d = ⌈64/r⌉. Compute the cost for r = 8, 11, 16 and 22 and choose. (c) If the keys were only 20 bits wide, what would plain counting sort cost? (d) Explain in two sentences why an *unstable* middle pass makes LSD radix sort wrong, using the keys `21 11 22 12`.

<details><summary>Solution</summary>

(a) After the prefix sums the first output slot of key v is the number of smaller keys: for v = 0 … 8 it is `0 0 1 3 5 6 6 6 6` (key 1 starts at slot 0, key 2 at slot 1, key 3 at 3, key 4 at 5, key 8 at 6). Placing the elements in input order gives `1 2 2 3 3 4 8`, and the two 2s and two 3s keep their input order. (b) r = 8: d = 8, cost 8·(3·1,048,576 + 256) = **25,167,872**; r = 11: d = 6, **18,886,656**; r = 16: d = 4, **12,845,056**; r = 22: d = 3, **22,020,096**. Choose **r = 16**: its count array (2¹⁶ = 65,536 entries) is small against n, and it needs only 4 passes; r = 22 has fewer passes, but the 4.2 million-entry count array costs more than it saves. (c) One counting-sort pass over keys in 0 … 2²⁰ − 1: 3n + k = 3·2²⁰ + 2²⁰ = **4,194,304**, about 4 operations per record. (d) After the units pass `21 11 22 12` is ordered by units digit; the tens pass must keep that order inside each tens-digit group, which a stable sort does (`11 12 21 22`). An unstable pass may output `12 11 22 21`, where the tens digits are right but the units order, which no later pass will repair, is wrong.

**Grading.** Full: all four parts; part (b) must name r = 16 with a reason. Partial: right costs but no choice or reason. None: confusing radix sort with a comparison sort ("it is n log n because it sorts").

</details>

---

**Self-check before the exam.** You should be able to do Exercises 2, 5, 6 and 9 in under 10 minutes each without looking at the solutions, and explain Exercise 7 in five sentences.
