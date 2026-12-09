> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 14 · Practice material: the seven exercise sheets in [`../exercises/`](../exercises/)

# B2-ADS — Final Exam

| | |
| --- | --- |
| **Duration** | 90 minutes, written, closed book (as in TUM IN0007). One handwritten A4 sheet of your own notes is **not** allowed; a non-programmable calculator is allowed for logarithms. |
| **Points** | 90 points: one point per minute. 45 points pass. |
| **Coverage** | Every learning outcome of the [syllabus](../README.md), mapped below. Questions are in the style of the exercise sheets; exercises marked ★★★ there are the best preparation. |
| **Model answers** | In the collapsed blocks after each question, each followed by **Grading** criteria. Every computed answer is reproduced by [`exam_check.py`](exam_check.py) (`python exam_check.py`, ends with `all exam answers reproduced`). |
| **Conventions** | Arrays are 0-indexed. log means log₂. Heaps are min-heaps stored in arrays with children of i at 2i + 1 and 2i + 2. Adjacency lists are in alphabetical or increasing order. |

| Question | Topic | Outcomes | Points |
| --- | --- | --- | --- |
| 1 | Analysis and recurrences | 1 | 10 |
| 2 | Dynamic arrays and choosing a structure | 2, 10 | 10 |
| 3 | Hashing with linear probing | 3 | 12 |
| 4 | Sorting and its lower bound | 4 | 12 |
| 5 | Binary heaps | 5 | 10 |
| 6 | Balanced search trees | 6 | 12 |
| 7 | Graph algorithms | 7, 8 | 14 |
| 8 | Dynamic programming and greedy | 9 | 10 |

---

## Question 1 — Analysis (10 points)

(a) (4 points) Give Θ-bounds, with a one-line justification each: T(n) = 2T(n/2) + n; T(n) = T(n/2) + 1; T(n) = 4T(n/2) + n; T(n) = 3T(n/3) + n².

(b) (3 points) How many times exactly does `count++` run in `for (i = 1; i <= n; i++) for (j = i; j <= n; j++) count++;`? Give the formula and the value for n = 100.

(c) (3 points) True or false, with a reason: 2ⁿ⁺¹ = O(2ⁿ); 2²ⁿ = O(2ⁿ); n log n = O(n^1.01).

<details><summary>Model answer</summary>

(a) **Θ(n log n)**: log n levels of the recursion tree, each costing n. **Θ(log n)**: log n halvings, constant work each. **Θ(n²)**: the leaves dominate; 4^(log n) = n² leaves, and the level costs n, 2n, 4n, … grow geometrically. **Θ(n²)**: the root dominates; the level costs n², n²/3, n²/9, … shrink geometrically.

(b) For each i, the inner loop runs n − i + 1 times, so the total is n + (n − 1) + … + 1 = **n(n + 1)/2 = 5,050** for n = 100.

(c) **True**: 2ⁿ⁺¹ = 2 · 2ⁿ, a constant factor. **False**: 2²ⁿ / 2ⁿ = 2ⁿ is unbounded. **True**: log n grows slower than any positive power, so log n ≤ n^0.01 for large n.

</details>

**Grading.** (a) 1 point per recurrence, only with a justification (recursion tree, master theorem case, or substitution). (b) 2 points for the formula, 1 for 5,050; "Θ(n²)" alone earns 1. (c) 1 point each, only with a reason.

---

## Question 2 — Dynamic arrays (10 points)

A dynamic array starts with capacity 1 and doubles its capacity when an append finds it full; growing copies every element.

(a) (2 points) How many element copies do 1,000 appends cause in total?

(b) (3 points) A variant halves the capacity as soon as a removal leaves size ≤ capacity/2. Starting from a full array with size = capacity = 1,024, a program alternates append and remove 1,000 times. How many copies happen, and why? What shrink rule avoids this?

(c) (3 points) With the shrink rule "halve when size ≤ capacity/4", show with the potential Φ = |2·size − capacity| that every operation has amortised cost at most 3 (a copy and a write each cost 1).

(d) (2 points) A program uses a FIFO queue of up to 10⁶ elements with 10⁸ operations in total. Compare an `ArrayList` with removal at index 0, a linked list, and a circular-buffer deque. Which do you choose, and why?

<details><summary>Model answer</summary>

(a) The array grows at sizes 1, 2, 4, …, 512, copying that many elements each time: 1 + 2 + … + 512 = **1,023 copies** (final capacity 1,024). In general fewer than 2n.

(b) The append finds the array full and grows to 2,048, copying 1,024. The remove leaves size 1,024 ≤ 2,048/2 and shrinks back, copying 1,024. Each pair costs 2,048 copies: **2,048,000** in total. The array thrashes because it grows and shrinks at the same boundary. Shrinking only at size ≤ capacity/4 leaves a gap of capacity/4 operations between a grow and the next shrink, so the copying can be charged to those operations.

(c) An append without growth: actual 1, Φ changes by at most 2, amortised ≤ 3. An append that grows from capacity c (size = c): actual c + 1; Φ goes from 2c − c = c to |2(c + 1) − 2c| = 2, so ΔΦ = 2 − c and the amortised cost is 3. A removal without shrink: actual 1, ΔΦ ≤ 2, amortised ≤ 3. A removal that shrinks from capacity c: before it, size = c/4 + 1 and Φ = c − 2(c/4 + 1) = c/2 − 2; it writes 1 and copies c/4 elements, and afterwards Φ = |2(c/4) − c/2| = 0. The amortised cost is c/4 + 1 − (c/2 − 2) = 3 − c/4 ≤ 3. Every operation is at most 3, so m operations cost at most 3m + Φ₀.

(d) `ArrayList.remove(0)` shifts all elements: up to 10⁶ moves per dequeue, about 10¹⁴ in total. A linked list is O(1) per operation but allocates a node per element. **A circular-buffer deque** (`ArrayDeque`) is O(1) amortised with contiguous storage and no per-element objects. It is the right choice.

</details>

**Grading.** (a) 2 points for 1,023 (1 for "about 2n" without the sum). (b) 1 point for the count, 1 for the boundary explanation, 1 for the ¼ rule. (c) 1 point per correctly analysed operation type (grow, shrink, plain), all three for 3. (d) 1 point for the choice, 1 for the costs of the alternatives.

---

## Question 3 — Hashing (12 points)

A hash table with m = 11 slots uses h(k) = k mod 11 and linear probing (try h(k), h(k) + 1, … modulo 11).

(a) (4 points) Insert 22, 1, 13, 11, 24, 33, 18 in this order. Give the final table.

(b) (3 points) Delete 13 with a tombstone. How many slots does a search for 24 inspect, and how many does an unsuccessful search for 35 inspect?

(c) (2 points) Why is it wrong to delete 13 by simply marking its slot empty?

(d) (3 points) For linear probing, the expected number of probes of an unsuccessful search at load factor α is approximately ½(1 + 1/(1 − α)²). Evaluate it for α = 0.5 and α = 0.9 and draw the practical conclusion. Then state the guarantee of a universal hash family for two different keys.

<details><summary>Model answer</summary>

(a) 22 → 0; 1 → 1; 13 → 2; 11 → 0, 1, 2 taken → **3**; 24 → 2, 3 taken → **4**; 33 → 0 … 4 taken → **5**; 18 → 7.

| slot | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| key | 22 | 1 | 13 | 11 | 24 | 33 | – | 18 | – | – | – |

(b) Slot 2 holds a tombstone. Search 24: slots 2 (tombstone, continue), 3, 4 (found): **3 probes**. Search 35: 35 mod 11 = 2, so slots 2, 3, 4, 5 and then 6, which is empty: **5 probes**, unsuccessful.

(c) An empty slot ends every search. 24 was placed at 4 *because* slots 2 and 3 were occupied when it was inserted. If slot 2 became empty, a search for 24 would stop there and wrongly report 24 as absent.

(d) α = 0.5: ½(1 + 4) = **2.5** probes; α = 0.9: ½(1 + 100) = **50.5** probes. Linear probing degrades sharply as the table fills, so keep α at or below about ½ to ¾ and resize before that. Universal hashing: for a function drawn at random from the family, **Pr[h(x) = h(y)] ≤ 1/m for every pair x ≠ y**. The expected chain length (with chaining) is then at most 1 + n/m for any fixed set of keys, whoever chose them.

</details>

**Grading.** (a) 4 points for the correct table; −1 per wrongly placed key. (b) 1.5 points per probe count. (c) 2 points, only with the "search stops at empty" reason. (d) 1 point per value with the conclusion, 1 for the universal-hashing guarantee stated as a probability over the random choice of h.

---

## Question 4 — Sorting (12 points)

(a) (4 points) Prove that every comparison sort needs at least ⌈log₂ n!⌉ comparisons in the worst case, and evaluate the bound for n = 5.

(b) (3 points) Merge sort (top-down, halves of sizes ⌊n/2⌋ and ⌈n/2⌉) sorts 8 elements. What is the largest number of comparisons it can make? Justify by counting the merges.

(c) (3 points) Partition [3, 8, 2, 5, 1, 4, 7, 6] with the Lomuto scheme around the last element as pivot. Give the array afterwards and the pivot's final index.

(d) (2 points) LSD radix sort sorts 10⁶ unsigned 32-bit keys with 8-bit digits, each pass a counting sort. How many passes, and how much work in total, counted as n + 2⁸ per pass?

<details><summary>Model answer</summary>

(a) A comparison sort is a binary decision tree whose leaves are the outputs. All n! orders of distinct keys must reach different leaves, so the tree has at least n! leaves. A binary tree of height h has at most 2^h leaves, so 2^h ≥ n! and h ≥ ⌈log₂ n!⌉. The height is the worst-case number of comparisons. For n = 5: ⌈log₂ 120⌉ = **7**.

(b) Merging runs of sizes p and q takes at most p + q − 1 comparisons. The four merges of 1 + 1 cost 1 each (4), the two merges of 2 + 2 cost at most 3 each (6), and the final 4 + 4 costs at most 7: **17** in total. The checker confirms 17 as the maximum over all 40,320 inputs.

(c) Scanning j = 0 … 6 and swapping elements smaller than 6 to the front gives [3, 2, 5, 1, 4, 8, 7, 6]. The final swap puts the pivot at index 5: **[3, 2, 5, 1, 4, 6, 7, 8], pivot at index 5**.

(d) 32 / 8 = **4 passes**, each n + 2⁸ = 1,000,256 steps: **4,001,024** in total, linear in n. That is fewer than the ⌈log₂ 10⁶!⌉ ≈ 1.85 × 10⁷ comparisons any comparison sort needs; there is no contradiction, because radix sort does not compare keys.

</details>

**Grading.** (a) 3 points for the decision-tree argument (leaves ≥ n!, leaves ≤ 2^h), 1 for 7. (b) 2 for the per-merge bound p + q − 1 applied at each level, 1 for 17. (c) 2 for the array, 1 for the index. (d) 1 for the passes, 1 for the total.

---

## Question 5 — Binary heaps (10 points)

(a) (4 points) Build a min-heap bottom-up from [9, 4, 7, 1, 8, 2, 6, 3, 5]. Give the array after heapify and explain why bottom-up heapify costs O(n), not O(n log n).

(b) (3 points) Perform extract-min on your heap. Give the returned value and the new array.

(c) (3 points) Dijkstra needs decrease-key. Explain why a binary heap needs an extra array for it, what that array stores, and the cost of decrease-key.

<details><summary>Model answer</summary>

(a) Sift down the parents at indices 3, 2, 1, 0 in that order. Index 3 (value 1) is already smaller than its children 3 and 5. Index 2 (7) swaps with its child 2. Index 1 (4) swaps with its child 1, and at index 3 it is larger than its child 3, so it swaps again and comes to rest at index 7. Index 0 (9) sinks past 1, 3 and 4 and also ends at index 7, pushing 4 up. Result: **[1, 3, 2, 4, 8, 7, 6, 9, 5]**. *Cost:* a node at height j sinks at most j levels, and there are about n/2^(j+1) nodes at height j, so the total is n · Σ j/2^(j+1) ≤ n. Most nodes are near the bottom and sink little.

(b) It returns **1**. Move the last element, 5, to the root and sift it down: 5 swaps with its smaller child 2 (index 2); its new children at indices 5 and 6 are 7 and 6, both larger, so it stops. The array is **[2, 3, 5, 4, 8, 7, 6, 9]**.

(c) decrease-key(v, k) must find v's slot in the heap, and searching the array costs O(n). An **index (position) array** pos[v] stores v's current slot and is updated on every swap. Then decrease-key sets the key and sifts up from pos[v] in **O(log n)**.

</details>

**Grading.** (a) 3 points for the array (2 if one sift is incomplete), 1 for the O(n) argument. (b) 1 for the value, 2 for the array. (c) 1 for why a search is needed, 1 for the position array kept up to date on swaps, 1 for O(log n).

---

## Question 6 — Balanced search trees (12 points)

Here the height of a single node is 0, and an AVL tree requires |height(left) − height(right)| ≤ 1 at every node.

(a) (5 points) Insert 1, 2, 3, 4, 5, 6, 7 in this order into an empty AVL tree. Name each rotation (where and which kind), and draw the final tree. How many rotations happen in total?

(b) (4 points) Let N(h) be the smallest number of nodes of an AVL tree of height h. Give the recurrence, compute N(0) … N(5), and explain how it proves that the height is O(log n).

(c) (3 points) In an (a, b)-tree, every node except the root has at least a children, the root has at least 2, and the n keys define n + 1 leaves at the same depth h. Show that h ≤ 1 + log_a((n + 1)/2), and evaluate it for a = 100 and n = 10⁹. What does it mean for a database index?

<details><summary>Model answer</summary>

(a) Insert 3: node 1 is right-right heavy, so **rotate left at 1**; 2 becomes the root. Insert 5: node 3 is right-right heavy, so rotate left at 3. Insert 6: the root 2 is right-right heavy, so rotate left at 2; 4 becomes the root. Insert 7: node 5 is right-right heavy, so rotate left at 5. **4 single left rotations**; the result is the perfect tree with root 4, children 2 and 6, and leaves 1, 3, 5, 7 (height 2).

(b) The fewest nodes at height h: a root, one subtree of height h − 1 and, as unbalanced as allowed, one of height h − 2. So **N(h) = N(h − 1) + N(h − 2) + 1**, with N(0) = 1 and N(1) = 2, giving **1, 2, 4, 7, 12, 20**. N(h) + 1 satisfies the Fibonacci recurrence, so N(h) grows like φ^h with φ ≈ 1.618. Hence n ≥ N(h) ≥ c·φ^h, so h ≤ log_φ n + O(1) ≈ 1.44 log₂ n.

(c) Depth 0 holds 1 node, depth 1 at least 2, depth i at least 2a^(i−1). The leaves at depth h therefore number at least 2a^(h−1), so n + 1 ≥ 2a^(h−1), which rearranges to h ≤ 1 + log_a((n + 1)/2). For a = 100 and n = 10⁹: 1 + log₁₀₀(5 × 10⁸) ≈ 1 + 4.35 = 5.35, so **h ≤ 5**. A lookup among a billion keys reads at most 5 nodes, that is 5 disk blocks if each node fills one block, and the top levels usually stay cached.

</details>

**Grading.** (a) 1 point per correct rotation, 1 for the final tree. (b) 1 for the recurrence, 1 for the values, 2 for the step from Fibonacci growth to O(log n). (c) 2 for the counting argument, 1 for "at most 5" with its meaning.

---

## Question 7 — Graphs (14 points)

(a) (4 points) A directed graph has edges s→a (4), s→b (1), b→a (2), a→c (1), b→c (5), c→t (3). Run Dijkstra from s; give the settling order and the distances.

(b) (4 points) An undirected graph has edges A–B (4), A–C (1), B–C (2), B–D (5), C–D (8), C–E (9), D–E (3), D–F (6), E–F (7). Run Kruskal; give the chosen edges in order and the total weight. Name the property that makes each choice safe.

(c) (3 points) A directed graph on 0 … 7 has edges 0→1, 1→2, 2→0, 2→3, 3→4, 4→5, 5→3, 5→6, 7→6. List its strongly connected components and give a topological order of the condensation.

(d) (3 points) Give a graph with three vertices and one negative edge on which Dijkstra is wrong, and name the algorithm you would use instead, with its running time.

<details><summary>Model answer</summary>

(a) Settle s (0): a → 4, b → 1. Settle b (1): a → min(4, 3) = 3, c → 6. Settle a (3): c → min(6, 4) = 4. Settle c (4): t → 7. Settle t (7). **Order s, b, a, c, t; distances s 0, a 3, b 1, c 4, t 7.**

(b) By weight: A–C (1) take, B–C (2) take, D–E (3) take, A–B (4) skip (A and B are already connected through C), B–D (5) take, D–F (6) take. Then all six vertices are connected. **Chosen: A–C, B–C, D–E, B–D, D–F; total 17.** Safe by the **cut property**: each chosen edge is a lightest edge crossing the cut between the component of one endpoint and the rest.

(c) **{0, 1, 2}, {3, 4, 5}, {6}, {7}** (4 components). The condensation has the edges {0,1,2} → {3,4,5} → {6} and {7} → {6}. One topological order: **{7}, {0,1,2}, {3,4,5}, {6}** (any order with {0,1,2} before {3,4,5} before {6}, and {7} before {6}).

(d) For example s→a (1), s→b (2), b→a (−2). Dijkstra settles a at 1 before b, then cannot use b→a; the true distance is 0. Use **Bellman–Ford, O(nm)**. It also detects negative cycles that s can reach.

</details>

**Grading.** (a) 2 for the order, 2 for the distances. (b) 2 for the edges in order with the skip, 1 for 17, 1 for naming the cut property. (c) 2 for the components, 1 for the order. (d) 2 for a valid example, 1 for Bellman–Ford with its cost.

---

## Question 8 — Design methods (10 points)

(a) (6 points) Compute the length of a longest common subsequence of X = ABCBDAB and Y = BDCABA. State the recurrence you use, give the length and one LCS, and give the running time and space for strings of lengths p and q.

(b) (4 points) For interval scheduling (choose as many pairwise non-overlapping intervals as possible), the greedy rule "always take the shortest remaining interval that fits" is tempting. Give a counterexample with three intervals, and state the greedy rule that is correct together with the name of the proof technique.

<details><summary>Model answer</summary>

(a) L[i][j] = 0 if i = 0 or j = 0; **L[i][j] = L[i−1][j−1] + 1 if xᵢ = yⱼ, otherwise max(L[i−1][j], L[i][j−1])**. Filling the 7 × 6 table gives **length 4**. Tracing back gives, for example, **BCBA** (BDAB and BCAB are also correct). Time **O(pq)**, here 42 cells. Space O(pq) with reconstruction, or O(min(p, q)) for the length alone (keep two rows).

(b) Intervals [0, 5), [4, 7), [6, 11): the shortest, [4, 7), overlaps both others, so the rule takes 1 interval, while [0, 5) and [6, 11) give **2**. The correct rule is **earliest finish time first**, proved correct by an **exchange argument**: an optimal solution can be changed, one interval at a time, into the greedy one without losing intervals.

</details>

**Grading.** (a) 2 for the recurrence, 2 for the length 4 with a valid LCS, 2 for time and space. (b) 2 for a valid counterexample with both counts, 1 for earliest finish time, 1 for the exchange argument.
