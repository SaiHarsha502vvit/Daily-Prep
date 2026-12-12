> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 8 · Lab: [Lab 4](../labs/LAB4_Priority_Queues.md) · Exercises: [Sheet 4](../exercises/SHEET4_Priority_Queues_And_Search_Trees.md) (Part A)

# L08 — Priority Queues: Binary Heaps, Decrease-Key and Binomial Heaps

| | |
| --- | --- |
| **Why this matters** | Anything that must do the most urgent thing next needs a priority queue: an operating system choosing a process, a simulator taking the earliest event, a shortest-path search, a report of the top ten, the `PriorityQueue` in your Java code. An unsorted list makes extract-min scan every item, and a sorted list makes insert shift items; either way one of the two operations grows with the list. For 100,000 items the unsorted array makes 4,999,950,000 comparisons and the binary heap 3,059,393 (section 2). The heap also shows where a library stops helping: `java.util.PriorityQueue` cannot lower the priority of an item that waits inside it, and the workaround costs 5.8 times as many comparisons in the measurement of section 6 ([the Java chapter on `PriorityQueue`](../../../../07_Modern_Java/Ch08_Collections_Internals.md#9-priorityqueue--binary-heap) shows the interface). |
| **Learning outcomes** | After this lecture you can (1) explain why sorted and unsorted arrays fail as priority queues; (2) derive the array index arithmetic and height of a heap; (3) implement sift-up and sift-down and bound the comparisons of insert and extract-min; (4) derive why bottom-up construction costs at most 2n comparisons; (5) implement decrease-key with a position map and say what lazy deletion costs instead; (6) choose the arity of a d-ary heap; (7) describe a binomial heap as a binary counter and derive meld and amortised insert. |
| **Prerequisites** | L02 (amortised analysis), L06–L07 (comparisons as the unit of cost; heap sort previewed in L07 §8); B1-DISC (logarithms, binary representation) |
| **Reading** | algs4 §2.4 *Priority Queues*; ODS Ch 10 *Heaps* |
| **Time and route** | About 6 hours: 2 hours of lecture and 4 of reading, in three sittings. Sitting 1 is sections 1 to 4 (the problem, the heap, sift-up and sift-down), sitting 2 is sections 5 and 6 (building a heap, decrease-key), sitting 3 is sections 7 to 11. Core path: sections 1 to 6, 9 and 10. Deep dives: section 7 (d-ary heaps) and section 8 (binomial heaps). Practice: six challenges, the self-test, then [Lab 4](../labs/LAB4_Priority_Queues.md) and [Sheet 4](../exercises/SHEET4_Priority_Queues_And_Search_Trees.md) (Part A). |
| **Verified on** | Every output below was produced on Windows 11 with Oracle JDK 1.8.0_211 (HotSpot 64-Bit Server VM 25.211-b12). The program is [`../labs/lab4/DemoL08.java`](../labs/lab4/DemoL08.java); run it with `javac DemoL08.java` and `java DemoL08 <command>`, where the command is named above each output. All counts are of priority comparisons, swaps or element moves, never of time; random inputs come from fixed seeds, so your numbers must match exactly. |

---

## Before you start

Five things from earlier are used all the time. Check that you can do the small example in each line.

- **Levels of a tree.** A tree whose three levels are full has 1 + 2 + 4 = 7 nodes; level d holds 2ᵈ nodes.
- **Logarithms.** ⌊log₂ 100⌋ = 6, because 2⁶ = 64 ≤ 100 < 128 = 2⁷.
- **Comparisons as the unit of cost (L06).** Finding the smallest of 5 items takes 4 comparisons.
- **Binary representation (B1-DISC).** 13 = 8 + 4 + 1 = 1101₂, and adding 1 to 0111₂ gives 1000₂, which changes 4 bits at once. Section 8 uses both.
- **Amortised cost (L02).** Cheap operations can pay for a rare expensive one: L02's array copies fewer than 2n elements in n appends, although one append can copy many. Section 8 uses the same idea for a binary counter.

## The big picture

```mermaid
flowchart LR
    A["Serve the smallest item next while items come and go"] --> B["Arrays: one of the two operations costs n"]
    B --> C["Heap: a complete tree in an array, every parent at most its children"]
    C --> D["Insert sifts up, extract-min sifts down: both cost log n"]
    D --> E["Build from n items at once: bottom-up, at most 2n comparisons"]
    D --> F{"Must a waiting item get a better priority?"}
    F -->|"yes"| G["Position map and decrease-key, or lazy deletion"]
    F -->|"no"| H["The plain heap is enough"]
    D --> I["Other shapes: d-ary heap, binomial heap for merging"]
```

**How to read this diagram.** Follow the arrows from the left. The first two boxes are sections 1 and 2, the heap and its two operations are sections 3 and 4, and the branch below them is section 5. The diamond is section 6, and the last box covers sections 7 and 8.

**Three questions lead through the lecture.** What does a heap keep in order, and why is that enough to find the minimum fast? How can the priority of an item that waits inside the queue be lowered? What changes when a node has more than two children, or when two queues must be merged?

**The whole lecture in a few sentences.** A priority queue must hand out the smallest item while items arrive and leave. A sorted array makes insertion slow and an unsorted array makes extraction slow. A binary heap keeps only as much order as it needs: every parent is at most its children, so the minimum is the root, and a change repairs itself along one root-to-leaf path, in about log n comparisons. The tree is complete, so it fits in an array with no pointers. A whole array becomes a heap in at most 2n comparisons, and a waiting item can be given a better priority when a second array remembers where each item is. Variations trade one cost for another: more children per node make decreases cheaper and, from d = 4 on, extractions dearer, and a binomial heap, which behaves like a binary counter, merges two queues in O(log n).

---

## 1. The problem: always serve the most urgent item

A **priority queue** holds items, each with a priority, and supports **insert** and **extract-min**, which removes and returns the item with the smallest priority. (A "max" queue reverses the order; this lecture uses minima.) Four jobs are priority queues in disguise:

1. **Schedulers.** An operating system picks the runnable process with the best priority or earliest deadline while processes arrive and finish continually.
2. **Event simulation.** A simulator repeatedly takes the earliest future event, executes it, and inserts the new events it caused.
3. **Shortest paths.** Dijkstra's algorithm (L12) repeatedly takes the unfinished vertex with the smallest tentative distance, and sometimes *lowers* another vertex's tentative distance. That operation, **decrease-key**, is why this lecture goes beyond insert and extract-min.
4. **Top-k.** To find the 10 largest of a million numbers, keep the best 10 seen so far and evict the smallest whenever a better one arrives.

All four interleave insertions and removals, so the order must be maintained *while the set changes*; sorting once (L06) does not help. The aim is O(log n) for both operations instead of O(n). Two obvious structures do not manage it.

## 2. Two obvious structures, measured

**An unsorted array.** Insert appends at the end: no comparisons. Extract-min must scan every element to find the smallest: n − 1 comparisons for n elements.

**A sorted array.** Keep the elements sorted with the *largest first*, so the minimum is the last element and extract-min is free. Insert must find the right slot (binary search, about log₂ n comparisons, L02 and L06) and then shift every smaller element one place to make room: on average n/2 moves of elements.

**Predict before you read on.** In the unsorted array the n extractions scan 100,000, then 99,999, then 99,998 items and so on down to 1, and a scan of k items costs k − 1 comparisons. How many comparisons is that in all for n = 100,000, and will the binary heap use more or fewer than a hundredth of them? Write your numbers down, then check them against the output.

Run the workload "n inserts of random priorities, then n extract-mins" and count, for the two arrays and for the binary heap of the next section:

```text
$ java DemoL08 naive
n=1,000: n inserts, then n extract-mins
  unsorted array   comparisons=499,500  element moves=1,000
  sorted array     comparisons=8,604  element moves=253,102
  binary heap      comparisons=17,167 (inserts 2,200 + extracts 14,967)  swaps=9,557
n=10,000: n inserts, then n extract-mins
  unsorted array   comparisons=49,995,000  element moves=10,000
  sorted array     comparisons=119,006  element moves=24,885,869
  binary heap      comparisons=239,152 (inserts 22,633 + extracts 216,519)  swaps=129,394
n=100,000: n inserts, then n extract-mins
  unsorted array   comparisons=4,999,950,000  element moves=100,000
  sorted array     comparisons=1,522,701  element moves=2,498,294,774
  binary heap      comparisons=3,059,393 (inserts 227,633 + extracts 2,831,760)  swaps=1,628,388
```

The unsorted array makes exactly n(n − 1)/2 comparisons (4,999,950,000 for n = 100,000): the scans have lengths n, n − 1, …, 1. The sorted array wins on comparisons, but it pays the price in **moves**: 2,498,294,774 shifts for n = 100,000, which is about n²/4 = 2,500,000,000. Counting only comparisons would hide this cost, so a fair comparison counts both. Each tenfold increase of n multiplies the unsorted array's comparisons and the sorted array's moves by about 100, and multiplies the heap's comparisons by only 13.9 and then 12.8: 17,167 → 239,152 → 3,059,393.

| Structure | Insert | Extract-min | Find-min | Verdict |
| --- | --- | --- | --- | --- |
| Unsorted array | O(1) | Θ(n) comparisons | Θ(n) | fine only if extract-min is rare |
| Sorted array | Θ(n) element moves | O(1) | O(1) | fine only if insert is rare |
| Binary heap | O(log n) | O(log n) | O(1) | both operations cheap |

The heap does not keep the elements sorted. It keeps them **just ordered enough**: the minimum is at a known place, and restoring that after a change touches only one root-to-leaf path. The next section defines exactly how much order that is.

## 3. The heap: an ordered tree stored in an array

A **binary min-heap** is a binary tree with two properties:

- **Shape (complete tree).** Every level is full except possibly the last, and the last level is filled from the left.
- **Heap order.** Every node's priority is at most the priorities of its children.

Heap order puts the minimum at the root: every other node is a descendant of the root, and priorities cannot decrease on a path downwards (by induction on the depth). Note what heap order does *not* say: nothing relates the two children of a node, or nodes in different branches. That freedom is what makes repairs cheap.

### Why the tree fits in an array

The shape rule is what removes the pointers. Number the positions level by level from the top, left to right, starting at 0. Level d holds the 2ᵈ positions 2ᵈ − 1 … 2ᵈ⁺¹ − 2. Take the node at position i on level d, with offset j = i − (2ᵈ − 1) within its level. Each of the j nodes to its left on the level has two children on level d + 1, so the children of node i start at offset 2j there:

left child = (2ᵈ⁺¹ − 1) + 2j = 2(2ᵈ − 1 + j) + 1 = **2i + 1**, right child = **2i + 2**.

Backwards, the **parent** of position i > 0 is ⌊(i − 1)/2⌋. A tree with holes would break the counting, which is why the shape rule exists. [The repository explains the same derivation](../../../../02_Data_Structures/01f_Trees_Heaps/03_heaps_priority_queue.md#why-a-tree-fits-in-a-flat-array-with-no-pointers) and numbers from 0 as this course does. (Some texts number from 1, with children 2i and 2i + 1; mixing the two conventions is a classic bug, and Lab 4 keeps a mutant that does it.)

The **height** follows from the same level counts. Position n − 1 is the last element. It lies on level d when 2ᵈ − 1 ≤ n − 1 ≤ 2ᵈ⁺¹ − 2, that is 2ᵈ ≤ n < 2ᵈ⁺¹, so **d = ⌊log₂ n⌋**: a heap of a million elements has 20 levels (depths 0 to 19) and a root-to-leaf path never has more than 19 edges.

```mermaid
flowchart TD
    p0["10 (pos 0)"] --> p1["30 (pos 1)"]
    p0 --> p2["20 (pos 2)"]
    p1 --> p3["40 (pos 3)"]
    p1 --> p4["90 (pos 4)"]
    p2 --> p5["80 (pos 5)"]
    p2 --> p6["70 (pos 6)"]
    p3 --> p7["50 (pos 7)"]
    p3 --> p8["60 (pos 8)"]
```

**How to read this diagram.** Each node shows its priority and array position, so the array is `[10, 30, 20, 40, 90, 80, 70, 50, 60]`. Follow any edge downwards and the number never decreases (10 → 30 → 40 → 50): heap order. The positions show the arithmetic: the children of position 1 are 3 and 4, and the parent of position 8 is ⌊7/2⌋ = 3. The thing to notice is that the root's two children, 30 and 20, are in no order, and 90 sits in a different branch from 70: heap order compares only along parent–child lines.

## 4. Insert and extract-min: sift-up and sift-down

Both operations break the order at one place and repair it along one path.

**Insert** puts the new element in the first free position (the end of the array), which keeps the shape. **Sift-up** swaps it with its parent while it is smaller, and stops at the root or at the first parent that is not larger. Each swap costs one comparison and a leaf-to-root path has at most ⌊log₂ n⌋ edges, so insert needs **at most ⌊log₂ n⌋ comparisons** (n = size after the insert).

**Extract-min** returns the root. To keep the shape, move the *last* element to the root and shrink the array. **Sift-down** swaps it with the *smaller* child while that child is smaller, and stops at a leaf or when neither child is smaller. The smaller child is essential: after the swap it becomes the parent of its sibling. Each level costs **two comparisons** (child against child, then the smaller child against the sinking element), and the path has at most ⌊log₂ n⌋ levels, so extract-min needs **at most 2⌊log₂ n⌋ comparisons**.

The code below is the heap of Lab 4 in outline (the complete class is in the lab). `prio[key]` is the priority of an item, `heap[i]` the item at position i, `less` the counted comparison; the position map `pos` is explained in Section 6.

```java
void siftUp(int i) {
    while (i > 0) {
        int p = (i - 1) / 2;
        if (less(prio[heap[i]], prio[heap[p]])) { swap(i, p); i = p; } else break;
    }
}

void siftDown(int i) {
    while (true) {
        int c = 2 * i + 1;                                   // left child
        if (c >= n) break;                                   // no children: a leaf
        if (c + 1 < n && less(prio[heap[c + 1]], prio[heap[c]])) c++;   // c = the smaller child
        if (less(prio[heap[c]], prio[heap[i]])) { swap(i, c); i = c; } else break;
    }
}
```

Insert the nine priorities 50, 30, 80, 10, 90, 20, 70, 40, 60 one after another, and then extract five times (the two lines about positions are used in Section 6; for now ignore them):

```text
$ java DemoL08 trace
insert 50: [50]  comparisons=0
insert 30: [30, 50]  comparisons=1
insert 80: [30, 50, 80]  comparisons=1
insert 10: [10, 30, 80, 50]  comparisons=2
insert 90: [10, 30, 80, 50, 90]  comparisons=1
insert 20: [10, 30, 20, 50, 90, 80]  comparisons=2
insert 70: [10, 30, 20, 50, 90, 80, 70]  comparisons=1
insert 40: [10, 30, 20, 40, 90, 80, 70, 50]  comparisons=2
insert 60: [10, 30, 20, 40, 90, 80, 70, 50, 60]  comparisons=1
positions of keys 0..8: [7, 1, 5, 0, 4, 2, 6, 3, 8]
extract-min -> 10: [20, 30, 60, 40, 90, 80, 70, 50]  comparisons=4
extract-min -> 20: [30, 40, 60, 50, 90, 80, 70]  comparisons=4
extract-min -> 30: [40, 50, 60, 70, 90, 80]  comparisons=4
extract-min -> 40: [50, 70, 60, 80, 90]  comparisons=4
extract-min -> 50: [60, 70, 90, 80]  comparisons=2
positions of keys now: [-1, -1, 3, -1, 2, -1, 1, -1, 0]
decrease-key of key 2 from 80 to 5: [5, 60, 90, 70]  comparisons=2  positions now: [-1, -1, 0, -1, 2, -1, 3, -1, 1]
```

Check two lines by hand. Inserting 10 into `[30, 50, 80]` puts it at position 3; its parent at position 1 (50) is larger, swap (1 comparison); the parent at position 0 (30) is larger, swap (2); it is the root. The first extract-min moves 60 to the root: the children 30 and 20 give 20 (1 comparison), 20 < 60 so swap (2); the children 80 and 70 give 70 (3), 70 > 60 so it stops (4). The array after the nine inserts is the tree of the diagram above.

### How many comparisons in practice?

The bounds ⌊log₂ n⌋ and 2⌊log₂ n⌋ are worst cases. Measure them on random priorities, and then on the input that is worst for insert (priorities arriving in decreasing order, so that every new element is the new minimum and sifts all the way up):

```text
$ java DemoL08 ops
random priorities, binary heap (comparisons)
n=    1,000  inserts: total      2,205 (2.21 per insert), max  8; extract-mins: total       15,008 (15.01 per extract), max 18; floor(log2 n)=9, 2*floor(log2 n)=18
            n*log2(n) = 9,966; 2*n*log2(n) = 19,932
n=   10,000  inserts: total     22,731 (2.27 per insert), max 12; extract-mins: total      216,513 (21.65 per extract), max 26; floor(log2 n)=13, 2*floor(log2 n)=26
            n*log2(n) = 132,877; 2*n*log2(n) = 265,754
n=  100,000  inserts: total    227,708 (2.28 per insert), max 16; extract-mins: total    2,831,339 (28.31 per extract), max 32; floor(log2 n)=16, 2*floor(log2 n)=32
            n*log2(n) = 1,660,964; 2*n*log2(n) = 3,321,928
n=1,000,000  inserts: total  2,279,198 (2.28 per insert), max 19; extract-mins: total   34,914,351 (34.91 per extract), max 38; floor(log2 n)=19, 2*floor(log2 n)=38
            n*log2(n) = 19,931,569; 2*n*log2(n) = 39,863,137
decreasing priorities (every insert becomes the new minimum)
n=    1,000  inserts: total      7,987 (7.99 per insert), max  9; floor(log2 n)=9
n=   10,000  inserts: total    113,631 (11.36 per insert), max 13; floor(log2 n)=13
n=  100,000  inserts: total  1,468,946 (14.69 per insert), max 16; floor(log2 n)=16
increasing priorities (no insert moves)
n=  100,000  inserts: total 99,999
```

Three observations. First, **the bounds hold and are reached**: the largest single insert used exactly ⌊log₂ n⌋ comparisons and the largest extract exactly 2⌊log₂ n⌋ (19 and 38 for n = 10⁶). Second, **random inserts are cheap on average**, about 2.3 comparisons and not growing with n: a random element is usually larger than its parent, since most nodes are leaves holding larger priorities than their ancestors (a measurement over four sizes, not a proof). Third, **extract-min is expensive on average**: 34.91 of the 38 allowed, because the element moved to the root came from the bottom level, where elements are typically large, and sinks almost to the bottom again. These two comparisons per level are what heap sort pays (L07 §8).

The decreasing input shows how bad inserts can be: 1,468,946 comparisons for n = 100,000, which is *exactly* Σₛ ⌊log₂ s⌋ for s = 1…n (computed independently), since every insert sifts the new minimum to the root. The increasing input is the opposite: one comparison per insert, 99,999 in all.

## 5. Building a heap: n inserts, or bottom-up in O(n)

Given n priorities in an array, how do you turn it into a heap? Inserting them one by one costs n sift-ups of at most ⌊log₂ n⌋ comparisons: O(n log n) in the worst case, and the decreasing input of Section 4 reaches it (1,468,946 comparisons for n = 100,000, about 14.7n).

**Floyd's bottom-up construction** does it differently. Treat the array as a complete tree already, and make every subtree a heap, starting from the smallest subtrees: for i from the last non-leaf ⌊n/2⌋ − 1 down to 0, sift position i down. When position i is processed, both of its subtrees are already heaps, so sifting the element at i down restores heap order for the whole subtree at i. Leaves are heaps by themselves, so half of the positions need no work.

**Why this is linear.** A node at *height* h (the longest path down to a leaf) sinks at most h levels, at two comparisons per level. Count the nodes by height. In a perfect tree with n = 2ᵏ − 1 nodes, the nodes at height h number 2ᵏ⁻¹⁻ʰ. So the total number of comparisons is at most

2 · Σₕ₌₀ᵏ⁻¹ h · 2ᵏ⁻¹⁻ʰ = 2 · (2ᵏ − k − 1) = 2(n + 1) − 2k − 2 = **2n − 2k**,

using the identity Σₕ₌₀ᵏ⁻¹ h · 2ᵏ⁻¹⁻ʰ = 2ᵏ − k − 1, which follows by induction on k (adding one level doubles the sum and adds the new top term). The same sum is the shorthand "Σ h/2ʰ converges to 2": the work is a constant times n however large the tree. The repository's [linear-time build explanation](../../../../02_Data_Structures/01f_Trees_Heaps/03_heaps_priority_queue.md#why-building-a-heap-is-on-not-on-log-n--the-surprising-one) tells the same story with the table of nodes by height.

The worst case is reached when every element sinks to a leaf. A *decreasing* array does this for a min-heap (each element is larger than everything stored after it, and descendants come later), so heapify of decreasing arrays should cost exactly 2n − 2k:

```text
$ java DemoL08 heapify
perfect trees n = 2^k - 1: heapify of a DEcreasing array (every element sinks to a leaf) against 2n - 2k
k= 4 n=       15  comparisons=        22  2n-2k=        22  2n=        30
k=10 n=    1,023  comparisons=     2,026  2n-2k=     2,026  2n=     2,046
k=17 n=  131,071  comparisons=   262,108  2n-2k=   262,108  2n=   262,142
k=20 n=1,048,575  comparisons= 2,097,110  2n-2k= 2,097,110  2n= 2,097,150
n=1,000,000: three ways to build a heap, in comparisons
  random      bottom-up heapify  1,881,598 (1.882 n)   n inserts   2,281,236 (2.281 n)
  increasing  bottom-up heapify    999,999 (1.000 n)   n inserts     999,999 (1.000 n)
  decreasing  bottom-up heapify  1,999,974 (2.000 n)   n inserts  17,951,445 (17.951 n)
n=100,000, 20 random inputs: heapify averages 188,139 comparisons (1.881 n), at most 188,452; 2n = 200,000
sum of h/2^h for h = 0..59: 1.9999999999999998
```

The measured counts equal 2n − 2k exactly for all four sizes, so the bound is the true worst case on perfect trees. On random input heapify uses about 1.88n comparisons, always below 2n. Compare the last three rows with n inserts: on **random** input the inserts cost 2.28n, not much more than 1.88n, because random inserts rarely sift far; on **decreasing** input they cost 17.95n while heapify still costs 2n; on sorted input both cost n − 1. The guarantee, not the average, is the point: bottom-up construction is linear on *every* input, repeated insertion only on average over random inputs.

Heap sort ([L07 §8](L07_Sorting_II_Quicksort_Heapsort_Selection_Radix.md#8-heap-sort-array-and-tree-side-by-side)) uses exactly this build, then n extract-mins. The repository chapter on this question claimed that *most* inserts sift all the way up, which is true only for adversarial input; for random input the measurement above (2.28 comparisons per insert) says otherwise, and the chapter now states both cases.

🔬 **Section Challenge — Heap operations and construction**

**Challenge 1 (Compute):** A min-heap holds `[3, 8, 5, 12, 9, 6, 7]`. (a) Insert 4 and give the array and the number of comparisons. (b) Then run extract-min on the result and give the array and the number of comparisons.

<details><summary>Answer</summary>

(a) 4 goes to position 7, whose parent is position 3 (12): 4 < 12, swap (1 comparison); the new position 3 has parent position 1 (8): 4 < 8, swap (2); position 1 has parent position 0 (3): 4 < 3 is false (3 comparisons), stop. The array is `[3, 4, 5, 8, 9, 6, 7, 12]` with **3 comparisons** (⌊log₂ 8⌋ = 3, so this insert reached the bound).

(b) Extract 3. The last element, 12, goes to the root: `[12, 4, 5, 8, 9, 6, 7]`, size 7. Children of position 0: 4 and 5; 4 is smaller (1), 4 < 12 (2), swap: `[4, 12, 5, 8, 9, 6, 7]`. Children of position 1: positions 3 and 4 (8 and 9); 8 is smaller (3), 8 < 12 (4), swap: `[4, 8, 5, 12, 9, 6, 7]`. Position 3 has children at 7 and 8, beyond the size, so it stops. **4 comparisons**, array `[4, 8, 5, 12, 9, 6, 7]`.

</details>

**Challenge 2 (Prove):** Show that the number of nodes at height h in a perfect binary tree with n = 2ᵏ − 1 nodes is 2ᵏ⁻¹⁻ʰ, and use it to bound the comparisons of bottom-up heapify by 2n for n = 7.

<details><summary>Answer</summary>

Leaves (height 0) are the last level, which holds 2ᵏ⁻¹ nodes. Each step up halves the number of nodes (each node has two children), so height h has 2ᵏ⁻¹⁻ʰ nodes; at h = k − 1 there is 2⁰ = 1, the root. For n = 7 (k = 3): 4 leaves with no work, 2 nodes at height 1 with at most 2 comparisons each, 1 node at height 2 with at most 4: 2·2 + 4 = 8 = 2n − 2k = 14 − 6, below 2n = 14.

</details>

## 6. Decrease-key and the position map

Dijkstra's algorithm (L12) keeps, for every vertex, a tentative distance, and the vertices not yet finished live in a priority queue ordered by it. When the algorithm finds a shorter route to a vertex, it must **lower the priority of an item that is already inside the queue**. This is **decrease-key**: given an item and a new priority that is smaller than the current one, restore heap order.

The repair is easy once you know where the item is: lowering a priority can only violate order *upwards*, so set the new priority and sift up from the item's position, at most ⌊log₂ n⌋ comparisons. The hard part is the first half. The caller holds an item (a vertex number), not an array index, and sift-up and sift-down keep moving items.

**Without a position map**, finding the item means scanning the array. The program below measures that, and the two ways of decreasing keys built up in this section (an indexed heap, and lazy deletion in `java.util.PriorityQueue`) on 100,000 items and 500,000 random decrease requests (a request is *applied* when the new priority is lower than the old one):

```text
$ java DemoL08 decrease
indexed heap: n=100,000, 500,000 decrease-keys requested, 499,923 applied (new priority below the old one)
  decrease-keys: 775,389 comparisons (1.55 each); 100,000 extract-mins: 2,831,260 comparisons (28.31 each); heap size never above 100,000
lazy deletion (java.util.PriorityQueue, new entry per decrease): inserts 227,968 comparisons; 499,923 decreases (pushes) 1,671,196 comparisons (3.34 each);
  queue peaked at 599,923 entries; 599,841 polls to get all 100,000 keys out (499,841 stale); 20,072,800 comparisons (33.46 per poll)
  same priorities extracted in the same order by both: true
  totals: indexed heap 3,794,702 (heapify 188,053 + decreases 775,389 + extracts 2,831,260); lazy 21,971,964 (inserts 227,968 + pushes 1,671,196 + polls 20,072,800)
no position map: finding the key by scanning the array examined 49,818 positions per decrease-key on average (n/2 = 50,000), over 2,000 decreases
```

The last line is the point of the first half: a scan examines n/2 positions on average, so decrease-key would cost Θ(n), and Dijkstra with a scan would be no better than the unsorted array of Section 2.

**The position map.** Keep the items numbered 0 … n − 1 (vertex numbers already are) and store, next to the heap array, an array `pos` with `pos[key]` = the array position of the item, or −1 if it is not in the heap. The two arrays are inverse to each other:

> `heap[pos[k]] == k` for every item k in the heap, and `pos[heap[i]] == i` for every position i.

```mermaid
flowchart LR
    subgraph HEAP["heap array: position to item"]
        h0["heap[0] = key 8"]
        h1["heap[1] = key 6"]
        h2["heap[2] = key 4"]
        h3["heap[3] = key 2"]
    end
    subgraph POS["pos array: item to position"]
        q8["pos[8] = 0"]
        q6["pos[6] = 1"]
        q4["pos[4] = 2"]
        q2["pos[2] = 3"]
    end
    h3 -->|"item"| q2
    q2 -->|"position"| h3
    h1 -->|"item"| q6
    q6 -->|"position"| h1
```

**How to read this diagram.** The left box is the heap array after the five extractions of the trace in Section 4; the right box holds the matching `pos` entries from the line `positions of keys now`. Each pair of arrows is one round trip: `heap[3]` says "key 2", and `pos[2]` says "position 3", where you started (two of the four round trips are drawn). The thing to notice is that the two arrays always describe one placement, so **every swap must update both**: a single forgotten assignment breaks the round trip for an item that moved.

With the map, decrease-key is two lines, and a single swap function that keeps the invariant is the only place that moves items:

```java
void swap(int i, int j) {
    int a = heap[i], b = heap[j];
    heap[i] = b; heap[j] = a;
    pos[b] = i;  pos[a] = j;                  // both directions, every time
}

void decreaseKey(int key, long newPriority) { // newPriority <= prio[key]
    prio[key] = newPriority;
    siftUp(pos[key]);                          // lowering can only break order upwards
}
```

The last line of the trace in Section 4 shows one. After five extractions the heap is `[60, 70, 90, 80]` and key 2 (priority 80) sits at position 3. Decreasing it to 5 swaps it with its parent at position 1 (70) and then with the root (60): two comparisons, and `pos` ends as `[-1, -1, 0, -1, 2, -1, 3, -1, 1]`. In the random workload above, the 499,923 applied decreases cost **1.55 comparisons each** (775,389 in total), far below the bound ⌊log₂ n⌋ = 16, because a random decrease rarely lifts an item far; the worst case, a decrease to a new overall minimum, costs the full depth (Section 7).

The map costs one `int` per item and requires small integer items; for arbitrary objects use a hash table from item to position (L04), adding expected O(1) per swap. The same machinery gives **increase-key** (sift *down*) and **arbitrary deletion** (swap with the last element, shrink, sift up or down); the lab implements decrease-key only.

### What `java.util.PriorityQueue` offers instead

`java.util.PriorityQueue` ([the Java chapter](../../../../07_Modern_Java/Ch08_Collections_Internals.md#9-priorityqueue--binary-heap) lists its operations and their costs) is a binary heap in an array whose interface has no decrease-key: positions are hidden, so there is no way to say "this item". Its `remove(Object)` must first *find* the object by scanning the array with `equals`, and editing the priority of an element already inside does nothing for the queue's order:

```text
$ java DemoL08 pitfalls
PriorityQueue.remove(Object) on a queue of 100,000: 53,620 equals() calls per removal on average (n/2 = 50,000)
priorities 5 3 8 1 9 2 7, the 9 edited to 0 inside the queue; polled in the order: 1 2 3 0 5 7 8 
12 items of equal priority inserted as 0..11 come out as: 0 11 10 9 8 7 6 5 4 3 2 1 
```

The first line shows that remove-then-add is a Θ(n) decrease-key. The second shows the silent failure of editing in place: the 0 should have come out first but came out fourth, because the queue never moved it. (The third line is about ties and is used in Section 10.)

The standard workaround, and the one L12 uses for Dijkstra, is **lazy deletion**: never decrease anything. Insert a *new* entry (priority, item) with the lower priority, leave the old one in the queue, and when an entry is polled, discard it if it is **stale**: the item was already finished, or the entry's priority is not the item's current best. In the measurement above the lazy queue grows to 599,923 entries, polls 599,841 times (499,841 stale) and uses 21,971,964 comparisons against 3,794,702 for the indexed heap (heapify, decreases, extractions): a factor of 5.8. Both extract the same priorities in the same order, which is the correctness check. The factor is large because this workload lowers every item about five times before the first extraction; in Dijkstra's algorithm the decreases come between extractions and many are never needed, so the gap on real graphs can be smaller, and lazy deletion remains the simplest correct choice when the library queue is all you have. Its price is memory for n + m entries instead of n, and the extra polls.

🔬 **Section Challenge — Position maps and lazy deletion**

**Challenge 3 (Trace):** The heap of the diagram holds keys 8, 6, 4, 2 at positions 0 to 3 with priorities 60, 70, 90, 80. A buggy `swap` updates `pos[b]` but forgets `pos[a]`. Show what `decreaseKey(2, 65)`, then `decreaseKey(2, 50)`, then `extractMin()` do.

<details><summary>Answer</summary>

Initially `pos[2] = 3`. `decreaseKey(2, 65)`: key 2 at position 3 has the parent at position 1 (key 6, priority 70), so it swaps up; the buggy swap sets `heap[3] = 6`, `heap[1] = 2` and `pos[6] = 3` but leaves `pos[2] = 3` (it should be 1). The root's priority is 60, so it stops: the heap `[8, 2, 4, 6]` with priorities `[60, 65, 90, 70]` is correct, but `pos[2]` is stale. `decreaseKey(2, 50)` starts at `pos[2] = 3`, which holds key 6 (priority 70), not smaller than its parent (key 2, now 50), so nothing moves: the root (60) is larger than its child (50). `extractMin()` returns key 8 (60) although key 2 has 50. The error appears two operations after the missing assignment, which is why the grader checks `contains`, priorities and heap order after every operation.

</details>

**Challenge 4 (Compute):** A graph algorithm performs n = 1,000 extract-mins and m = 100,000 decrease-keys. Give the worst-case comparison bound for an indexed binary heap and for a lazy-deletion queue, ignoring the initial n inserts in both. Use ⌊log₂ 1,000⌋ = 9 and ⌊log₂ 101,000⌋ = 16, and assume the lazy queue holds at most n + m entries, each inserted once and polled once.

<details><summary>Answer</summary>

Indexed heap: the extractions cost at most 1,000 · 2 · 9 = 18,000 comparisons and the decreases at most 100,000 · 9 = 900,000, in all **at most 918,000**. Lazy queue: each of the m decreases is an insert of at most 16 comparisons, 1,600,000; each of the at most 101,000 entries is polled once at at most 2 · 16 = 32 comparisons, 3,232,000; in all **at most 4,832,000**, about 5 times the indexed bound. Both are worst cases; on random decreases the average decrease-key costs about 1.5 comparisons (measured above), so the real gap can be wider.

</details>

## 7. d-ary heaps: trading depth against width

A binary tree is not sacred. In a **d-ary heap** every node has up to d children; the derivation of Section 3 gives children d·i + 1 … d·i + d and parent ⌊(i − 1)/d⌋, and the height drops to about log_d n. The two operations pay differently:

- **Sift-up** compares with the parent once per level: at most log_d n comparisons, *fewer* as d grows.
- **Sift-down** must find the smallest of d children (d − 1 comparisons) and compare it with the sinking element (one more): d comparisons per level, d · log_d n in all, which *grows* with d once d is 4 or more.

So large d favours **decrease-key and insert** (sift-up work), and small d favours **extract-min**. Measure it with 200,000 items and three workloads. W1: build with heapify, then n extract-mins. W2: heapify, then 1,000,000 decrease-keys of random items to random lower priorities, then n extract-mins. W3 is W2 with the decreases chosen as badly as possible: each makes its item the new overall minimum, so it sifts to the root.

```text
$ java DemoL08 dary
n=200,000 keys; W1 = heapify then n extract-mins; W2 = heapify, 1,000,000 decrease-keys (random key to a random lower priority), then n extract-mins
  d   height   W1 build   W1 extracts   W1 total   |  W2 decreases   W2 extracts   W2 total   |  W3 decreases   W3 total
  2      17     376,915     6,063,040   6,439,955   |     1,549,234     6,062,965   7,989,114   |    15,688,403   22,127,631
  3      11     293,872     5,895,573   6,189,445   |     1,310,208     5,894,642   7,498,722   |    10,334,904   16,523,655
  4       9     263,995     6,325,271   6,589,266   |     1,224,974     6,324,410   7,813,379   |     8,416,662   15,005,468
  8       6     228,223     8,689,147   8,917,370   |     1,116,134     8,690,504   10,034,861   |     5,786,442   14,702,948
 16       5     213,279    13,436,058   13,649,337   |     1,063,908    13,435,266   14,712,453   |     4,627,018   18,272,894
 32       4     206,495    22,441,567   22,648,062   |     1,035,573    22,455,312   23,697,380   |     3,825,269   26,477,977
```

Read the table column by column. **Extraction** (W1) is cheapest at d = 3 (6,189,445 comparisons in total), with d = 2 and d = 4 close behind and everything beyond clearly worse: the W1 total at d = 32 is 3.5 times that at d = 2. This matches the formula: one extraction costs at most d · log_d n = (d / ln d) · ln n, and d / ln d is smallest at d = e ≈ 2.72; at the integers it is 2.885 for d = 2 and d = 4, and 2.731 for d = 3. **Decreases** go the other way: the worst-case column W3 falls steadily with d (15,688,403 → 3,825,269), and even the random decreases of W2 get cheaper (1,549,234 → 1,035,573). The **total** of W3 is smallest at d = 8 (14,702,948, against 22,127,631 for d = 2 and 26,477,977 for d = 32), because the savings on decreases outweigh the dearer extractions until extractions dominate.

The rule that follows: with n extractions and m decrease-keys the worst-case bound is about (d · n + m) · log_d n, so the best d grows with m / n. For random decreases, which cost only 1.0 to 1.5 comparisons each, the effect nearly vanishes and d = 3 wins in total (W2: 7,498,722). Sheet 4 asks you to minimise the bound for given n and m. These are comparison counts; fewer levels also mean fewer memory accesses, an argument for d = 4 or more in practice that this lecture does not test.

## 8. Binomial heaps: merging queues quickly

Everything so far supports insert, extract-min and decrease-key in O(log n), but one operation is slow: **meld**, merging two priority queues into one. With arrays you concatenate and re-heapify, Θ(n + n′) work. A structure that melds in O(log n) matters when queues are combined often (merging the work queues of two machines); the **binomial heap** gets it by borrowing an idea from the binary counter.

### Binomial trees

A **binomial tree** B_k is defined recursively. B₀ is a single node. B_k is obtained by **linking** two copies of B_{k−1}: compare their roots (one comparison), and make the root with the larger priority a new child of the other root. The comparison preserves heap order. Two facts follow by induction:

- B_k has **2ᵏ nodes** (two copies of 2ᵏ⁻¹).
- The root of B_k has exactly k children, which are roots of B_{k−1}, B_{k−2}, …, B₀: the new child is a B_{k−1}, and the k − 1 children the other root already had are B_{k−2}, …, B₀.

The name comes from the level sizes: the number of nodes at depth j is the binomial coefficient C(k, j). For B₄ the program below walks a real tree, built by 16 inserts, and counts 1, 4, 6, 4, 1 nodes per depth. The height is k = log₂(size).

```mermaid
flowchart TD
    a["B3 (root)"] --> b["B2"]
    a --> c["B1"]
    a --> d["B0"]
    b --> e["B1"]
    b --> f["B0"]
    e --> g["B0"]
    c --> h["B0"]
```

**How to read this diagram.** The picture is the tree B₃, with eight nodes; each node is labelled with the binomial tree rooted at it. The root has three children, B₂, B₁ and B₀, as the recursive definition says. Follow the left branch: the B₂ has children B₁ and B₀, and the B₁ has the single child B₀. The thing to notice is that B₃ is two copies of B₂ joined at the roots: one copy is the left child b with all of its descendants, and the other is the root a together with c, d and h, which is also a B₂.

### The heap is a binary counter

A **binomial heap** is a collection of heap-ordered binomial trees with **at most one tree of each size**. The binary representation of n says which: n = 13 = 1101₂ = 8 + 4 + 1 means a B₃, a B₂ and a B₀. A heap with n elements has at most ⌊log₂ n⌋ + 1 trees, one per 1 bit, so its minimum is one of at most ⌊log₂ n⌋ + 1 roots.

**Meld is binary addition.** To meld two heaps, go through the ranks 0, 1, 2, … like a ripple-carry adder. At rank r there are at most three trees of rank r: one from each heap and one carried from rank r − 1. Keep one (if there are one or three) and link the other two into a tree of rank r + 1, which is the carry. Each link is one comparison, there are about log₂(n + n′) ranks, and nothing else costs anything, so **meld takes O(log n) comparisons**. **Insert is meld with a B₀**: adding 1 to the counter. The cost of an insert is the number of trailing 1 bits of the old size, which is the number of carries in the increment.

```mermaid
flowchart LR
    s["old heap: n = 7, trees B2 + B1 + B0"] --> l0["link B0 + new B0 gives B1"]
    l0 --> l1["link B1 + B1 gives B2"]
    l1 --> l2["link B2 + B2 gives B3"]
    l2 --> r["new heap: n = 8, one tree B3"]
```

**How to read this diagram.** It is the insertion of one element into a binomial heap of seven elements, in the order the links happen. The old heap has one tree of each of the ranks 0, 1 and 2 (7 = 111₂). The new element is a B₀ that meets the old B₀ and forms a B₁, which meets the old B₁ and forms a B₂, which meets the old B₂ and forms a B₃. This is the counter going from 0111 to 1000 with three carries. The thing to notice is that the expensive insert is the one that *removes* the trees that made it expensive; the next insert finds no B₀ and costs nothing.

**Extract-min** scans the roots for the smallest (at most ⌊log₂ n⌋ comparisons) and removes that root. Its children, B_{k−1} … B₀, are themselves a binomial heap of 2ᵏ − 1 elements, which is melded back into the rest with at most k more links. In all this is **at most 2⌊log₂ n⌋ comparisons**, the same bound as the binary heap. **Decrease-key** works as in the binary heap, by sifting up through parent pointers (swapping contents), at most k ≤ ⌊log₂ n⌋ comparisons because a tree of rank k has height k; this bound is derived here, not measured.

### Insert in amortised O(1)

A single insert can cost k links. Use the **potential method** (L02) with Φ = the number of trees. An insert that performs c links costs c + 1 steps (one to create the B₀ and one per link) and changes the number of trees by 1 − c (one new tree, and every link removes one). Its amortised cost is

(c + 1) + (1 − c) = **2**, independent of c,

and Φ ≥ 0 starts at 0, so n inserts cost at most 2n in all. Equivalently: each link reduces the number of trees by one, the heap ends with popcount(n) trees (the number of 1 bits), and n trees were created, so n inserts perform exactly **n − popcount(n)** links. Measure it, together with meld and extraction:

```text
$ java DemoL08 binomial
16 inserts -> trees B4; nodes per depth in that tree: 1 4 6 4 1
13 inserts -> trees B3 B2 B0   (13 = 1101 in binary); links so far 10
insert cost: links per insert = number of trailing 1 bits of the old size
  n=    1,000: total links       994 = n - popcount(n) = 1,000 - 6; max links in one insert 9; amortised 0.994 per insert
  n=  100,000: total links    99,994 = n - popcount(n) = 100,000 - 6; max links in one insert 16; amortised 1.000 per insert
  n=1,000,000: total links   999,993 = n - popcount(n) = 1,000,000 - 7; max links in one insert 19; amortised 1.000 per insert
  one insert into a heap of 2^16 - 1 = 65,535 elements: 16 links; trees afterwards: B16
  n=100,000 random inserts: binomial 99,994 comparisons, binary heap 228,334 comparisons
  n=100,000 decreasing inserts: binomial 99,994 comparisons, binary heap 1,468,946 comparisons
  n=100,000 extract-mins: binomial 2,022,058 comparisons (20.22 each), binary heap 2,831,486 (28.31 each)
meld 65,535 + 65,535: binomial 16 comparisons (B15 B14 B13 B12 B11 B10 B9 B8 B7 B6 B5 B4 B3 B2 B1 B0) + (B15 B14 B13 B12 B11 B10 B9 B8 B7 B6 B5 B4 B3 B2 B1 B0) -> (B16 B15 B14 B13 B12 B11 B10 B9 B8 B7 B6 B5 B4 B3 B2 B1); binary heap (concatenate, then heapify) 246,883 comparisons
meld 100,000 + 50,000: binomial 4 comparisons (B16 B15 B10 B9 B7 B5) + (B15 B14 B9 B8 B6 B4) -> (B17 B14 B11 B8 B7 B6 B5 B4); binary heap (concatenate, then heapify) 282,574 comparisons
meld 1,000,000 + 1,000,000: binomial 7 comparisons (B19 B18 B17 B16 B14 B9 B6) + (B19 B18 B17 B16 B14 B9 B6) -> (B20 B19 B18 B17 B15 B10 B7); binary heap (concatenate, then heapify) 3,762,754 comparisons
```

Reading the output. The 13 inserts left the trees B₃, B₂ and B₀, as 1101₂ predicts, after 13 − 3 = 10 links. The **amortised cost** is one link per insert, the total is exactly n − popcount(n), and yet the worst single insert costs ⌊log₂ n⌋ links (9, 16, 19); inserting into a heap of 2¹⁶ − 1 elements makes 16 links and leaves one tree B₁₆. An amortised bound is a statement about sequences, not about one operation ([L02 §15](L02_Dynamic_Arrays_And_Amortised_Analysis.md#15-what-an-amortised-bound-promises-and-what-it-does-not)). On inserts the binomial heap needs far fewer comparisons than the binary heap (99,994 against 228,334 on random priorities, 1,468,946 on decreasing ones) because its insert cost does not depend on the priorities; on extract-min it also used fewer here (20.22 against 28.31 each). Comparisons are not the whole cost: binomial nodes carry child and parent pointers while the binary heap is a flat array, and that difference is not measured here.

The **meld** lines carry the point of the structure: two heaps of 65,535 elements meld with 16 comparisons, 100,000 with 50,000 with 4, two of a million with 7, while concatenating and re-heapifying costs 246,883, 282,574 and 3,762,754. Each link removes one tree, so a meld makes popcount(a) + popcount(b) − popcount(a + b) links: for the second job 6 + 6 − 8 = 4, for the first 16 + 16 − 16 = 16.

### Fibonacci and pairing heaps, as stated results

Two further queues are mentioned in the repository's [overview of heap variants](../../../../02_Data_Structures/02b_DS_Variants_Advanced/04_heap_variants.md#heap-variants--complete-guide); they are **stated here without proof, and nothing about them was run**. The **Fibonacci heap** (Fredman and Tarjan, 1987) supports insert, meld and decrease-key in amortised O(1) and extract-min in amortised O(log n), which gives Dijkstra's algorithm O(m + n log n) where the binary heap gives O(m log n); it is much more involved than a binomial heap, and the literature reports large constant factors. **Pairing heaps** are a simpler relative often reported to be fast in practice. Whether either pays on a given machine is a measurement to make, not a consequence of the bound.

🔬 **Section Challenge — Binomial heaps**

**Challenge 5 (Compute):** A binomial heap holds 11 elements and is melded with one holding 6. Give the trees before and after, and the number of links.

<details><summary>Answer</summary>

11 = 1011₂ has B₃, B₁, B₀; 6 = 110₂ has B₂, B₁. Add rank by rank. Rank 0: only the B₀ of the first heap; keep it. Rank 1: a B₁ from each heap and no carry: link them (1 link) into a B₂, which is carried. Rank 2: the B₂ of the second heap and the carry: link (2 links) into a B₃, carried. Rank 3: the B₃ of the first heap and the carry: link (3 links) into a B₄, carried. Rank 4: just the carry; keep it. Result: 17 = 10001₂, trees B₄ and B₀. **Three links.** The identity popcount(11) + popcount(6) − popcount(17) = 3 + 2 − 2 = 3 confirms it.

</details>

**Challenge 6 (Choose):** Name the priority queue you would use in each case and say why: (a) a simulator inserting and extracting a million events in the usual interleaved pattern; (b) Dijkstra on a graph with 10⁵ vertices and 10⁶ edges, if all you have is `java.util.PriorityQueue`; (c) a system that merges the queues of thousands of workers every second.

<details><summary>Answer</summary>

(a) A **binary heap** in an array: insert and extract-min in O(log n) with a small constant and contiguous memory; no decrease-key is needed. (b) `PriorityQueue` with **lazy deletion**: it needs no position map and is correct; the cost is up to n + m entries and stale polls, as measured in Section 6. An indexed heap would save comparisons at the price of writing it (Lab 4). (c) A **binomial heap**: meld in O(log n) against Θ(n) for an array heap. If melds are rare, the binary heap's simplicity wins; the decision depends on the ratio of melds to other operations.

</details>

## 9. Top-k: a heap of bounded size

To find the k largest of n items without sorting, keep a **min-heap of size k** holding the best k seen so far; its root is the smallest of them. For each further item, compare it with the root (one comparison); if it is larger, replace the root and sift down, otherwise discard it. Counts for n = 1,000,000 random priorities (the program also checks the result against sorting):

```text
$ java DemoL08 topk
n=1,000,000 random priorities; log2(n!) = 18,488,885 is the fewest comparisons any comparison sort can make
  k=     10:  1,000,499 comparisons in total (1.000 per element; heap build 14); root replaced 110 times (expected 115); result equals the k largest: true
  k=  1,000:  1,118,659 comparisons in total (1.119 per element; heap build 1,855); root replaced 6,944 times (expected 6,907); result equals the k largest: true
  k=100,000:  8,088,849 comparisons in total (8.089 per element; heap build 188,374); root replaced 230,457 times (expected 230,258); result equals the k largest: true
```

Almost every element costs exactly one comparison, because item number i beats the current k-th best with probability k / i; summing over i > k gives the `expected` number of replacements, close to the measured one. Each replacement costs at most 2 log₂ k more comparisons. For k = 10 the whole pass costs 1.0 comparison per element, against log₂(n!) = 18,488,885 for a full sort; for k = 100,000 it costs 8.1, and the advantage shrinks as k approaches n. [The top-k pattern chapter](../../../../04_Patterns_Templates/31_Top_K_And_Two_Heaps_Pattern.md) shows the same idea as a reusable template with interview problems.

## 10. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| After a decrease-key, `extractMin` returns the wrong item | `swap` did not update `pos` for both items | After every operation check `heap[pos[k]] == k` and heap order | One `swap` that updates both arrays |
| Heap order broken for some sizes or at the root | 1-based child formulas (2i, 2i + 1) in a 0-based array, or the reverse | Print the children of positions 0 and 1; test n = 1, 2, 3 | One convention: children 2i + 1 and 2i + 2 |
| Building a heap from a large array is slow | n repeated inserts on adversarial (descending) input | Count comparisons against 2n | Bottom-up heapify |
| "Decrease-key" on `java.util.PriorityQueue` is slow, or an edited priority has no effect | `remove(Object)` scans; an object mutated inside the queue is never re-sifted (Section 6) | Count `equals` calls; poll everything and check the order | Immutable entries with lazy deletion, or an indexed heap |
| Lazy deletion processes a vertex twice, or the queue grows without bound | Stale entries are not skipped when polled, or pile up below the top | Compare the polled priority with the item's current best; log queue size against live items | Skip stale entries; rebuild when they outnumber live ones |
| Equal priorities come out in arbitrary order (12 items inserted as 0 … 11 came out `0 11 10 …`) | Heap order is non-strict | Insert equal priorities and print the order | Compare (priority, arrival number) pairs |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A heap is a sorted array." | Only each parent is at most its children. In `[10, 30, 20, …]` the root's children 30 and 20 are in no order (section 3). |
| "Extract-min costs about the same as insert." | Insert needs at most ⌊log₂ n⌋ comparisons, extract-min at most 2⌊log₂ n⌋, and on random input at n = 10⁶ they average 2.28 and 34.91 (section 4). |
| "Heapify is Θ(n log n), since n items each sink about log n levels." | Half of the positions are leaves and sink 0 levels, a quarter sink at most 1: the total is at most 2n − 2k for n = 2ᵏ − 1 (section 5). |
| "A larger d is always better for a d-ary heap." | Extractions cost d comparisons per level, so for heapify followed by extractions (W1) d = 3 was cheapest; a larger d pays when sift-up work dominates, as with many decreases (W3, cheapest at d = 8) (section 7). |
| "Amortised O(1) insert means every insert is cheap." | One insert into a binomial heap of 65,535 elements made 16 links; the bound holds for the sequence, not for one operation (section 8). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Priority queue** | a set of items with priorities that supports insert and extract-min |
| **Binary min-heap** | a complete binary tree in which every node's priority is at most that of its children |
| **Complete tree** | every level full except possibly the last, which is filled from the left |
| **Sift-up, sift-down** | swap an item with its parent (or with its smaller child) until heap order holds again |
| **Decrease-key** | lower the priority of an item that is already in the queue, then sift up |
| **Position map** | an array that stores, for each item, its position in the heap array |
| **Binomial tree B_k** | two copies of B_{k−1} linked at the roots; it has 2ᵏ nodes |
| **Meld** | merge two priority queues into one |

## 11. The lecture on one page

- A sorted array makes insert Θ(n) in element moves, an unsorted array makes extract-min Θ(n) in comparisons; the **binary heap** makes both O(log n) (3,059,393 comparisons against 4,999,950,000 for n = 100,000, unsorted).
- A heap is a **complete tree with heap order** in an array: children 2i + 1 and 2i + 2, parent ⌊(i − 1)/2⌋, height ⌊log₂ n⌋. Insert sifts up (at most ⌊log₂ n⌋ comparisons); extract-min moves the last element to the root and sifts down (at most 2⌊log₂ n⌋). Both bounds were reached.
- **Bottom-up heapify** costs at most 2n − 2k comparisons for n = 2ᵏ − 1; n inserts cost 17.95n on descending input.
- **Decrease-key** needs a **position map** updated by every swap, then a sift-up. `java.util.PriorityQueue` has none; lazy deletion cost 5.8 times more comparisons on the measured workload.
- **d-ary heaps**: sift-down costs d comparisons per level, sift-up one; d = 3 minimises extractions, larger d wins when worst-case decreases dominate.
- A **binomial heap** is a binary counter of binomial trees: meld in O(log n) (16 comparisons against 246,883 for concatenate-and-heapify), insert amortised O(1) (exactly n − popcount(n) links). Fibonacci and pairing heaps are stated results only.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in parentheses.

1. In a binary heap stored from position 0, what are the parent and the children of position 11, and how many levels does a heap of 1,000 items have below the root? (3)
2. Build a heap from `[9, 7, 5, 3, 1]` by bottom-up heapify. Give the array and the number of comparisons. (5)
3. In the heap `[10, 30, 20, 40, 90, 80, 70, 50, 60]` the item at position 4 (priority 90) gets the priority 5. Give the array, the number of comparisons and the number of items whose position changed. (6)
4. You need the 10 largest of 1,000,000 numbers. About how many comparisons does a min-heap of size 10 use, and why is sorting a poor idea? (9)
5. You must lower the priority of an item inside a `java.util.PriorityQueue`. Name one way that silently fails and two ways that work, with what each costs. (6)

<details><summary>Answers with reasons</summary>

1. The parent is ⌊(11 − 1)/2⌋ = 5. The children are 2 · 11 + 1 = 23 and 2 · 11 + 2 = 24. A heap of 1,000 items has ⌊log₂ 1,000⌋ = 9 levels below the root (2⁹ = 512 ≤ 1,000 < 1,024).
2. The last non-leaf is position ⌊5/2⌋ − 1 = 1. Position 1 holds 7 with children 3 and 1: 1 is smaller (1), swap (2): `[9, 1, 5, 3, 7]`. Position 0 holds 9 with children 1 and 5: 1 is smaller (3), swap (4): `[1, 9, 5, 3, 7]`. Position 1 now holds 9 with children 3 and 7: 3 is smaller (5), swap (6): `[1, 3, 5, 9, 7]`. Position 3 has no children. The array is `[1, 3, 5, 9, 7]` with 6 comparisons. (n = 5 is not of the form 2ᵏ − 1, so the formula 2n − 2k does not apply; 6 is below 2n = 10.)
3. The 5 sits at position 4, whose parent at position 1 holds 30: 5 < 30, swap (1). Its parent at position 0 holds 10: 5 < 10, swap (2). It is the root. The array is `[5, 10, 20, 40, 30, 80, 70, 50, 60]` with 2 comparisons. Three items changed position: the one now at 0 (from 4), the 10 (from 0 to 1) and the 30 (from 1 to 4). Each of them needs its `pos` entry updated.
4. About 1,000,000: nearly every number is compared once with the root and discarded (the measured count for k = 10 was 1,000,499). Sorting needs at least log₂(n!) = 18,488,885 comparisons in the worst case, about 18 times more.
5. Silent failure: changing the priority field of the object that is already inside; the queue never moves it (the 0 came out fourth in the measurement). Works at Θ(n): `remove(Object)` then `add`, because the removal scans the array (53,620 `equals` calls on average for 100,000 items). Works with a bigger queue: lazy deletion, which inserts a new entry and skips stale ones when polled; it cost 5.8 times the comparisons of an indexed heap in the measurement. (The indexed heap with a position map needs its own class: 1.55 comparisons per decrease.)

</details>

If all five are right, do [Lab 4](../labs/LAB4_Priority_Queues.md).

**Next:** L09 turns from "the smallest item" to "any item by key": binary search trees and AVL trees, which keep a whole ordered set searchable in O(log n) and answer questions a heap cannot, such as the successor of a key.

## Reading

- algs4 §2.4 *Priority Queues* (read before Lab 4).
- ODS Ch 10 *Heaps* (read before Sheet 4, Part A).
- Repository material used above: [why a heap fits in an array](../../../../02_Data_Structures/01f_Trees_Heaps/03_heaps_priority_queue.md#why-a-tree-fits-in-a-flat-array-with-no-pointers), [why building a heap is linear](../../../../02_Data_Structures/01f_Trees_Heaps/03_heaps_priority_queue.md#why-building-a-heap-is-on-not-on-log-n--the-surprising-one), [heap variants](../../../../02_Data_Structures/02b_DS_Variants_Advanced/04_heap_variants.md#heap-variants--complete-guide).

Section and chapter titles were checked against each book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the books'.
