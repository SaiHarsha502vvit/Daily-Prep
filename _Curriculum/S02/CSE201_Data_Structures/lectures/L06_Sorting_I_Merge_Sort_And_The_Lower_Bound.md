> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 6 · Previous: [L05](L05_Open_Addressing_Probing_And_Deletion.md) · Lab: [Lab 3](../labs/LAB3_Sorting_And_Selection.md) · Exercises: [Sheet 3](../exercises/SHEET3_Sorting.md) · Next: [L07](L07_Sorting_II_Quicksort_Heapsort_Selection_Radix.md)

# L06 — Sorting I: Merge Sort and the Lower Bound

| | |
| --- | --- |
| **Why this matters** | Sorting is the first step of many other algorithms, so its cost is paid again and again. A quadratic sort is fine for 1,000 records and hopeless for a million. This lecture shows a method that works for both, and proves that no method based on comparing can be much better. |
| **What you can do afterwards** | (1) run selection, insertion and bubble sort by hand on five values, writing the array after every round, and state how many comparisons each makes: exactly on sorted and reversed input, on average on random input; (2) merge two sorted runs with two fingers, and say how many comparisons the merge needs; (3) write merge sort, draw its calls as a tree with the numbers in it, and bound the cost by n⌈log₂ n⌉ level by level; (4) define stability, follow two equal records through a merge with `<` and with `<=`, and find the one-character bug that breaks it; (5) draw the decision tree of a comparison sort for three values completely, and prove that every comparison sort needs at least ⌈log₂ n!⌉ comparisons, which is Ω(n log n); (6) say precisely what that bound does and does not claim |
| **You need** | L01 (counting operations, Landau notation, recurrences); B1-PROG (Java arrays and recursion); B1-DISC (induction, logarithms, factorials) |
| **Reading** | algs4 §2.1 *Elementary Sorts* and §2.2 *Mergesort*; ODS Ch 11 *Sorting Algorithms* |
| **Time and route** | About 4.5 hours in three sittings of 90 minutes: Part 1 is sections 1–4 (counting and the simple sorts), Part 2 is sections 5–9 (merging, merge sort, stability), Part 3 is sections 10–15 (the lower bound, summary). Core path: sections 2, 3, 5 to 8, 10 and 11. Deep dives: sections 9 and 12. Practice: six challenges, the self-test, then [Lab 3](../labs/LAB3_Sorting_And_Selection.md) and Sheet 3, exercises 1 to 5 and 7. |
| **Verified on** | Windows 11 Home (10.0.26200), JDK 1.8.0_211 (`javac`/`java` from Git Bash), Python 3.13.14. Every table of counts and every trace is printed by [`SortTrace.java`](../labs/lab3/SortTrace.java) or [`DemoL06.java`](../labs/lab3/DemoL06.java) in [`../labs/lab3/`](../labs/lab3/). Compile once with `javac -d out *.java` from that folder, then run for example `java -cp out SortTrace selection`; the command is named in each section. The programs use fixed seeds, count comparisons and never read a clock. [`check_lectures.py`](../labs/lab3/check_lectures.py) compares the tables on this page with a fresh run and tests the Java code of section 6. Nothing checks the proofs but a reader. |

## Before you start

Four things from earlier courses are used all the time. Check that you can do the small example in each line.

- **lg n means log₂ n.** It says how often you can halve n until you reach 1: lg 8 = 3. Also 2ʰ ≥ n means the same as h ≥ lg n. ⌈x⌉ rounds up and ⌊x⌋ rounds down: ⌈lg 5⌉ = 3 (L01 section 5).
- **n! = 1 · 2 · … · n** counts the orders of n different things: 3! = 6.
- **A recursive algorithm gives an equation for its cost.** T(n) = 2T(n/2) + n means: two calls on halves, and n steps for the rest. You solve it by adding up the levels of the call tree (L01 sections 17 to 19).
- **Half-open ranges.** `a[lo..hi)` contains `a[lo]` but not `a[hi]`, so it has hi − lo elements.

## The big picture

```mermaid
flowchart LR
    P["Put n records in order"] --> C["Count the comparisons"]
    C --> S["Simple sorts: up to n(n−1)/2"]
    C --> M["Merge sort: at most n⌈lg n⌉"]
    M --> T["Equal keys keep their order if the left one wins a tie"]
    C --> D["Draw any comparison sort as a tree of questions"]
    D --> L["Every such tree needs at least lg n! questions"]
    M -. "only a few percent above" .-> L
```

**How to read this diagram.** Start on the left. The two upper branches are algorithms that you run by hand: slow ones, then a fast one. The lower branch does not describe an algorithm. It is an argument about *all* comparison sorts at once. The dotted arrow is the result of the lecture: the fast algorithm and the limit nearly meet.

**Four questions lead through the lecture.** What do the simple sorts cost, and why (Part 1)? Why is merging cheap, and how does that make sorting cheap (Part 2)? What happens to records with equal keys (section 8)? Could somebody invent a much better method (Part 3)?

**The whole lecture in a few sentences.** Sorting is measured by counting comparisons. The three simple sorts cost about n²/2 comparisons in the worst case, and the cost of insertion sort follows the disorder of the input. Merge sort splits the array in half, sorts the halves, and merges them with two fingers; because merging two sorted runs is cheap, every level of its call tree costs at most n comparisons, and there are about log₂ n levels. Equal keys keep their order only if the merge takes the left one on a tie, and that is the property (stability) that lets you sort by several keys in turn. Finally, no comparison sort can beat n log₂ n − 1.44n in the worst case or on average, because a decision tree that tells all n! orders apart needs n! leaves, and a binary tree of height h has at most 2ʰ.

---

# Part 1 — Counting, and the three simple sorts

## 1. The problem, and what we count

**The situation.** You have a list of n records, each with a key (a number, a name, a date), and you want them in order of their keys. **Sorting** is useful in itself, and many other things get easier on sorted data: binary search, merging, finding duplicates, building a search tree in order, Kruskal's algorithm in L12. So the cost of sorting is paid by many other algorithms.

**What kind of algorithm.** This lecture and the next study **comparison sorts**: algorithms that learn about the order of the keys *only* by asking "is `a` smaller than `b`?" and acting on the answer. Every sort in the Java standard library for objects works this way, and so does every algorithm below except the ones in L07 sections 13 to 15. Because the comparison is the only source of information, the number of comparisons is the natural cost measure, and we can count it exactly. The lab does the same: a provided `CountingComparator` increments a counter on every call, so the cost of your algorithm is a number that does not depend on the machine, the JVM warm-up or the clock.

**A warning about the measure.** Counting comparisons ignores the memory system: a comparison of two adjacent array cells is cheaper than a comparison of two cells that lie far apart in memory, and a comparison through a `Comparator` object costs a method call. Two algorithms with the same count can differ in running time by a constant factor, and which one wins in practice is **not measured here**. What the count gives is a machine-independent statement of how the work grows with n, and a number a grader can check without a stopwatch.

**Two definitions used throughout.**

- An **inversion** is a pair of positions i < j with `a[i] > a[j]`: two values that stand in the wrong order. A sorted array has none. A reversed array of n distinct keys has n(n−1)/2, the maximum, because every pair is out of order. A random permutation has n(n−1)/4 on average: each of the n(n−1)/2 pairs is inverted with probability ½, and expectations add (L01 section 8 showed this for n = 3 and n = 4).
- A sort is **stable** if records with equal keys leave in the same relative order as they entered. Section 8 explains why that matters and what breaks it.

## 2. Selection sort, round by round

**The situation.** Five values, `4 2 5 1 3`, to put in order. The first idea everybody has: find the smallest value, put it first; find the smallest of the rest, put it second; and so on.

**Do it.** The array after each round, with the comparisons counted. `java -cp out SortTrace selection`:

| round | what happens | array after the round | comparisons in the round | comparisons so far |
| --- | --- | --- | --- | --- |
| start |  | 4 2 5 1 3 | 0 | 0 |
| 1 | smallest of the 5 unsorted values is 1; swap it into slot 0 | 1 2 5 4 3 | 4 | 4 |
| 2 | smallest of the 4 unsorted values is 2; it already stands in slot 1 | 1 2 5 4 3 | 3 | 7 |
| 3 | smallest of the 3 unsorted values is 3; swap it into slot 2 | 1 2 3 4 5 | 2 | 9 |
| 4 | smallest of the 2 unsorted values is 4; it already stands in slot 3 | 1 2 3 4 5 | 1 | 10 |

**What happened?** To find the smallest of m values you have to look at all of them: m − 1 comparisons, whatever the values are. So the rounds cost 4, 3, 2, 1, and in general (n−1) + (n−2) + … + 1 = n(n−1)/2 comparisons **on every input**. For n = 5 that is 10, the last number of the table. Selection sort never adapts to the input: sorted, reversed or random, the count is the same. Its one virtue is that it makes at most n − 1 swaps, which matters only when writing an element is much more expensive than comparing two.

**The name.** This is **selection sort**.

## 3. Insertion sort, round by round, and its formula

**The situation.** The same five values. A different idea: keep the left part sorted, and insert each new value into it, the way you sort playing cards in your hand. Take the next card (the *key*), compare it with the cards to its left starting from the nearest, and slide every larger card one place to the right until the key fits.

**Do it.** `java -cp out SortTrace insertion`:

| round | key | comparisons made (key against its left neighbours) | array after the round | comparisons in the round | comparisons so far |
| --- | --- | --- | --- | --- | --- |
| start |  |  | 4 2 5 1 3 | 0 | 0 |
| 1 | 2 | 2 < 4? yes, shift | 2 4 5 1 3 | 1 | 1 |
| 2 | 5 | 5 < 4? no, stop | 2 4 5 1 3 | 1 | 2 |
| 3 | 1 | 1 < 5? yes, shift, 1 < 4? yes, shift, 1 < 2? yes, shift | 1 2 4 5 3 | 3 | 5 |
| 4 | 3 | 3 < 5? yes, shift, 3 < 4? yes, shift, 3 < 2? no, stop | 1 2 3 4 5 | 3 | 8 |

**What happened?**

- Round 1: key 2 is smaller than 4, so 4 shifts right and 2 takes its place. The key reached the front, so there was no further neighbour to compare with.
- Round 2: key 5 is not smaller than 4, so it stays: one comparison, no movement.
- Round 3: key 1 is smaller than 5, 4 and 2, and slides all the way to the front: three comparisons.
- Round 4: key 3 passes 5 and 4, then meets 2, which is not larger: three comparisons, the last one a "no".
- The total is 8, against selection sort's 10 on the same values.

**Why there is a formula.** Every comparison that answers "yes, shift" removes exactly one inversion (a larger value that stood to the left of the key). Every key also makes exactly one comparison that answers "no" and stops it. The only exception is a key that slides all the way to the front: it runs out of neighbours before anybody says no. So

**comparisons = (number of inversions) + (n − 1) − (number of keys that reach the front).**

Check it on the table: `4 2 5 1 3` has the inversions (4,2), (4,1), (4,3), (2,1), (5,1), (5,3), that is 6; two keys reach the front (the 2 and the 1); so 6 + 4 − 2 = 8 ✓. Now predict, then run. `java -cp out SortTrace insformula`:

| array | inversions | elements that slide to the front | prediction: inversions + (n − 1) − front | comparisons counted |
| --- | --- | --- | --- | --- |
| 4 3 2 1 5 | 6 | 3 | 6 + 4 - 3 = 7 | 7 |
| 2 4 1 3 5 | 3 | 1 | 3 + 4 - 1 = 6 | 6 |
| 1 2 3 4 5 | 0 | 0 | 0 + 4 - 0 = 4 | 4 |
| 5 4 3 2 1 | 10 | 4 | 10 + 4 - 4 = 10 | 10 |

The formula is not a rule of thumb: it is an exact accounting of what the inner loop does. It says that the cost of insertion sort **grows with the disorder** of the input: about n comparisons to look at every key, plus one for each inversion. That gives n − 1 on sorted input and n(n−1)/2 on reversed input. That is why insertion sort is the right tool for small or nearly sorted arrays, and why library sorts use it for short pieces of the array.

**What people mix up.** "Only one element is out of place" does not mean "only a few extra comparisons". `java -cp out SortTrace ch1` shows it: on 1, 2, …, 999, 0 insertion sort makes 1,997 comparisons, and on a sorted array 999. The 0 has to pass all 999 others, one comparison per position. That is still cheap, because selection sort makes 499,500 on the same array. Insertion sort becomes expensive only when *many* elements have far to travel.

## 4. Bubble sort, and the three sorts side by side

**The situation.** The same five values once more. A third idea: compare neighbours, and swap them if they are in the wrong order; after one pass from left to right the largest value has "bubbled" to the end; repeat on the shorter array; stop when a pass makes no swap.

**Do it.** `java -cp out SortTrace bubble`:

| pass | swaps made, in order | array after the pass | comparisons in the pass | comparisons so far |
| --- | --- | --- | --- | --- |
| start |  | 4 2 5 1 3 | 0 | 0 |
| 1 | 4 and 2, 5 and 1, 5 and 3 | 2 4 1 3 5 | 4 | 4 |
| 2 | 4 and 1, 4 and 3 | 2 1 3 4 5 | 3 | 7 |
| 3 | 2 and 1 | 1 2 3 4 5 | 2 | 9 |
| 4 | none: the array is sorted, stop | 1 2 3 4 5 | 1 | 10 |

**What happened?** An element that must move left travels only one position per pass, so on a random permutation bubble sort needs almost n passes, however early it could stop on a lucky input. On sorted input the early exit gives n − 1 comparisons.

**Side by side, n = 5 and n = 1,000.** The three sorts on `4 2 5 1 3` made 10, 8 and 10 comparisons. At n = 1,000 `java -cp out DemoL06` prints (comparisons counted, section 1 of its output):

| | sorted | reverse | random |
| --- | --- | --- | --- |
| selection | 499,500 | 499,500 | 499,500 |
| insertion | 999 | 499,500 | 246,650 |
| bubble | 999 | 499,500 | 499,175 |

The reference values are n(n−1)/2 = 499,500, n − 1 = 999 and n²/4 = 250,000. Selection sort's three columns are identical, as derived. Insertion sort's random column sits near n²/4, as the inversion average predicts. Bubble sort is nearly as bad on random input as on reversed input. All three are Θ(n²) in the worst case.

**Why the gap to n log n is not a matter of constants.** Using these formulas, sorting n = 1,000 elements takes about 500 thousand comparisons with a quadratic sort and about 10 thousand with n log₂ n, a factor of 50. For n = 10⁶ the quadratic sort needs 5·10¹¹ comparisons against 2·10⁷, a factor of about 25,000. Now buy a machine that is one hundred times faster. In the same time as before, the quadratic sort handles an input 10 times as large. The n log n sort handles one about 76 times as large (from n = 10⁶ to 7.6·10⁷).

**In short:** all three simple sorts are quadratic in the worst case; selection sort ignores the input, insertion sort follows the number of inversions, and bubble sort gains a lot only if no small element stands far to the right. On 1, 2, …, 999, 0 the 0 moves one place per pass, so bubble sort makes all 499,500 comparisons where insertion sort makes 1,997.

---

🔬 **Section Challenge — Counting the simple sorts**

**Challenge 1 (Calculation):** An array holds 1, 2, …, 999 followed by 0 (sorted except for one element at the end). How many comparisons does insertion sort make? How many does selection sort make? Compare with the sorted array.

<details><summary>Answer</summary>

Insertion sort: each of the elements at positions 1 to 998 is compared once with its predecessor and stays (998 comparisons); the final 0 is compared with all 999 predecessors and slides to the front (999 comparisons, exactly its 999 inversions, with no extra comparison because it reaches the front). Total **1,997**, which `java -cp out SortTrace ch1` confirms (999 on the sorted array). That is twice the cost of a sorted array and still linear: k misplaced elements create at most k·n inversions, so they add at most k·n comparisons. Selection sort makes **499,500** comparisons regardless, as in the table of section 4.

</details>

---

# Part 2 — Merge sort and stability

## 5. Merging two sorted runs with two fingers

**The situation.** Two stacks of cards, each already sorted, to be combined into one sorted stack. You do not need to sort anything: look at the top card of each stack, take the smaller one, and repeat. Everything in merge sort depends on this observation: *merging two sorted runs is cheap.*

**The picture.** Put a finger on the first element of each run. At each step compare the two elements under the fingers, copy the smaller to the output, and move that finger on. When one run is used up, copy the rest of the other run without comparing anything. In the tables `[x]` is the element under a finger and `(x)` is an element already taken. Each row shows the fingers *after* the step, so the comparison in a row is between the two `[x]` of the row above it.

**Do it.** Merge `2 5` with `1 8`. The test is "is the right value smaller than the left value?". `java -cp out SortTrace merge2`:

| step | left run | right run | comparison | taken | output so far |
| --- | --- | --- | --- | --- | --- |
| start | [2] 5 | [1] 8 |  |  | (empty) |
| 1 | [2] 5 | (1) [8] | 1 < 2? yes | 1 (right) | [1] |
| 2 | (2) [5] | (1) [8] | 8 < 2? no | 2 (left) | [1, 2] |
| 3 | (2) (5) | (1) [8] | 8 < 5? no | 5 (left) | [1, 2, 5] |
| copy the rest |  |  | none | 8 | [1, 2, 5, 8] |

Merge `1 2 3` with `4 5 6`:

| step | left run | right run | comparison | taken | output so far |
| --- | --- | --- | --- | --- | --- |
| start | [1] 2 3 | [4] 5 6 |  |  | (empty) |
| 1 | (1) [2] 3 | [4] 5 6 | 4 < 1? no | 1 (left) | [1] |
| 2 | (1) (2) [3] | [4] 5 6 | 4 < 2? no | 2 (left) | [1, 2] |
| 3 | (1) (2) (3) | [4] 5 6 | 4 < 3? no | 3 (left) | [1, 2, 3] |
| copy the rest |  |  | none | 4 5 6 | [1, 2, 3, 4, 5, 6] |

**What happened?** Every comparison puts exactly one element into its final place in the output. When the runs interleave (first example) the merge needs p + q − 1 = 3 comparisons: the last element is placed for free. When one run is entirely smaller than the other (second example), the merge ends as soon as that run is used up, here after 3 comparisons, and the other run is copied for free. In general merging runs of sizes p and q takes **at least min(p, q) and at most p + q − 1** comparisons: one of the runs has to be used up, and the last element never needs a comparison. The minimum is reached when every element of the *shorter* run is smaller than every element of the longer one. If the longer run holds the smaller values, as in `1 2 3 4 5` with `8 9`, the merge needs 5 comparisons and not 2. The cost depends on how the runs interleave, but the algorithm is the same either way.

## 6. Merge sort: the code, and why it is correct

**The idea.** Split the array in half, sort each half *by the same method* (the recursion ends at 0 or 1 elements, which are already sorted), and merge the two sorted halves.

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

`less` is the demo's counting comparison. The half-open range `[lo, hi)` avoids the off-by-one errors that closed ranges invite. `i` and `j` are the two fingers of section 5, `k` is the output position in the helper array `aux`. The [merge sort section](../../../../03_Algorithms/02a_Sorting_Fundamentals/03_why_learn_sorting.md#-part-5-merge-sort) of the repository chapter traces the same algorithm on four elements; read it next to this code. Two implementation notes: the merge writes into `aux` and copies back, and a common refinement lets the two arrays swap roles at each level, which removes the copy without changing a single comparison; and a *bottom-up* version loops over run lengths 1, 2, 4, … and merges neighbouring runs, doing the same merges for n a power of two, without a call stack.

**Why it is correct.** The merge has a loop invariant: *at the top of every iteration, `aux[lo..k)` holds the k − lo smallest elements of the two runs in sorted order, and the unmerged remainders `a[i..mid)` and `a[j..hi)` are sorted and contain only elements at least as large as every element of `aux[lo..k)`.*

1. At the start the output is empty and the invariant holds.
2. In an iteration the smaller of the two run heads is the smallest of everything unmerged, because each run is sorted; appending it keeps the invariant.
3. When one run is used up, the other is sorted and at least as large as everything copied, so appending it finishes the job.

For the whole algorithm use induction on the length m = hi − lo. Runs of length 0 or 1 are sorted. For m ≥ 2 both halves are shorter than m, so by the hypothesis the recursive calls sort them, and a correct merge of two sorted runs is sorted.

## 7. The calls as a tree, and the cost per level

**The situation.** How many comparisons does merge sort make? Let W(n) be the worst-case number. The two halves have sizes ⌊n/2⌋ and ⌈n/2⌉, and the merge makes at most n − 1 comparisons, so

W(1) = 0,  W(n) = W(⌊n/2⌋) + W(⌈n/2⌉) + (n − 1).

Instead of solving it at once, follow one real run.

**Do it.** Sort `7 3 5 1 8 2 6 4` and write down every merge when its call returns. `java -cp out SortTrace mergetree`:

| level of the call | size | two sorted runs before the merge | after the merge | comparisons |
| --- | --- | --- | --- | --- |
| 2 | 2 | 7 / 3 | 3 7 | 1 |
| 2 | 2 | 5 / 1 | 1 5 | 1 |
| 1 | 4 | 3 7 / 1 5 | 1 3 5 7 | 3 |
| 2 | 2 | 8 / 2 | 2 8 | 1 |
| 2 | 2 | 6 / 4 | 4 6 | 1 |
| 1 | 4 | 2 8 / 4 6 | 2 4 6 8 | 3 |
| 0 | 8 | 1 3 5 7 / 2 4 6 8 | 1 2 3 4 5 6 7 8 | 7 |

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
    A -. "last merge: 7 comparisons" .-> R["1 2 3 4 5 6 7 8"]
```

**How to read this diagram.** Solid arrows go down: each call splits its range in half until single elements remain (the bottom row). Dotted arrows go back up and show what each merge did on this input, when its two recursive calls had returned. The last merge leads from the top box to the result. The thing to notice is the cost per level: the four bottom merges handle two elements each, the two middle merges four elements each, and the root merge all eight.

**Add the levels.** The second table of the same program groups the merges by level:

| level | merges on the level | elements merged on the level | comparisons on the level |
| --- | --- | --- | --- |
| 2 | 4 | 8 | 4 |
| 1 | 2 | 8 | 6 |
| 0 | 1 | 8 | 7 |

The total is 4 + 6 + 7 = **17**, and n lg n − n + 1 = 24 − 8 + 1 = 17 as well (lg means log₂). **The merges of one level work on different elements, at most n in total, so a level costs fewer than n comparisons, however the keys are arranged. The tree has ⌈lg n⌉ levels of merging.** That is the whole idea of the cost.

**The recurrence with numbers.** `java -cp out SortTrace wtable` computes W from the recurrence and compares it with the formulas:

| n | W(n) from the recurrence | n⌈lg n⌉ − 2^⌈lg n⌉ + 1 | n⌈lg n⌉ |
| --- | --- | --- | --- |
| 1 | 0 | 0 | 0 |
| 2 | 1 | 1 | 2 |
| 3 | 3 | 3 | 6 |
| 4 | 5 | 5 | 8 |
| 5 | 8 | 8 | 15 |
| 6 | 11 | 11 | 18 |
| 7 | 14 | 14 | 21 |
| 8 | 17 | 17 | 24 |
| 16 | 49 | 49 | 64 |

**Unrolling for n = 2ᵏ.** The powers of two, from the second table of that program: W(2) = 1, W(4) = 5, W(8) = 17, W(16) = 49, each equal to n lg n − n + 1. Why: W(2ᵏ) = 2·W(2ᵏ⁻¹) + 2ᵏ − 1. Expanding once more, W(2ᵏ) = 4·W(2ᵏ⁻²) + (2ᵏ − 2) + (2ᵏ − 1), and after j expansions the added terms sum to j·2ᵏ − (1 + 2 + … + 2ʲ⁻¹) = j·2ᵏ − (2ʲ − 1). Stop at j = k, where the subproblems have size 1 and cost nothing: W(2ᵏ) = k·2ᵏ − 2ᵏ + 1 = **n lg n − n + 1**. The "− n + 1" is the saving of the last element of every merge, which is placed without a comparison.

**Claim: W(n) ≤ n⌈lg n⌉ for all n ≥ 1.** *Proof by strong induction.* For n = 1 both sides are 0. For n ≥ 2 let k = ⌈lg n⌉, so 2ᵏ⁻¹ < n ≤ 2ᵏ.

1. Then ⌈n/2⌉ ≤ 2ᵏ⁻¹, and ⌊n/2⌋ ≤ ⌈n/2⌉, so both halves have ⌈lg⌉ at most k − 1.
2. By the induction hypothesis, W(n) ≤ ⌊n/2⌋(k − 1) + ⌈n/2⌉(k − 1) + n − 1.
3. The first two terms add up to n(k − 1), so W(n) ≤ n(k − 1) + n − 1 = nk − 1 < n⌈lg n⌉. ∎

The recurrence has the closed form W(n) = n⌈lg n⌉ − 2^⌈lg n⌉ + 1 (third column above); the demo checked it for every n from 1 to 100,000. The lab grader uses the simpler bound n⌈lg n⌉ as its limit, so a correct merge sort never exceeds it.

**At larger n.** The first table of `java -cp out DemoL06`, section 2: best (sorted input), random input, worst (a constructed input in which no merge can finish early) and the bound:

| n | best (sorted) | random | worst | formula | n⌈lg n⌉ |
| --- | --- | --- | --- | --- | --- |
| 2 | 1 | 1 | 1 | 1 | 2 |
| 8 | 12 | 16 | 17 | 17 | 24 |
| 100 | 316 | 551 | 573 | 573 | 700 |
| 1,000 | 4,932 | 8,707 | 8,977 | 8,977 | 10,000 |
| 1,024 | 5,120 | 8,945 | 9,217 | 9,217 | 10,240 |
| 1,000,000 | 9,884,992 | 18,673,532 | 18,951,425 | 18,951,425 | 20,000,000 |

Three things stand out. First, merge sort is **almost insensitive to the input**: for n = 1,000,000 the random input costs 98.5% of the worst case and even sorted input costs 52%, so there is neither a catastrophic input nor a big reward for helpful ones. Second, n⌈lg n⌉ is always above W(n): by 2^⌈lg n⌉ − 1, which is between n − 1 and 2n (10,000 against 8,977 for n = 1,000). Third, at n = 1,024 = 2¹⁰ the sorted input costs exactly (n/2)·lg n = 5,120.

**Other resources.** Merge sort needs an auxiliary array of n elements (**O(n) extra space**), it is **stable** (next section), and its access pattern is sequential, which is why it is the basis of external sorting and of the stable object sort in Java: `Arrays.sort(Object[])` uses TimSort, a merge sort that first finds already-sorted runs. On 1,000,000 sorted objects it makes 999,999 comparisons, n − 1 (section 6 of the output of `DemoL06`).

---

🔬 **Section Challenge — Merge sort's cost**

**Challenge 2 (Calculation):** Use the recurrence to compute W(3), W(5) and W(6), and check W(5) against the closed form.

<details><summary>Answer</summary>

W(2) = 0 + 0 + 1 = 1. W(3) = W(1) + W(2) + 2 = 0 + 1 + 2 = **3**. W(4) = 2·W(2) + 3 = 5. W(5) = W(2) + W(3) + 4 = 1 + 3 + 4 = **8**. W(6) = 2·W(3) + 5 = **11**. Closed form for n = 5: ⌈lg 5⌉ = 3, so 5·3 − 8 + 1 = 8, equal; the table above lists the same values. These are the "merge sort worst" values that the exhaustive search in section 12 compares with the best possible: for n = 5 and n = 6 merge sort's worst case (8 and 11) is **one more** than the optimum (7 and 10).

</details>

---

## 8. Stability: two equal records through a merge

**The situation.** Records usually have more than one field. Suppose a list of employees is sorted by name, and now you sort it by department. A **stable** sort keeps the employees within each department in name order; an unstable one may scramble them, and the earlier sort was wasted. Stability is what makes **sorting by several keys in turn** work: sort by the least significant key first, then by the next, and each later sort preserves the work of the earlier ones. L07's radix sort is exactly this idea.

**Before.** Two sorted runs of records, each written as key and label: left `1a 2b`, right `2c 3d`. The records `2b` and `2c` have equal keys, and `2b` came first. A stable merge must put `2b` before `2c`.

**Do it with the merge of section 6** (take the right record only if its key is *strictly smaller*). `java -cp out SortTrace stable`, first table:

| step | left run | right run | comparison | taken | output so far |
| --- | --- | --- | --- | --- | --- |
| start | [1a] 2b | [2c] 3d |  |  | (empty) |
| 1 | (1a) [2b] | [2c] 3d | 2 < 1? no | 1a (left) | [1a] |
| 2 | (1a) (2b) | [2c] 3d | 2 < 2? no | 2b (left) | [1a, 2b] |
| copy the rest |  |  | none | 2c 3d | [1a, 2b, 2c, 3d] |

**Now the same merge with the test turned round** (take the *left* record only if its key is strictly smaller):

| step | left run | right run | comparison | taken | output so far |
| --- | --- | --- | --- | --- | --- |
| start | [1a] 2b | [2c] 3d |  |  | (empty) |
| 1 | (1a) [2b] | [2c] 3d | 1 < 2? yes | 1a (left) | [1a] |
| 2 | (1a) [2b] | (2c) [3d] | 2 < 2? no | 2c (right) | [1a, 2c] |
| 3 | (1a) (2b) | (2c) [3d] | 2 < 3? yes | 2b (left) | [1a, 2c, 2b] |
| copy the rest |  |  | none | 3d | [1a, 2c, 2b, 3d] |

**What happened?** In step 2 the keys are equal (2 and 2). The first rule says "the right one is not strictly smaller", so the left one goes first. The second rule says "the left one is not strictly smaller", so the right one goes first, and the equal records come out in **reverse** order. Both outputs are perfectly sorted by key. The bug is one comparison operator (`<` against `<=`, or a swapped argument), it is invisible on inputs without duplicates, and ordinary correctness tests pass.

**The name.** A sort is **stable** if records with equal keys leave in the order in which they entered.

**Which sorts are stable?** The demo sorts the five records `2a 1b 2c 1d 2e` by the digit only (section 3 of `java -cp out DemoL06`):

| algorithm | result |
| --- | --- |
| input | 2a 1b 2c 1d 2e |
| selection sort | 1b 1d 2c 2a 2e |
| insertion sort | 1b 1d 2a 2c 2e |
| merge, take right only if strictly smaller | 1b 1d 2a 2c 2e |
| merge, take left only if strictly smaller | 1d 1b 2e 2c 2a |

- **Selection sort is not stable.** Round 1 swaps `2a` with `1b`, which gives `1b 2a 2c 1d 2e`. Round 2 swaps `2a` with `1d`, and now `2a` jumps over `2c`, which stood between them: `1b 1d 2c 2a 2e`. The swap only looks at the slot that it fills. It does not care what the other element jumps over.
- **Insertion sort is stable** as written: a key slides left past *strictly larger* keys only (`key < a[j]`), so it stops behind equal keys and never passes them.
- **Merge sort is stable if the merge prefers the left run on ties.**

**Why it is a tool, and not a nicety.** Sort six records by two keys. First sort by the secondary key (name), then **stably** by the primary key (department): within every department the names stay in order, because the second sort never reorders records it considers equal. With an unstable second sort, the names inside a department come out in arbitrary order. This is also why Java's `Arrays.sort` for objects is documented as stable while the sort for primitive `int` arrays need not be: two equal `int` values are indistinguishable, so nobody can observe the order in which they leave.

**How the grader catches it.** The lab gives each record its input position and checks, for equal keys, that positions increase. Stability does not come for free in quicksort and heap sort (L07), which move elements across long distances. If you need stability from an unstable sort, sort pairs (key, original position) and break ties on the position, at the price of n extra integers. The repository's [common-mistakes list](../../../../03_Algorithms/02a_Sorting_Fundamentals/04_quick_sort.md#when-sorting-breaks) shows what silent reordering looks like in a multi-key sort.

---

🔬 **Section Challenge — Stability**

**Challenge 3 (Debug):** A colleague changes `less(a[j], a[i]) ? a[j++] : a[i++]` to `less(a[i], a[j]) ? a[i++] : a[j++]` "to make it read left to right". The unit tests, which sort arrays of distinct integers, still pass. What is wrong, and what input exposes it?

<details><summary>Answer</summary>

The two expressions agree whenever `a[i] != a[j]`. When the keys are **equal**, the original takes the left element (`less(a[j], a[i])` is false), the new version takes the right one (`less(a[i], a[j])` is false). The output is still sorted, but equal keys now leave in reverse run order, so the sort is no longer stable: the second table of this section shows it on `2b` and `2c`. Any input with duplicate keys and distinguishable records exposes it; inputs of distinct integers cannot, because no two records are equal. The grader's `dups` and `equal` inputs carry the original position in each record and catch it.

</details>

**Challenge 4 (Design):** Name two ways to make selection sort stable, and say what each costs.

<details><summary>Answer</summary>

(1) Instead of swapping the minimum into position i, **shift**: remove the minimum and move the elements in between one place right (a rotation), then place it at i. The round must take the *leftmost* minimum, which the strict comparison `<` does. Then equal keys never pass each other. Cost: up to n moves per round instead of one swap, so Θ(n²) element moves in the worst case instead of n − 1 swaps, while the comparison count is unchanged. (2) Sort the pairs (key, original index) and use the index to break ties. Cost: n extra integers and a slightly more expensive comparison. In both cases selection sort's remaining selling point, few writes, is lost.

</details>

---

## 9. Three variations on merge sort

- **Why not merge in place?** Merging two adjacent runs without an auxiliary array is possible, but the known in-place merges are far more complicated and slower by a large constant, so in practice we pay for n extra cells and keep the simple algorithm.
- **Merging linked lists** needs no auxiliary array at all, because the merge only relinks nodes. That is why merge sort is the usual sort for linked lists (L03's lists have no random access, so heap sort, which jumps between slots i and 2i + 1, does not fit them).
- **Counting inversions as a by-product.** When the merge takes an element from the right run while k elements remain in the left run, that right element is smaller than all k of them: exactly k inversions. Adding up k at every such step counts all the inversions of the input in O(n log n), instead of the Θ(n²) of checking every pair. For `4 2 5 1 3` this gives 6, the six inversions listed in section 3. `DemoL06` (section 6 of its output) compares the method with checking every pair: equal on 300 of 300 random arrays with duplicates. The repository's [variations page](../../../../03_Algorithms/02b_Sorting_Advanced/04_sorting_algorithm_variations.md) shows the same change to the code.

The n⌈lg n⌉ bound does not use the input at all. That is both merge sort's strength (no input is a disaster, so nobody can slow it down on purpose) and its weakness (no input is very cheap either, which TimSort improves by detecting runs).

---

# Part 3 — Why n log n is the best a comparison sort can do

## 10. Twenty questions: the decision tree for three values

**The situation.** Merge sort uses about n lg n comparisons. Could a cleverer algorithm do much better, say 10n? To answer, we need a statement about *every* comparison sort at once, including ones nobody has invented. The trick is to look at what such an algorithm does, in the abstract: it asks yes/no questions about the input, and its next question depends on the earlier answers.

**The smallest interesting case: three values** `a`, `b`, `c` (all different). One possible algorithm asks "is a < b?" first, and then, depending on the answer, "is b < c?" or "is a < c?", and so on. Draw every question as a box with two exits (yes and no), and every place where the algorithm stops and prints the sorted order as a leaf:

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

**How to read this diagram.** Start at the root and answer each question about the three input values; the leaf you reach is the sorted order of the three. There are six leaves, one for each of the 3! = 6 orders in which three values can be arranged. The thing to notice is the depth: the deepest leaves are three questions down, the shallowest two.

**Do it: run all six inputs through the tree.** `java -cp out SortTrace tree3`:

| input (a, b, c) | questions asked and answers | comparisons | leaf (sorted order) |
| --- | --- | --- | --- |
| 1, 2, 3 | a < b? yes; b < c? yes | 2 | a b c |
| 1, 3, 2 | a < b? yes; b < c? no; a < c? yes | 3 | a c b |
| 2, 1, 3 | a < b? no; a < c? yes | 2 | b a c |
| 2, 3, 1 | a < b? yes; b < c? no; a < c? no | 3 | c a b |
| 3, 1, 2 | a < b? no; a < c? no; b < c? yes | 3 | b c a |
| 3, 2, 1 | a < b? no; a < c? no; b < c? no | 3 | c b a |

**What happened?** Each of the six inputs reaches a different leaf, and four of them need three comparisons. Could a different tree for three values get away with two comparisons for *every* input? A tree of height 2 has at most 2² = 4 leaves, and we need 6. So no tree can: **three comparisons are necessary in the worst case**, whichever algorithm you write. The number of comparisons an algorithm makes on an input is the length of the path that input follows; the worst case is the height of the tree.

## 11. The counting argument, in words, then the formula

**In words.** The algorithm plays Twenty Questions with somebody who has secretly chosen one of the n! orders. Each answer is one bit (yes or no). To single out one order among n! the algorithm must collect lg n! bits, so it needs at least that many questions. The proof makes this exact.

**The model.** A comparison sort, for inputs of one fixed size n, is a program whose only access to the keys is "compare `a[i]` with `a[j]` and branch". Unroll everything it does into a tree: each internal node is one comparison with two children (one for each outcome; assume distinct keys for now), and each leaf is a point where the algorithm stops and outputs a permutation.

**Theorem.** Every comparison sort needs at least ⌈lg n!⌉ comparisons in the worst case, and lg n! = n lg n − Θ(n); in particular it is Ω(n log n).

*Proof, one step per line.*

1. **The tree needs at least n! leaves.** If two different input orders reached the same leaf, the algorithm would output the same permutation for both. But each order has exactly one correct output permutation (for distinct keys), so one of the two outputs would be wrong. There are n! orders, so at least n! leaves.
2. **A binary tree of height h has at most 2ʰ leaves**, since each level at most doubles the number of nodes.
3. So 2ʰ ≥ n!, that is **h ≥ lg n!**, and the worst case is the height.
4. **Estimate lg n!.** Here e ≈ 2.718 is Euler's number, and lg e ≈ 1.4427. The power series of the exponential function is eⁿ = Σₖ nᵏ/k!. All its terms are positive, so the sum is at least its term for k = n: eⁿ ≥ nⁿ/n!. So n! ≥ (n/e)ⁿ, hence lg n! ≥ n lg n − n lg e ≈ n lg n − 1.4427n. Alternatively, at least n/2 of the factors in n! = n(n−1)⋯1 are ≥ n/2, so n! ≥ (n/2)^(n/2) and lg n! ≥ (n/2) lg(n/2), which is already Ω(n log n) without Stirling's formula.
5. **The other direction,** so that Θ(n) is justified and not only a lower bound: at least ⌊n/2⌋ of the factors of n! are ≤ n/2 and the others are ≤ n, so n! ≤ nⁿ/2^⌊n/2⌋ and lg n! ≤ n lg n − ⌊n/2⌋. Together with line 4, lg n! lies between n lg n − 1.4427n and n lg n − ⌊n/2⌋. ∎

**How big is lg n! really?** `java -cp out SortTrace lgfact`:

| n | n! | lg n! | ⌈lg n!⌉ | (n/2) lg(n/2) | n lg n − n lg e |
| --- | --- | --- | --- | --- | --- |
| 3 | 6 | 2.6 | 3 | 0.9 | 0.4 |
| 4 | 24 | 4.6 | 5 | 2.0 | 2.2 |
| 5 | 120 | 6.9 | 7 | 3.3 | 4.4 |
| 6 | 720 | 9.5 | 10 | 4.8 | 6.9 |
| 8 | 40320 | 15.3 | 16 | 8.0 | 12.5 |
| 1000 | - | 8529.4 | 8530 | 4482.9 | 8523.1 |
| 1000000 | - | 18488884.8 | 18488885 | 9465784.3 | 18488873.5 |

The crude bound (n/2) lg(n/2) has the right growth but only about half the size. The bound n lg n − n lg e is within 0.1% of the truth at n = 1,000. **The one to remember: lg n! ≈ n lg n − 1.44n.** It also explains why merge sort's counts are so close to the floor: n⌈lg n⌉ − 2^⌈lg n⌉ + 1 has the same leading term, and differs only in the linear term.

**Two small consequences.** With 4 comparisons the tree has at most 2⁴ = 16 leaves, but 4! = 24 orders need distinct leaves, so **4 comparisons cannot sort every array of 4 elements**; with 5 comparisons the capacity is 32 ≥ 24, so the argument does not rule it out. And for 8 elements: lg 8! = 15.3, so at least 16 comparisons.

**Duplicates and randomness do not help.** The orders of *distinct* keys are a subset of all inputs, so the argument applies to that subset; redundant comparisons only make the tree taller. On a random order of the keys, the expected number of comparisons of *one* tree is the **average depth** of its leaves, and in a binary tree with L leaves that average is at least lg L (Sheet 3, Exercise 7 proves it). A randomised sort first picks one of many trees by chance. Each of them obeys this bound, so their average does too. So both the worst case and the average case are bounded below by about n lg n − 1.44n.

**What the bound says about one single run.** Nothing certain. For n = 1,000 the bound is 8,530, and insertion sort makes 999 comparisons on sorted input. There is no contradiction: 8,530 is a floor for the *worst* input, and 8,529.4 for the *average* over all 1000! orders. But on a random order of *distinct* keys a count far below the floor is nearly impossible. A binary tree has at most 2ᵈ leaves at depth d or less, so at most 2ᵈ of the n! orders can be sorted with d comparisons or fewer. For d = 8,500 that is a fraction of at most 2⁸⁵⁰⁰/1000! < 2⁻²⁹, about one order in 700 million. So if your sort reports 5,000 comparisons on 1,000 distinct keys in random order, do not celebrate: some comparisons bypass the counter, or the output is wrong. The lab's grader uses exactly this.

```mermaid
flowchart LR
    A["Any comparison sort, fixed n"] --> B["Unrolls into a binary tree: node = one comparison"]
    B --> C["Needs a distinct leaf for each of the n! orderings"]
    C --> D["Height h: at most 2 to the h leaves"]
    D --> E["2 to the h is at least n!, so h is at least lg of n!"]
    E --> F["lg of n! is n lg n minus 1.44 n, which is Omega of n log n"]
```

**How to read this diagram.** Follow the boxes left to right: one chain of consequences, each box implied by the one before. The assumption is only in the first box (the algorithm learns about the order by comparisons, and nothing else); the second box turns it into a tree, the third uses the fact that different orders need different answers, and the last two are arithmetic. The conclusion does not mention any algorithm: **it is a statement about the information available, which is why no cleverness inside the comparisons can beat it.**

## 12. How tight is the bound?

**The situation.** The bound says "at least ⌈lg n!⌉". Is it reachable? For small n we can find out by brute force: for each n enumerate all n! orders and find the smallest d such that some decision tree of height d separates all of them (trying every possible comparison at every node, and storing the results for sets of orders that come up again). `java -cp out DemoL06`, section 5:

| n | n! | ⌈lg n!⌉ | best possible (search) | merge sort worst |
| --- | --- | --- | --- | --- |
| 2 | 2 | 1 | 1 | 1 |
| 3 | 6 | 3 | 3 | 3 |
| 4 | 24 | 5 | 5 | 5 |
| 5 | 120 | 7 | 7 | 8 |
| 6 | 720 | 10 | 10 | 11 |

**What happened?** For n ≤ 6 the information bound ⌈lg n!⌉ is exactly achievable: the counting argument can be tight. The last column is merge sort's worst case from section 7: it is optimal for n ≤ 4 but **not exactly optimal** from n = 5 on. "Asymptotically optimal" means W(n) = Θ(n log n), not that no algorithm can save a few comparisons. And the bound itself is not always reached: for n = 12 it says 29, and the best possible is known to be 30 (a computer search from the literature, not repeated here). At n = 1,000 the numbers are ⌈lg 1000!⌉ = 8,530 against merge sort's 8,977 (5% above); at n = 10⁶ they are 18,488,885 against 18,951,425 (2.5% above).

**Typical errors when this proof is written down.**

1. Saying "the tree has n! leaves, so its height is n!": height is the *logarithm* of the number of leaves.
2. Writing (lg n)! or "exactly n lg n": the bound is lg n!, and n lg n − 1.44n is a lower bound on the count, not a formula for it.
3. Forgetting why the leaves must be distinct: it is the correctness of the *output*, not the algorithm's efficiency, that forces one leaf per permutation.
4. Applying the bound to an algorithm that does arithmetic on keys or uses them as indices, which leaves the model.
5. Claiming the bound for the average case without noting that its proof needs the extra fact about average leaf depth (Sheet 3, Exercise 7).

## 13. What the theorem does not say

- It does **not** say sorting takes n log n *time*. It bounds comparisons. An algorithm that learns more than one bit per step by using the *values* of the keys, such as indexing an array by a key, is outside the model. L07 sorts n integers in O(n) array operations that way.
- It does **not** say every input costs n log n: insertion sort needs n − 1 comparisons on sorted input, and TimSort exploits such structure. The bound is for the worst case (and, as shown, the average case).
- It does **not** apply to problems with fewer outcomes. Finding the minimum has only n possible answers, so the same argument gives only Ω(log n), and the true cost, n − 1 comparisons, needs a different argument. *Sorting* is hard because it has n! outcomes.
- A lower bound is a statement about a *model*: change the allowed operations and the floor moves. The repository's [decision-tree section](../../../../03_Algorithms/02b_Sorting_Advanced/01_university_proof_corner.md#why-no-comparison-sort-can-beat-n-log-n--building-the-floor-from-scratch) and the [comparison-model section of the lower-bounds chapter](../../../../02_Data_Structures/A3_DS_Lower_Bounds/01_why_ds_lower_bounds_are_harder.md#2-comparison-model--bst-sorted-array-and-heap-lower-bounds) tell the same story in a different voice; read one of them after this section.

---

🔬 **Section Challenge — The lower bound**

**Challenge 5 (Proof):** Show that no comparison sort can sort every array of 4 elements in 4 comparisons, but that 5 might suffice. How many comparisons does the information bound give for 8 elements?

<details><summary>Answer</summary>

With 4 comparisons the tree has height 4 and at most 2⁴ = 16 leaves, but there are 4! = 24 orders that need distinct leaves, and 24 > 16, so it is impossible. With 5 comparisons the capacity is 32 ≥ 24, so the argument does not rule it out, and the exhaustive search of section 12 confirms that 5 suffice. For n = 8: 8! = 40,320 and lg 40,320 = 15.3, so at least **16** comparisons are needed in the worst case (merge sort's worst case for n = 8 is 17, one above the information bound).

</details>

**Challenge 6 (Reasoning):** (a) A teammate says "your lower bound proves that sorting 1,000,000 integers between 0 and 999 needs about 18 million operations." Is that right? (b) Why does the argument fail if the algorithm may inspect the key's bits?

<details><summary>Answer</summary>

(a) No. The theorem bounds the number of *comparisons* a comparison-only algorithm makes; with 10⁶ numbers in a range of 1,000 the counting sort of L07 needs about 3·10⁶ array operations and no comparison of keys at all. The ⌈lg n!⌉ comparisons (about 18.5 million) are the floor only for algorithms restricted to the model. (b) The proof uses that a *comparison* has only two outcomes: every node has at most two children, and so a tree of height h has at most 2ʰ leaves. An operation such as "use the key as an array index" has as many outcomes as the array has cells, so a node can have that many children and the tree is no longer binary; the bound 2ʰ ≥ n! becomes (branching factor)ʰ ≥ n!, which only forces h ≥ lg n!/lg(branching factor).

</details>

---

## 14. What goes wrong in practice

**Which algorithm of this lecture would you reach for?** Use **insertion sort** when n is small (a few dozen elements) or the input is known to be nearly sorted. Use **merge sort** when you need a *stable* result, a guaranteed n lg n bound regardless of input, a linked list, or data that does not fit in memory (merge sequential runs from disk). Do not use selection or bubble sort except to teach; selection sort is useful only where writes are very expensive. L07 adds quicksort, which is usually the fastest in memory (a statement about caches, not measured here) at the price of an unlucky worst case and instability, and heap sort, which guarantees n lg n with no extra space and also gives up stability.

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Output sorted, but records with equal keys appear in a different order than before | Unstable algorithm, or `<` and `<=` swapped in the merge | Carry the original position in every test record and check that it increases within equal keys | Prefer the left run on ties; sort (key, position) pairs if the algorithm is inherently unstable |
| Merge sort allocates an array at every recursive call and is slow | `new int[...]` inside `sort` instead of one shared `aux` | Count allocations, or read the stack in a profiler | Allocate `aux` once in the caller and pass it down |
| `ArrayIndexOutOfBounds` or a lost element at run boundaries | Off-by-one between closed `[lo, hi]` and half-open `[lo, hi)` ranges, or `(lo + hi) / 2` overflow for huge arrays | Test sizes 0, 1, 2, 3 and odd sizes | Use half-open ranges and `lo + (hi - lo) / 2` |
| Insertion sort is "fast in tests" and slow in production | The tests used sorted or nearly sorted data | Count comparisons on reversed and random input, not only on the data at hand | Use it only for small arrays, or where the disorder is known to be small |
| "My sort uses far fewer than lg n! comparisons on random input" | Comparisons not going through the counter, or a bug that skips elements | Compare the count with lg n! (section 11 says why this works on random input only); verify that the output is a permutation of the input | Route every comparison through one method; test correctness separately from counts |
| Comparator inconsistent, so sort throws or misorders | `compare` returns `a - b` and overflows, or is not transitive | Test with extreme values (`Integer.MIN_VALUE`) | Use `Integer.compare(a, b)` and keep the comparator a total order |

**A checklist for the exam.** Without notes you should be able to: count the comparisons insertion and selection sort make on a small array; merge two runs and say how many comparisons the merge took; write the recurrence for a merge-sort variant (for example, splitting into three parts) and bound it by the level argument; say whether a given sort is stable and give a small example if it is not; compute ⌈lg n!⌉ for a small n and say what it means; and explain in five sentences why no comparison sort can do better than n lg n − 1.44n. Sheet 3, Exercises 1 to 5 and 7 practise exactly these.

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "The array is nearly sorted, so insertion sort is fast." | The number of inversions decides. `6 7 8 9 10 1 2 3 4 5` looks nearly sorted, because it consists of two sorted halves. But it has 25 inversions, more than half of the maximum 45. |
| "Merging p and q elements always costs p + q − 1." | That is the maximum. The merge stops comparing when one run is used up. |
| "Selection sort is stable, it only moves the minimum." | A swap moves two elements. The *other* one can jump over records with an equal key. |
| "The output is sorted, so the sort is correct." | For records with several fields that is not enough. Check the order of equal keys too. |
| "The lower bound says that every run needs lg n! comparisons." | It speaks about the worst input and about the average over all orders. Insertion sort needs n − 1 on sorted input. |
| "The lower bound says that sorting takes n lg n time." | It counts comparisons in algorithms that only compare. L07 sorts integers without comparing them. |

## Key terms

| Term | Meaning |
| --- | --- |
| **Comparison sort** | a sort that learns the order of the keys only by comparing two of them |
| **Inversion** | two positions i < j with a[i] > a[j] |
| **Run** | a part of the array that is already sorted |
| **Merge** | combine two runs into one by always taking the smaller front element |
| **Stable** | records with equal keys keep their input order |
| **In place** | without a second array; a few variables and the call stack are allowed |
| **Decision tree** | all possible courses of a comparison sort for one n: a node is a comparison, a leaf is an answer |
| **Information bound** | ⌈lg n!⌉, the number of yes/no answers needed to tell n! orders apart |

## 15. The lecture on one page

- **Counting.** Comparison sorts are measured by counted comparisons. Selection sort always makes n(n−1)/2; insertion sort makes (inversions + n − 1 − keys that reach the front), from n − 1 to n(n−1)/2; bubble sort is Θ(n²) on random input.
- **Merge sort.** Merge two sorted runs with two fingers in at most p + q − 1 comparisons; sort by halving, recursing and merging. Every level of the call tree costs fewer than n comparisons and there are ⌈lg n⌉ levels, so W(n) = W(⌊n/2⌋) + W(⌈n/2⌉) + n − 1 ≤ n⌈lg n⌉; for n = 8 the tree costs 4 + 6 + 7 = 17. It needs O(n) extra space and is almost insensitive to the input order.
- **Stability.** Equal keys keep their order if the merge takes the left one on a tie. Insertion and merge sort are stable; selection sort is not. The classic bug is one comparison operator, and it is what makes sorting by several keys in turn work.
- **The lower bound.** The decision tree of a comparison sort needs n! leaves (6 for three values), a binary tree of height h has at most 2ʰ leaves, so h ≥ lg n! = n lg n − Θ(n). The average over all orders obeys the same bound; a single lucky input does not. Merge sort's worst case is within 6% of it for n = 1,000 and within 3% for n = 1,000,000, and for n ≤ 6 the bound is attained. It says nothing about algorithms that use key values.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in parentheses.

1. Run selection sort and insertion sort on `3 1 2`. Write the array after each round and count the comparisons. (2, 3)
2. Merge `1 4` with `2 3` using two fingers. How many comparisons? (5)
3. Draw the call tree of merge sort for 4 values and add the largest possible number of comparisons level by level. (7)
4. Merge the runs `5a` and `5b` once with the rule "right one only if strictly smaller" and once with "left one only if strictly smaller". (8)
5. Why does a decision tree with 6 leaves need height 3? What does the same argument say about 4 values? (10, 11)
6. Insertion sort makes 999 comparisons on 1,000 sorted keys. The bound for n = 1,000 is 8,530. Is that a contradiction? (11)

<details><summary>Answers with reasons</summary>

1. Selection: `1 3 2` after 2 comparisons, `1 2 3` after 1 more: 3. Insertion: `1 3 2` after 1 (the key 1 reaches the front), `1 2 3` after 2 more (2 < 3 yes, 2 < 1 no): 3. The formula agrees: 2 inversions + 2 − 1 = 3.
2. 2 < 1? no, take 1. 2 < 4? yes, take 2. 3 < 4? yes, take 3. Copy 4. Three comparisons, the maximum p + q − 1.
3. The lower level has two merges of two elements, 1 comparison each: 2. The top merge joins 2 and 2 elements: at most 3. Total 5 = 4 · 2 − 4 + 1.
4. First rule: 5 < 5? no, so the left one goes first: `5a 5b`. Second rule: 5 < 5? no, so the right one goes first: `5b 5a`. Both outputs are sorted, and only the first merge is stable.
5. A tree of height 2 has at most 4 leaves, and 4 < 6. Height 3 gives 8. For 4 values there are 24 orders. Height 4 gives only 16 leaves, so at least 5 comparisons are needed in the worst case.
6. No. 8,530 is a floor for the worst input of an algorithm. A sorted input is the best case of insertion sort, and on reversed input it makes 499,500.

</details>

If all six are right, do [Lab 3](../labs/LAB3_Sorting_And_Selection.md).

**Next:** [L07](L07_Sorting_II_Quicksort_Heapsort_Selection_Radix.md) sorts in place with quicksort (and shows why its worst case matters), heap sort, selects the k-th smallest element in expected linear time, and then breaks the lower bound legally with counting sort and radix sort.

## Reading

- algs4 §2.1 *Elementary Sorts* and §2.2 *Mergesort* (read before Lab 3).
- ODS Ch 11 *Sorting Algorithms* (read before Sheet 3).

Section numbers and chapter titles come from the syllabus, which checked them against each book's own table of contents; the explanations in this lecture are this course's own, not the books'. The repository sections linked above were verified for this lecture: their Java code was compiled with JDK 8 and tested against `Arrays.sort`, and corrections were made where claims were wrong.
