> **Navigation**: [← B2-ADS syllabus](../README.md) · Weeks 8–9 · Lectures: [L08 Priority queues](../lectures/L08_Priority_Queues_Binary_Heaps_And_Decrease_Key.md), [L09 Search trees I](../lectures/L09_Binary_Search_Trees_And_AVL_Trees.md) · Labs: [Lab 4](../labs/LAB4_Priority_Queues.md), [Lab 5](../labs/LAB5_Balanced_Search_Trees.md)

# Exercise Sheet 4 — Priority Queues and Search Trees

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md): outcome 5 is implementing a binary heap with decrease-key and explaining when a different priority queue pays off, outcome 1 is analysis, outcome 10 is comparing by counted operations) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Every computed answer in Part A is reproduced by [`../labs/lab4/sheet4a_check.py`](../labs/lab4/sheet4a_check.py) (`python sheet4a_check.py`). All heaps are **min-heaps in 0-based arrays**: children of position i are 2i + 1 and 2i + 2. A comparison is one test "a < b" between two priorities.

**Part A** below covers lecture L08; **Part B** covers lecture L09 and is at the end.

---

## Part A — Priority queues (L08)

### Exercise A1 ★ — Insert and extract-min by hand (outcome 5; L08 §3–4)

The array `[4, 9, 6, 15, 11, 8, 7, 20, 18, 12]` is a min-heap. (a) Which positions are leaves, which position is the parent of position 6, and which positions are the children of position 3? (b) Insert 5: give the array and the number of comparisons. (c) Starting again from the original array, run extract-min: give the returned value, the array and the number of comparisons.

<details><summary>Solution</summary>

(a) n = 10, so the leaves are positions ⌊n/2⌋ … n − 1 = **5 to 9**. The parent of position 6 is ⌊(6 − 1)/2⌋ = **2**. The children of position 3 are 2·3 + 1 = **7** and 2·3 + 2 = **8**.

(b) 5 goes to position 10; its parent is position 4 (11): 5 < 11, swap (1 comparison). Its parent is position 1 (9): 5 < 9, swap (2). Its parent is position 0 (4): 5 < 4 is false (3), stop. Array **`[4, 5, 6, 15, 9, 8, 7, 20, 18, 12, 11]`**, **3 comparisons**.

(c) Return **4**. Move the last element, 12, to the root: `[12, 9, 6, 15, 11, 8, 7, 20, 18]`. Children of 0 are 9 and 6: 6 < 9 (1), 6 < 12 (2), swap. Children of position 2 are 8 and 7: 7 < 8 (3), 7 < 12 (4), swap. Position 6 has no children. Array **`[6, 9, 7, 15, 11, 8, 12, 20, 18]`**, **4 comparisons**.

</details>

**Grading.** Full: all three parts with the comparison counts. Partial: correct arrays but counts that charge one comparison per level in (c) (extract-min needs two per level), or (a) with 1-based formulas. None: an answer that sorts the array instead of repairing it.

---

### Exercise A2 ★★ — Two ways to build a heap (outcome 5; L08 §5)

Build a min-heap from `[12, 5, 9, 14, 3, 7, 1, 8, 6, 2]` (a) by bottom-up heapify, giving the array and the comparisons after each sift-down; (b) by ten inserts in the given order, giving the final array and the comparisons per insert. (c) For n = 15 = 2⁴ − 1 and the decreasing array 15, 14, …, 1, state how many comparisons bottom-up heapify makes and prove the general formula 2n − 2k for n = 2ᵏ − 1 when every element sinks to a leaf.

<details><summary>Solution</summary>

(a) The last non-leaf is position ⌊10/2⌋ − 1 = 4.

| Sift-down at | Array afterwards | Comparisons |
| --- | --- | --- |
| 4 | `[12, 5, 9, 14, 2, 7, 1, 8, 6, 3]` | 1 (only one child, position 9) |
| 3 | `[12, 5, 9, 6, 2, 7, 1, 8, 14, 3]` | 2 |
| 2 | `[12, 5, 1, 6, 2, 7, 9, 8, 14, 3]` | 2 |
| 1 | `[12, 2, 1, 6, 3, 7, 9, 8, 14, 5]` | 3 |
| 0 | `[1, 2, 7, 6, 3, 12, 9, 8, 14, 5]` | 4 |

Total **12 comparisons**, final array **`[1, 2, 7, 6, 3, 12, 9, 8, 14, 5]`**.

(b) Comparisons per insert: 0, 1, 1, 1, 2, 2, 2, 2, 2, 3, total **16**. Final array **`[1, 2, 3, 6, 5, 9, 7, 14, 8, 12]`**. Both arrays are valid heaps; they differ, so the heap built from a given input is not unique.

(c) For n = 15 the decreasing array makes **22** comparisons. In general, with k levels the number of nodes at height h is 2ᵏ⁻¹⁻ʰ, and when every element sinks to a leaf a node at height h costs exactly 2h comparisons, so the total is 2 · Σₕ₌₀ᵏ⁻¹ h · 2ᵏ⁻¹⁻ʰ. By induction on k, Σₕ₌₀ᵏ⁻¹ h · 2ᵏ⁻¹⁻ʰ = 2ᵏ − k − 1 (for k + 1 levels the old sum doubles and the new root adds k: 2(2ᵏ − k − 1) + k = 2ᵏ⁺¹ − (k + 1) − 1). Hence 2(2ᵏ − k − 1) = 2(n + 1) − 2k − 2 = **2n − 2k**; for n = 15, k = 4: 30 − 8 = 22.

</details>

**Grading.** Full: both heaps, both counts, and the induction (or an equivalent summation) in (c). Partial: (a) and (b) right, (c) the value 22 without the general proof. None: claiming that building by inserts and bottom-up heapify give the same array.

---

### Exercise A3 ★★ — Decrease-key and the position map (outcome 5; L08 §6)

A heap over the keys 0 … 6 holds the priorities 0: 15, 1: 10, 2: 25, 3: 20, 4: 30, 5: 40, 6: 18, stored in the array `heap = [1, 3, 0, 5, 4, 2, 6]` (the key at each position, so the priorities in array order are `[10, 20, 15, 40, 30, 25, 18]`). (a) Give `pos`. (b) Run `decreaseKey(5, 12)` and then `decreaseKey(3, 5)`: give `heap`, `pos` and the comparisons of each. (c) Repeat the two operations with a `swap` that forgets to update `pos` and say what is wrong afterwards. (d) How many entries would a lazy-deletion queue hold after the same two decreases?

<details><summary>Solution</summary>

(a) `pos[key]` is the position of the key: **`pos = [2, 0, 5, 1, 4, 3, 6]`**.

(b) `decreaseKey(5, 12)`: key 5 sits at position 3. Its parent at position 1 holds priority 20: 12 < 20, swap (1 comparison). Its parent at position 0 holds 10: 12 < 10 is false (2), stop. Result **`heap = [1, 5, 0, 3, 4, 2, 6]`**, **`pos = [2, 0, 5, 3, 4, 1, 6]`**, **2 comparisons**.

`decreaseKey(3, 5)`: key 3 is now at position 3. Its parent at position 1 is key 5 (12): 5 < 12, swap (1). Its parent at position 0 is key 1 (10): 5 < 10, swap (2); it is the root. Result **`heap = [3, 1, 0, 5, 4, 2, 6]`**, **`pos = [2, 1, 5, 0, 4, 3, 6]`**, **2 comparisons**.

(c) After the first operation `pos[3]` still says 1 (it should be 3) and `pos[5]` still says 3 (it should be 1). The second call then starts its sift-up at position 1, which holds key 5, not key 3: key 5 (priority 12) is not smaller than its parent (10), nothing moves, and the array stays `[1, 5, 0, 3, 4, 2, 6]` although key 3 now has priority 5 and sits below a parent with priority 12. Heap order is **violated**, and the next extract-min would return key 1 (10) instead of key 3 (5).

(d) The queue held 7 entries; each decrease pushes one new entry, so **9 entries**, of which 2 are stale (key 5 with priority 40 and key 3 with priority 20).

</details>

**Grading.** Full: correct arrays and counts in (b), a concrete consequence in (c), and 9 in (d). Partial: (b) right and (c) stated only as "the map gets out of sync". None: decreasing the priority in place without any sift.

---

### Exercise A4 ★★★ — Choosing the arity d (outcomes 5 and 10; L08 §7)

In a d-ary min-heap (children d·i + 1 … d·i + d, parent ⌊(i − 1)/2⌋ replaced by ⌊(i − 1)/d⌋) with n = 10⁶ keys, let t(d) be the depth of the last position. (a) Show that sift-up costs at most t(d) comparisons and sift-down at most d · t(d). (b) Compute t(d) for d = 2, 3, 4, 8, 16, 32. (c) A shortest-path run performs n extract-mins and m decrease-keys. Using the worst-case bound B(d) = (d · n + m) · t(d), find the d in 2 … 64 that minimises B for m = 10⁶, 10⁷ and 10⁸, and give B for d = 2 and d = 4 as well. (d) Why does the measured random-decrease workload of L08 §7 prefer d = 3 although this bound prefers larger d when m is large?

<details><summary>Solution</summary>

(a) Sift-up compares the item with its parent once per level, at most t(d) levels. Sift-down at each level finds the smallest of at most d children (d − 1 comparisons) and compares it with the sinking item (1 more): at most d per level, d · t(d) in all.

(b) Count how many times the parent formula ⌊(i − 1)/d⌋ must be applied to position n − 1 = 999,999 to reach 0: **t(2) = 19, t(3) = 13, t(4) = 10, t(8) = 7, t(16) = 5, t(32) = 4**.

(c) With the n extractions weighted by d and the m decreases by 1:

| m | best d | B(best d) | B(2) | B(4) |
| --- | --- | --- | --- | --- |
| 10⁶ | 4 | 50,000,000 | 57,000,000 | 50,000,000 |
| 10⁷ | 10 | 120,000,000 | 228,000,000 | 140,000,000 |
| 10⁸ | 32 | 528,000,000 | 1,938,000,000 | 1,040,000,000 |

The best d grows with m / n, because decreases get cheaper with larger d while extractions get dearer.

(d) B is a **worst-case** bound: it charges every decrease the full depth. Random decreases rarely lift an item far; the measured cost was between about 1.0 and 1.5 comparisons per decrease whatever d is, so the decreases contribute little, extraction dominates, and the d that minimises d · log_d n, namely d = 3 (d / ln d is smallest at d = e), wins. When the decreases are adversarial (workload W3) the measured optimum moves up to d = 8.

</details>

**Grading.** Full: (a) with the d − 1 + 1 argument, all depths, the three optima and the worst-case versus random distinction in (d). Partial: the bound derived but the optimum found by guessing, or the depths computed with log_d n without rounding (ceiling and floor errors of one level). None: concluding "bigger d is always better because the tree is shallower".

---

### Exercise A5 ★★★ — Binomial heaps (outcome 5; L08 §8)

(a) A binomial heap with 27 elements is melded with one with 13 elements. Give the trees of both and of the result, rank by rank the carry that is produced, and the total number of links. (b) Insert the numbers 0 … 21 one after another into an empty binomial heap. How many links does each insert make, what is the total, and which trees remain? (c) Prove that n inserts into an empty binomial heap make exactly n − popcount(n) links, and use the potential Φ = number of trees to show that every insert has amortised cost 2. (d) A single insert can make many links; give the sizes for which it makes ⌊log₂ n⌋ of them and explain why this does not contradict (c).

<details><summary>Solution</summary>

(a) 27 = 11011₂ gives B₄, B₃, B₁, B₀; 13 = 1101₂ gives B₃, B₂, B₀; the sum 40 = 101000₂ should give B₅ and B₃. Rank by rank: rank 0: two B₀, link (1 link), carry a B₁. Rank 1: the B₁ of the first heap and the carry, link (2), carry a B₂. Rank 2: the B₂ of the second heap and the carry, link (3), carry a B₃. Rank 3: a B₃ from each heap and the carry: keep one, link the other two (4), carry a B₄. Rank 4: the B₄ and the carry, link (5), carry a B₅. Rank 5: keep the B₅. Result **B₅, B₃, 5 links**. Check: popcount(27) + popcount(13) − popcount(40) = 4 + 3 − 2 = 5.

(b) Links per insert for 0 … 21: **0, 1, 0, 2, 0, 1, 0, 3, 0, 1, 0, 2, 0, 1, 0, 4, 0, 1, 0, 2, 0, 1**. The total is **19 = 22 − popcount(22)** (22 = 10110₂). The remaining trees are **B₄, B₂, B₁** (16 + 4 + 2 = 22).

(c) Each of the n inserts creates one tree and each link destroys one, so after n inserts the number of trees is n − (links); the heap has popcount(n) trees (one per 1 bit of n), so links = n − popcount(n). With Φ = number of trees (Φ ≥ 0, Φ = 0 at the start), an insert with c links has actual cost c + 1 (one step to create the B₀, one per link) and changes Φ by 1 − c, so its amortised cost is (c + 1) + (1 − c) = **2**; n inserts cost at most 2n.

(d) The insert of the 16th element (heap of 15 = 1111₂) makes 4 = ⌊log₂ 16⌋ links; in general inserting into a heap of size 2ᵏ − 1 makes k links. The next insert then makes none: the expensive insert removed the trees that made it expensive. An amortised bound limits the cost of a whole sequence, not of every single operation.

</details>

**Grading.** Full: (a) with the carry trace and the link count, (b) with the sequence, and both the counting argument and the potential argument in (c). Partial: results right but (c) argued only by example. None: claiming that every insert costs O(1) in the worst case.

---

## Part B — Binary search trees and AVL trees (L09)

Every computed answer in this part is reproduced by [`../labs/lab5/Sheet45Check.java`](../labs/lab5/Sheet45Check.java) (`javac DemoL09.java DemoL10.java Sheet45Check.java && java Sheet45Check`, run in `labs/lab5/`). Trees are written `(left key right)`, a leaf as its key, an empty subtree as a dot. Heights are counted in edges (empty tree −1, single node 0).

### Exercise B1 ★ — Binary search tree by hand (outcome 6; L09 §2)

Insert the keys 41, 20, 65, 11, 29, 50, 91, 32, 72, 99, in this order, into an empty binary search tree. (a) Draw the tree and give its height. (b) How many comparisons does a search for 72 need, and how many a search for 33 (which is absent)? (c) Delete 20, then delete 41 from the result. Which deletion case is each, and what does the tree look like after each?

<details><summary>Solution</summary>

(a) The tree is **((11 20 (. 29 32)) 41 (50 65 (72 91 99)))**: root 41; left child 20 with children 11 and 29, where 29 has the right child 32; right child 65 with children 50 and 91, where 91 has children 72 and 99. Height **3**.

(b) Search for 72 follows 41, 65, 91, 72: **4 comparisons**. Search for 33 follows 41, 20, 29, 32 and then finds an empty right subtree of 32: **4 comparisons**, and 33 would become the right child of 32.

(c) Node 20 has **two children** (11 and 29). Its successor is the smallest key of its right subtree, which is 29 itself (29 has no left child). Copy 29 into the node and remove the old node 29, which has one child (32), so 32 takes its place: **((11 29 32) 41 (50 65 (72 91 99)))**, found with 3 comparisons. Node 41, the root, again has two children; its successor is 50 (go right to 65, then left to 50), a leaf. Copy 50 into the root and unlink the leaf: **((11 29 32) 50 (. 65 (72 91 99)))**, height 3.

</details>

**Grading.** Full: the tree, both comparison counts, and both deletions with the right successor named. Partial: correct tree and counts, but the deletion of 20 done with the predecessor 11 (a valid tree, but not the rule taught; give credit if the choice is stated and the result is a correct search tree). None: deleting a node with two children by moving one child up without checking the other subtree.

---

### Exercise B2 ★★ — Insertion orders and shapes (outcome 6 and 1; L09 §3)

A binary search tree is built by inserting the keys 1, 2, 3, 4 in some order, so there are 4! = 24 orders. (a) For how many orders is the height 3 (the tree has no branching), and why is the answer 2ⁿ⁻¹ for n keys? (b) What is the mean height over the 24 orders? (c) Use I(n) = 2(n + 1)Hₙ − 4n for the expected total depth of a random BST and compare it with the mean total depth over the 24 orders.

<details><summary>Solution</summary>

(a) Height 3 with four nodes means every node has at most one child. The root, the first key inserted, must then be the smallest or the largest key (otherwise it has keys on both sides and two children): 2 choices. The remaining three keys, in their relative order, must again form such a tree: 2 choices for the next, and so on, with 1 choice for the last key. That gives 2 · 2 · 2 · 1 = **8 = 2³ orders**; the program lists them: each of the 8 height-3 shapes arises from exactly one order. For n keys the count is 2ⁿ⁻¹.

(b) 16 orders give height 2 and 8 give height 3: mean height (16 · 2 + 8 · 3)/24 = 56/24 = **7/3 ≈ 2.333**.

(c) H₄ = 25/12, so I(4) = 2 · 5 · 25/12 − 16 = 29/6 ≈ **4.833**. Enumerating the 24 orders gives the mean total depth 4.8333…, equal to the formula (the program prints both; for n = 3 and n = 5 they agree too: 2.667 and 7.4). Dividing by n = 4 gives an average depth of 1.21 per node.

</details>

**Grading.** Full: all three parts, with the argument for 2ⁿ⁻¹ in (a). Partial: the numbers right but (a) without justification, or (c) computed by the formula only. None: answering (a) with "the sorted orders" (only 2 of the 8).

---

### Exercise B3 ★★ — AVL insertions (outcome 6; L09 §5, §6)

Insert 10, 20, 30, 40, 50, 25, 5, 4, 3, in this order, into an empty AVL tree. After each insertion that triggers a rebalancing step, name the lowest unbalanced node, the case (LL, RR, LR or RL), the rotations used, and the tree afterwards. Give the number of rebalancing steps, the number of single rotations and the final height.

<details><summary>Solution</summary>

- Insert 10, 20: no imbalance (the tree is (. 10 20)).
- **Insert 30**: node 10 has balance −2, its right child 20 is right-heavy: **RR**, single left rotation. Tree **(10 20 30)**.
- Insert 40: no step, tree (10 20 (. 30 40)).
- **Insert 50**: node 30 has balance −2 (right child 40 is right-heavy): **RR**, left rotation. Tree **(10 20 (30 40 50))**.
- **Insert 25**: it goes right of 20, left of 40, left of 30. The lowest unbalanced node is the root 20 (left height 0, right height 2); its right child 40 has the taller side on the left: **RL**, two rotations (right at 40, then left at 20). Tree **((10 20 25) 30 (. 40 50))**.
- Insert 5: no step (it becomes the left child of 10).
- **Insert 4**: node 10 has left child 5, which has the left child 4: balance +2, **LL**, right rotation at 10. The subtree becomes (4 5 10) and the tree **(((4 5 10) 20 25) 30 (. 40 50))**.
- **Insert 3**: node 20 now has balance +2 (left height 2, right height 0) and its left child 5 is left-heavy: **LL**, right rotation at 20. Tree **(((3 4 .) 5 (10 20 25)) 30 (. 40 50))**.

Total: **5 rebalancing steps, 6 single rotations** (the RL step counts two), **final height 3**. No insertion needed more than one step.

</details>

**Grading.** Full: all five steps with the right node and case, the rotation counts and the final tree. Partial: the final tree right with some cases misnamed, or the count of steps given as the count of rotations. None: rebalancing at the parent of the new leaf instead of the lowest node with balance ±2.

---

### Exercise B4 ★★★ — A deletion that needs two steps (outcome 6; L09 §4, §6)

The Fibonacci tree T(4) = **((((0 1 .) 2 3) 4 (5 6 .)) 7 ((8 9 .) 10 11))** is the smallest AVL tree of height 4 (12 nodes; T(h) has T(h − 1) as left and T(h − 2) as right subtree). (a) Delete the key 10, using the successor for a node with two children, and rebalance on the way up. Give each rebalancing step. (b) What is the height afterwards, and why did the second step become necessary? (c) By L09 §6, the worst deletion from T(h) needs ⌊h/2⌋ steps for h ≤ 17: how many steps does this predict for T(16), and what does the contrast with insertion show?

<details><summary>Solution</summary>

(a) Node 10 has two children (the subtree (8 9 .) and the leaf 11). Its successor is 11: copy it into the node and remove the leaf 11. The node (now holding 11) has the left subtree (8 9 .) of height 1 and no right subtree: balance +2, and its left child 9 is left-heavy: **LL, one right rotation** gives (8 9 11), of height 1. This was step 1; the right subtree of 7 had height 2 before and has height 1 now. Node 7 has the left subtree T(3) of height 3 and the right subtree of height 1: balance +2, and its left child 4 has the taller side on the left (subtree 2 of height 2 against subtree 5 of height 1): **LL, one right rotation at 7**, step 2. The result is **(((0 1 .) 2 3) 4 ((5 6 .) 7 (8 9 11)))**.

(b) The height is now **3** (it was 4). The first rotation did not restore the height of its subtree: that subtree lost one level (height 2 to 1), and a loss of height is passed to the parent, whose balance then breaks. This is the difference from insertion, where the repaired subtree regains its old height and the walk up can stop.

(c) ⌊16/2⌋ = **8 steps** (measured in L09 §6: 8 for h = 16 and h = 17) for a tree of 4,180 nodes, against at most 1 for any insertion. The rotations on the way up each cost O(1), so the total is O(h) = O(log n), but it is not O(1).

</details>

**Grading.** Full: both steps with the node, the case and the resulting tree, the height 3 and the reason in (b). Partial: the final tree right but the steps not identified, or (b) without the propagation argument. None: deleting the key by unlinking it and rebalancing only at its parent (the second imbalance is missed).

---

### Exercise B5 ★★★ — The height bound and the one-step lemma (outcome 6; L09 §4, §6)

(a) Let N(h) be the fewest nodes of an AVL tree of height h, N(0) = 1, N(1) = 2, N(h) = N(h − 1) + N(h − 2) + 1. With φ = (1 + √5)/2, φ² = φ + 1, prove N(h) ≥ φʰ⁺¹ − 1 and conclude h ≤ log_φ(n + 1) − 1 for every AVL tree with n nodes. (b) Evaluate the bound for n = 1,000 and n = 1,000,000, and compare with the height of a perfect tree. (c) Prove that after an insertion that makes a node x unbalanced on the left, in the case that the left child c has its taller subtree on the outside (LL), a single right rotation at x gives a subtree whose height equals the height of x's subtree before the insertion.

<details><summary>Solution</summary>

(a) *Base:* N(0) = 1 ≥ φ − 1 = 0.618 and N(1) = 2 ≥ φ² − 1 = 1.618. *Step* (h ≥ 2, assuming the claim for h − 1 and h − 2): N(h) = N(h−1) + N(h−2) + 1 ≥ (φʰ − 1) + (φʰ⁻¹ − 1) + 1 = φʰ⁻¹(φ + 1) − 1 = φʰ⁺¹ − 1, using φ + 1 = φ². An AVL tree of height h and n nodes has n ≥ N(h) ≥ φʰ⁺¹ − 1, so φʰ⁺¹ ≤ n + 1 and **h ≤ log_φ(n + 1) − 1**.

(b) n = 1,000: log_φ(1001) − 1 = **13.36**, so h ≤ 13, and 13 is attained (N(13) = 986 ≤ 1,000 < N(14) = 1,596); a perfect tree has height ⌈log₂ 1001⌉ − 1 = 9, so no tree of 1,000 nodes has height below 9. n = 10⁶: log_φ(10⁶ + 1) − 1 = **27.71**, so h ≤ **27**, attained (N(27) = 832,039 ≤ 10⁶ < N(28)); the perfect tree has 19. Every AVL tree of a million keys therefore has height between 19 and 27.

(c) Before the insertion x had height h + 2: its left subtree had height h + 1 and its right subtree height h (the right subtree is untouched and the new balance is +2, so it is exactly h; then the left was h + 1 before, otherwise x would have been unbalanced earlier or the left height would not have grown). After the insertion c has height h + 2, and in the LL case c.left has height h + 1 and c.right has height h (it cannot be h + 1: then c's height would not have grown because of this insertion). The right rotation at x makes c the root; x gets c.right (height h) and its old right subtree (height h) as children, so x has height h + 1, and c has the children c.left (h + 1) and x (h + 1): **height h + 2**, the height of x's subtree before the insertion. No ancestor can notice a change, so no further rebalancing is needed.

</details>

**Grading.** Full: the induction with the base case and the use of φ² = φ + 1, the two numeric bounds, and the height computation in (c). Partial: (a) proved without the base case, or (c) argued for the LL case without justifying the heights of c's children. None: quoting "1.44 log₂ n" without a derivation.

---
