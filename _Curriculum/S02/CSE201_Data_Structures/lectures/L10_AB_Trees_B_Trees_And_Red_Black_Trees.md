> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 10 · Previous: [L09 Search trees I](L09_Binary_Search_Trees_And_AVL_Trees.md) · Lab: [Lab 5](../labs/LAB5_Balanced_Search_Trees.md) · Exercises: [Sheet 5](../exercises/SHEET5_Balanced_Trees_And_Graph_Traversal.md) (Part A) · Next: [L11 Graphs I](L11_Graphs_Traversal_Topological_Order_And_Components.md)

# L10 — Search Trees II: (a,b)-Trees, B-Trees, and Red–Black Trees as Their Binary Form

| | |
| --- | --- |
| **Why this matters** | The index of many databases, the file system of many operating systems and Java's `TreeMap` are search trees, and the choice between them is a choice about memory. A binary tree needs 19.45 node reads per search among a million keys; a B-tree with 512-way nodes needs 3.00 (section 6). When a node read means fetching a block from disk, that is the difference between 19 slow reads and 3. This lecture shows how such a tree keeps all its leaves at one depth, why one small choice (b = 2a − 1) makes some updates expensive, and how the red–black tree of the standard library turns out to be the same idea in a binary costume. |
| **Learning outcomes** | After this lecture you can (1) explain why a binary tree is a poor fit for data that moves in blocks, and count block transfers as node visits; (2) state the invariants of an (a,b)-tree, explain why b ≥ 2a − 1 is needed, and derive its height bound; (3) insert by splitting and delete by borrowing or merging, and count the restructuring steps; (4) describe, and show by measurement, the workload on which b = 2a − 1 restructures h + 1 nodes per operation while b ≥ 2a restructures none; (5) read a B-tree as an (a,b)-tree with a large b and compute the number of block transfers for a given block size; (6) derive the colour rules of a red–black tree from its encoding of a 2-3-4 tree, and prove the height bound 2 log₂(n + 1) from the encoding. |
| **Prerequisites** | L09 (binary search trees, AVL trees, rotations, the measured heights), L02 (cost per operation over a sequence), L01 (logarithms), B1-DISC (induction) |
| **Reading** | algs4 §3.3 *Balanced Search Trees*, §6.2 *B-trees*; ODS Ch 9 *Red-Black Trees*, Ch 14 *External Memory Searching* |
| **Time and route** | 2 hours of lecture and 4 hours of reading, in two sittings: sections 1 to 6 (the B-tree side), then sections 7 to 9 (red–black trees and practice). Core path: sections 1 to 4, 6 and 7. Deep dives: section 5 (amortised cost), the height proofs in sections 2 and 7, and section 8 (`TreeMap`). Practice: three section challenges, the self-test at the end, then [Lab 5](../labs/LAB5_Balanced_Search_Trees.md) and [Sheet 5](../exercises/SHEET5_Balanced_Trees_And_Graph_Traversal.md) (Part A). |
| **Verified on** | Every output below was produced on Windows 11 with Oracle JDK 1.8.0_211 (HotSpot 64-Bit Server VM 25.211-b12). The tables of sections 1 to 8 come from the program [`../labs/lab5/DemoL10.java`](../labs/lab5/DemoL10.java); run it with `javac DemoL10.java` and `java -Xss1m -Xmx2g DemoL10 <command>`, where the command is named above each output. The comparison with `java.util.TreeMap` (§8) reads its private fields by reflection, which works on JDK 8; newer JDKs need extra flags, **not verified here**. A "visit" is one node read on the way down. The worked table of section 3 was checked against the `trace` output above it and against a second, independent implementation of insertion; the self-test answers were computed by a program as well. |

---

## Before you start

Four things from earlier are used all the time. Check that you can do the small example in each line.

- **Logarithms in other bases (L01).** log₂ 1,000,000 = 19.93, and log₅₁₂ 1,000,000 = 2.21. Since 512 = 2⁹, the first is exactly 9 times the second.
- **Search trees and rotations (L09).** A search visits one node per level, so a tree of height h costs h + 1 visits. Inserting 10, 20, 30 in this order gives a chain; one left rotation at 10 makes 20 the root, with 10 and 30 as its children.
- **Sums and induction (B1-DISC).** 1 + 2 + 4 + 8 = 15 = 2⁴ − 1, and in general 1 + q + … + qʰ = (qʰ⁺¹ − 1)/(q − 1). The height proofs use this sum.
- **Floor and ceiling.** ⌊3/2⌋ = 1 and ⌈3/2⌉ = 2. The split rule of section 3 picks the middle key with a floor.

## The big picture

```mermaid
flowchart LR
    A["Binary tree: one key per node"] --> B["A node read costs a block, so make a node as big as a block"]
    B --> C["(a,b)-tree: a to b children per node, all leaves at one depth"]
    C --> D["Insert: split an overfull node, the middle key moves up"]
    C --> E["Delete: borrow from a sibling, or merge"]
    D --> F{"b = 2a - 1, or b at least 2a?"}
    E --> F
    F -->|"b = 2a - 1"| G["an insert and delete at a full tree restructure every level"]
    F -->|"b at least 2a"| H["slack: repairs stop early"]
    C --> I["B-tree: b from the block size"]
    C --> J["(2,4)-tree in binary form: the red-black tree"]
    J --> K["colours mark which binary nodes form one 2-3-4 node"]
```

**How to read this diagram.** Start at the left box, the binary tree of L09. The next two boxes are sections 1 and 2. The two repairs below them are sections 3 and 4, the diamond is section 5, and the two boxes on the right are the B-tree of section 6 and the red–black tree of section 7.

**Three questions lead through the lecture.** What does a search cost when a node is a block, and how does the (a,b)-tree keep every leaf at the same depth? Why does b = 2a − 1 make some updates expensive while b ≥ 2a does not? How is a red–black tree a 2-3-4 tree in binary form, and what does that say about its height?

**The whole lecture in a few sentences.** A binary tree uses a whole block to read one key, so on disk it is slow. An (a,b)-tree puts between a − 1 and b − 1 keys in a node and keeps every leaf at the same depth. It stays that way because it grows and shrinks only at the root: an overfull node splits and sends its middle key up, an underfull node borrows from a sibling or merges with it. If b = 2a − 1, one insert and delete at a full tree can ripple through all levels, and again on the next pair; with b ≥ 2a they cannot, for the workload we measure. A B-tree is such a tree with b chosen from the block size. A red–black tree is the (2,4) case written as a binary tree, with the colours marking which binary nodes belong to one big node; that gives its height bound of 2 log₂(n + 1).

---

## 1. The problem: nodes that cost a block

L09 ended with a balanced binary tree: about 16 comparisons per search among 10⁵ keys, 19 levels at most among 10⁶. In the RAM model of L01 each comparison costs one step and the tree is optimal up to a constant. Real memory is not flat. A processor reads memory in **blocks**: cache lines of 64 bytes, pages of 4 KiB, disk sectors of 512 bytes to 4 KiB. Once a block has arrived, reading the rest of it is almost free, while fetching a different block is expensive, from tens of nanoseconds for main memory to milliseconds for a rotating disk. The **external-memory model** keeps only this fact: memory is divided into blocks, and the cost of an algorithm is the **number of block transfers**.

A binary tree wastes the block. One node holds one key and two pointers; the nodes of a tree built by insertions lie wherever the allocator put them, so each step of a search probably loads a different block and uses a few bytes of it. A search then costs about as many transfers as it has comparisons. For a search among 10⁶ keys the measured number is large. **Predict before you read on.** A balanced binary tree with 10⁶ keys has about log₂ 10⁶ = 19.9 levels, and a successful search stops somewhere on the way down. Will the average search visit about 10 nodes, about 19, or about 30? `DemoL10 io` builds a `java.util.TreeMap` (a binary tree, §8) from 10⁶ random keys and averages the **depth** of a successful search, counted in nodes visited:

```text
$ java -Xss1m -Xmx2g DemoL10 io
--- node visits per successful search, n = 1,000,000 keys inserted in random order (average over 200,000 random keys) ---
java.util.TreeMap (red-black tree): height 23, 19.45 nodes per search (average depth 18.45 + 1)
```

19.45 node visits per search, each potentially a block. A disk-resident index with 10⁹ keys would need about 30. The cure is to **make the node as big as the block**: put hundreds of keys into one node and branch hundreds of ways. A node of 512 children divides the key range by 512 per block transfer instead of by 2, so the tree has log₅₁₂ n levels instead of log₂ n, nine times fewer. The rest of this lecture builds that tree and shows that the red–black tree, which looks like a different structure, is the same idea with node size at most 4.

## 2. (a,b)-trees

Fix two integers a ≥ 2 and b ≥ 2a − 1. An **(a,b)-tree** is a search tree in which each node holds a sorted list of keys and, unless it is a leaf, one more child than keys; and

1. every node except the root has between a and b children, so between a − 1 and b − 1 keys;
2. the root has between 2 and b children (unless the whole tree is one leaf, which holds 1 to b − 1 keys);
3. **all leaves are at the same depth**.

The keys of a node separate its subtrees as in a binary search tree: in a node with keys k₁ < … < kₜ, every key in child i lies between kᵢ₋₁ and kᵢ. **Search** compares the key with the keys of the root (by linear or binary search inside the node), finds the child whose range contains it, and descends. Each node visited is one block transfer; the number of visits is the depth plus one.

Invariant 3 is what balance means here: the tree is never lopsided, because **every root-to-leaf path has the same length**. The tree stays that way because it grows and shrinks at the **top**: a new level appears only when the root splits and disappears only when the root loses its last key, which adds or removes one level for all leaves at once. The B-tree is the special case in which the nodes are blocks; the repository's [B-tree architecture section](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md#31-b-tree-internal-architecture) describes it in the same terms ("a node with k children contains k − 1 keys").

**The height bound.** Let h be the height in edges (a single leaf has h = 0). Every non-root node has at least a children, so level i has at least 2aⁱ⁻¹ nodes for i ≥ 1 (the root has at least 2 children), and each non-root node holds at least a − 1 keys; the root holds at least 1. Summing,

n ≥ 1 + (a − 1) · Σᵢ₌₁ʰ 2aⁱ⁻¹ = 1 + 2(aʰ − 1) = 2aʰ − 1,

so **h ≤ log_a((n + 1)/2)**. For the other direction, no node has more than b children, so a tree of height h has at most (b − 1)(1 + b + … + bʰ) = bʰ⁺¹ − 1 keys, and **h ≥ log_b(n + 1) − 1**. The repository's [proof corner for B-trees](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md#proof-corner----b-tree-minimum-degree-and-height) states the upper bound with minimum degree t = a. The measured heights fall in the predicted range (`DemoL10 bounds`, n keys inserted in random order and in ascending order):

```text
$ java -Xss1m -Xmx2g DemoL10 bounds
--- height bounds: h <= log_a((n+1)/2) and h >= log_b(n+1) - 1  (h = edges from root to a leaf) ---
   a    b         n   smallest h  largest h   measured h (random)  measured h (ascending)
   2    3      1000           6          8                    7                      8
   2    3   1000000          12         18                   16                     18
   2    4      1000           4          8                    5                      8
   2    4   1000000           9         18                   12                     18
   4    8      1000           3          4                    3                      4
   4    8   1000000           6          9                    7                      9
  16   32      1000           1          2                    2                      2
  16   32   1000000           3          4                    4                      4
```

Two lessons. Every measured height lies between the two bounds (the program also validates all invariants after the runs). And **ascending insertion reaches the upper bound**: the tree is as tall as the invariants allow, because (§3) sorted input leaves every node half-empty or worse. A larger a lowers the whole range: with a = 16 and b = 32, a million keys fit in a tree of at most 4 edges.

**Why b ≥ 2a − 1?** Because of what insertion and deletion must do. An insertion into a full node (b − 1 keys) makes b keys; one goes up, and the other b − 1 must form two legal nodes of at least a − 1 keys each, which needs b − 1 ≥ 2(a − 1), that is b ≥ 2a − 1. A deletion that underfills a node (a − 2 keys) may have to merge it with a minimum sibling (a − 1 keys) and the separator key from the parent: 2a − 2 keys, which fits only if 2a − 2 ≤ b − 1, the same condition. So b = 2a − 1 is the smallest choice that works, and it is the most economical in space; §5 shows what it costs in time.

🔬 **Section Challenge — Heights**

**Challenge 1 (Compute):** A (4,8)-tree stores 10⁶ keys. Between which heights can it lie, and how many nodes does a search visit at most and at least?

<details><summary>Answer</summary>

From the table, between 6 and 9 edges, so a search that reaches a leaf visits between 7 and 10 nodes (the depth of the leaf plus one). A key in an internal node is found earlier, and a key in the root costs 1 visit, so the most a search can cost is 10 and the least is 1. The random tree of the experiment has height 7, so 8 visits for the deepest keys. Compare the binary tree of §1, which needs 19.45 visits on average, and the binary bound of L09, up to 27 edges for AVL.

</details>

## 3. Insertion: split on the way back up

To insert a key, search for it. If it is present, stop. Otherwise the search ends in a leaf; put the key into that leaf at its sorted position. If the leaf now holds b keys it is **overfull**, and we **split** it:

- the middle key (the one at position ⌊(b − 1)/2⌋, counting from 0) **moves up** into the parent, between the two pointers that will lead to the halves;
- the keys to its left stay in the old node, the keys to its right form a new node, and the children of an internal node are divided in the same way.

Both halves have at least a − 1 keys by the arithmetic of §2, so they are legal. The parent has gained one key and one child. If that makes the parent overfull, it splits in turn, and so on up the path. If the **root** splits, a new root with one key and two children is created: the only way the tree grows taller, and it adds one level above all leaves at once, which is why invariant 3 survives.

```text
$ java -Xss1m -Xmx2g DemoL10 trace
(2,4)-tree: every node has 1..3 keys (2..4 children), the root 1..3 keys
insert 10: [10]
insert 20: [10 20]
insert 30: [10 20 30]
insert 40 (1 split): [[10] 20 [30 40]]
insert 50: [[10] 20 [30 40 50]]
insert 60 (1 split): [[10] 20 [30] 40 [50 60]]
insert 70: [[10] 20 [30] 40 [50 60 70]]
insert 80 (1 split): [[10] 20 [30] 40 [50] 60 [70 80]]
insert 90: [[10] 20 [30] 40 [50] 60 [70 80 90]]
insert 25: [[10] 20 [25 30] 40 [50] 60 [70 80 90]]
insert 35: [[10] 20 [25 30 35] 40 [50] 60 [70 80 90]]
insert 45: [[10] 20 [25 30 35] 40 [45 50] 60 [70 80 90]]
insert 5: [[5 10] 20 [25 30 35] 40 [45 50] 60 [70 80 90]]
insert 15: [[5 10 15] 20 [25 30 35] 40 [45 50] 60 [70 80 90]]
keys 14, height 1, splits 3
```

**Do it by hand.** Here are the first seven insertions into the (2,4)-tree, one row each. A node holds at most 3 keys; the fourth key makes it overfull, and the split moves the key at position ⌊3/2⌋ = 1 (counting from 0) up. Check each row against the output above.

| Key | The leaf it lands in, with the new key | Keys in that leaf | What happens | Tree afterwards |
| --- | --- | --- | --- | --- |
| 10 | (empty tree, a new leaf) | 1 | nothing | [10] |
| 20 | [10 20] | 2 | nothing | [10 20] |
| 30 | [10 20 30] | 3 | the leaf is full, not overfull | [10 20 30] |
| 40 | [10 20 30 40] | 4 | overfull: 20 moves up, a new root appears | [[10] 20 [30 40]] |
| 50 | [30 40 50] | 3 | nothing | [[10] 20 [30 40 50]] |
| 60 | [30 40 50 60] | 4 | overfull: 40 moves up into the root | [[10] 20 [30] 40 [50 60]] |
| 70 | [50 60 70] | 3 | nothing | [[10] 20 [30] 40 [50 60 70]] |

From the fourth key on, every second insertion splits, because the sorted input always lands in the rightmost leaf. The left halves stay at one key and are never touched again; remember this for the fill figures below.

A node is written `[c₀ k₁ c₁ k₂ …]`: its children (themselves in brackets) alternate with its keys. The first split happens when 40 arrives in the full leaf [10 20 30]: the four keys are 10, 20, 30, 40; position ⌊3/2⌋ = 1 holds 20, which moves up and becomes a new root; 10 stays alone and 30, 40 form the new right leaf.

```mermaid
flowchart LR
    subgraph before["Insert 40 into the full leaf: 4 keys"]
        direction TB
        o1["10 | 20 | 30 | 40  (overfull)"]
    end
    subgraph after["After the split: the middle key 20 moves up"]
        direction TB
        r1["20"] --> l1["10"]
        r1 --> l2["30 | 40"]
    end
    before ==> after
```

**How to read this diagram.** The left box is the only node of the tree at the moment 40 has been added: it holds four keys, one more than a (2,4)-tree allows. The arrow is the split. The middle key, 20, leaves the node and becomes a new root; the smaller keys stay in the old node, the larger ones go to a new node. The thing to notice is that the tree grew **upwards**: both leaves are still at the same depth, one level below the new root.

**How many splits?** Each split creates one new node (a root split also creates the new root), and the tree starts with one node. Every node except the root holds at least a − 1 keys, so a tree of n keys has at most (n − 1)/(a − 1) + 1 nodes. The splits add at most (n − 1)/(a − 1) nodes, so an insertion-only sequence of n insertions makes **fewer than n/(a − 1) splits in total**. The measured numbers (`DemoL10 bounds`, second table, n = 100,000):

```text
--- insertion only: splits against the bound n/(a-1) (each split creates one node; every node but the root holds >= a-1 keys) ---
   a    b         n      order        splits   n/(a-1)   keys per node   fill of a node (keys / (b-1))
   2    3    100000     random        74689    100000           1.34           66.9%
   2    3    100000  ascending        99978    100000           1.00           50.0%
   2    4    100000     random        51836    100000           1.93           64.3%
   2    4    100000  ascending        99964    100000           1.00           33.3%
   4    8    100000     random        21245     33333           4.71           67.2%
   4    8    100000  ascending        33320     33333           3.00           42.9%
  16   32    100000     random         4726      6666          21.14           68.2%
  16   32    100000  ascending         6661      6666          15.00           48.4%
```

The bound holds, and ascending insertion nearly **reaches** it: 99,978 of 100,000 for a = 2. Sorted input fills only the rightmost leaf and leaves the other nodes at the split size, so the nodes are 33% to 50% full. Random input gives fills of 64% to 68% in this measurement; we state no formula for that number, only the measurement. For a = 16, b = 32, only 4,726 splits happened for 100,000 random keys: one split per 21 insertions. Large nodes make restructuring rare.

## 4. Deletion: borrow or merge

To delete a key from a leaf, remove it. If the key is in an internal node, replace it by its successor (the smallest key of the subtree to its right, which lies in a leaf, as for binary trees in L09 §2), and delete the successor from the leaf instead. So all deletions happen in a leaf. If the leaf now holds fewer than a − 1 keys it is **underfull**, and we repair it using a neighbouring sibling under the same parent:

- **Borrow.** If a sibling has more than a − 1 keys, move the parent's separator key down into the underfull node and the sibling's nearest key up into the parent. (For an internal node, the sibling's nearest subtree comes along.) The parent keeps the same number of keys, so nothing propagates.
- **Merge.** If the sibling has exactly a − 1 keys, join the two nodes and the separator key into one node of (a − 2) + (a − 1) + 1 = 2a − 2 ≤ b − 1 keys. The parent loses one key and one child and may become underfull itself, so the repair continues upwards.

If the root is left with no key (only one child), the child becomes the root: the height shrinks by one. The rest of the trace of §3 deletes six keys:

```text
delete 10: [[5 15] 20 [25 30 35] 40 [45 50] 60 [70 80 90]]
delete 25: [[5 15] 20 [30 35] 40 [45 50] 60 [70 80 90]]
delete 5: [[15] 20 [30 35] 40 [45 50] 60 [70 80 90]]
delete 15 (borrow): [[20] 30 [35] 40 [45 50] 60 [70 80 90]]
delete 20 (1 merge): [[30 35] 40 [45 50] 60 [70 80 90]]
delete 30: [[35] 40 [45 50] 60 [70 80 90]]
borrows 1, merges 1, keys 8
```

The first three deletions leave the leaf with at least one key, a − 1 = 1, so they cost nothing more. **Deleting 15** empties its leaf. Its right sibling [30 35] has two keys, more than the minimum: the separator 20 moves down into the leaf and the sibling's smallest key 30 moves up into the parent: a borrow, and the node [30 35] becomes [35]. **Deleting 20** empties the leaf again; now the only sibling, [35], has the minimum number of keys, so nothing can be borrowed. The empty leaf, the separator 30 and the sibling [35] are merged into the single leaf [30 35]; the root loses the key 30 and one child.

🔬 **Section Challenge — Borrow or merge**

**Challenge 2 (Trace):** In the tree [[20] 30 [35] 40 [45 50] 60 [70 80 90]] (a (2,4)-tree), delete 20 and then 30. Which repairs happen?

<details><summary>Answer</summary>

Deleting 20 empties its leaf, and its only sibling [35] has one key, the minimum for a = 2, so a borrow is impossible and the leaf is **merged** with [35] and the separator 30: the node [30 35], and the root drops from keys 30, 40, 60 to 40, 60: [[30 35] 40 [45 50] 60 [70 80 90]] (the trace above). Deleting 30 afterwards removes it from the leaf [30 35] directly (it has two keys, so the leaf is not underfull): [[35] 40 [45 50] 60 [70 80 90]], no repair.

</details>

**How much restructuring per deletion?** The program inserts 100,000 random keys, then deletes them all in random order and counts borrows and merges (a split adds one node, and a root split also adds the new root; a merge removes one node, and a root that loses its last key also removes the old root; the tree starts and ends as one node, so the merges equal the splits of the insertions exactly):

```text
--- n = 100,000 random insertions, then all keys deleted in random order ---
(2,3): insertions 74689 splits; deletions 32009 borrows and 74689 merges, i.e. 1.067 restructurings per deletion; tree empty: true
(2,4): insertions 51836 splits; deletions 29461 borrows and 51836 merges, i.e. 0.813 restructurings per deletion; tree empty: true
(4,8): insertions 21245 splits; deletions 32290 borrows and 21245 merges, i.e. 0.535 restructurings per deletion; tree empty: true
```

On random workloads the cost per deletion is about one node touched in the (2,3) tree, and shrinks to 0.5 with a = 4. These are averages over a random sequence. The next section shows that the **worst case** depends sharply on the choice of b.

## 5. Amortised cost: b = 2a − 1 against b ≥ 2a

In L09 an AVL insertion needed one rotation step, but a deletion could need Θ(log n). The (a,b)-tree has the same weakness for b = 2a − 1, and the cure is a little extra room. Take a **full** tree, in which every node has b − 1 keys, and repeat 1,000 times: insert a new key into a leaf and delete it again. The insertion finds a full leaf and a full parent all the way up, so it splits h + 1 nodes (the root included). Now the tree has the new top level, and for b = 2a − 1 the split nodes sit at the smallest legal size. **Predict before you read on.** After that insertion the tree is one level taller and, for b = 2a − 1, the split nodes are as small as the rules allow. Will the deletion restructure nothing, one node, or all h + 1 levels again? Then compare with `DemoL10 alternate`, which measures it:

```text
$ java -Xss1m -Xmx2g DemoL10 alternate
--- a full tree (every node has b-1 keys), then 1,000 times: insert a new key into a leaf, delete it again ---
   a    b  height h   keys   restructurings in the first insert (splits)   per operation over 2,000 operations: splits  merges  borrows
   2    3         3     80                                        4                           2.00    2.00    0.00
   2    3         6   2186                                        7                           3.50    3.50    0.00
   2    4         3    255                                        4                           0.00    0.00    0.00
   2    4         6  16383                                        7                           0.00    0.00    0.00
   2    5         3    624                                        4                           0.00    0.00    0.00
   2    5         6  78124                                        7                           0.00    0.00    0.00
   3    5         3    624                                        4                           2.00    2.00    0.00
   3    5         6  78124                                        7                           3.50    3.50    0.00
   3    6         3   1295                                        4                           0.00    0.00    0.00
   3    6         6 279935                                        7                           0.00    0.00    0.00
   4    8         3   4095                                        4                           0.00    0.00    0.00
   4    8         6 2097151                                        7                           0.00    0.00    0.00
```

The pattern is exact. For b = 2a − 1 ((2,3), (3,5)) **every** insertion splits h + 1 nodes and every deletion merges h + 1 nodes: the counts per operation, 2.00 for h = 3 and 3.50 for h = 6, are (h + 1)/2 averaged over insertions and deletions. For b ≥ 2a ((2,4), (2,5), (3,6), (4,8)) the first insertion splits h + 1 nodes and the first deletion may borrow once; counted after that first pair, **nothing at all** happens in the following 2,000 operations. The reason is visible in the numbers of §2. With b = 2a − 1, an overfull node has 2a − 1 keys, one goes up, and the other 2a − 2 give two halves of exactly a − 1 keys: both at the minimum. A merge of an underfull node (a − 2 keys), its minimum sibling (a − 1) and the separator gives 2a − 2 = b − 1 keys: a **full** node. So the repair after a deletion rebuilds exactly the full node that the next insertion splits again, and the cycle repeats at every level. With b ≥ 2a there is slack: a merge produces at most b − 2 keys, so the merged node can absorb one insertion without splitting, and a split of b keys leaves b − 1 ≥ 2a − 1 keys for the two halves, so at least one half has a spare key above the minimum. The lecture proves no general amortised bound from this; it shows the mechanism and the measurement of this workload. The practical rule: **choose b ≥ 2a**, which is what B-trees in practice do (a node is split at half and merged below half).

## 6. B-trees: node size from block size

A **B-tree** is an (a,b)-tree whose node is one disk block: choose b so that b − 1 keys and b child pointers fill a block, and a = ⌈b/2⌉ or so (b ≥ 2a, as just recommended). Suppose keys and child block numbers are 4 bytes each, and the block is 4 KiB: then 511 keys of 4 bytes and 512 child numbers of 4 bytes fill 511 · 4 + 512 · 4 = 4,092 bytes, so b = 512 (this assumes the values live elsewhere; real systems store more per entry, so their b is smaller). The tree of 10⁶ random keys with b = 512, a = 256, measured as **node visits per successful search**:

```text
   a     b   height   nodes per search   nodes in the tree   keys per node   comment
   2     4      12              12.48              519063             1.9   
   8    16       5               5.90               97193            10.3   
  32    64       3               3.98               22973            43.5   
 128   256       2               2.99                5648           177.1   
 256   512       2               3.00                2754           363.1   b = 512: 511 keys + 512 child numbers of 4 bytes = 4,092 bytes, one 4 KiB block
```

Compare with the binary tree: **19.45 node visits** against **3.00** for b = 512 and 5.90 for b = 16. Larger nodes lower the number of visits: the height drops from 12 to 2. The price is that each node takes more work **inside** the node (a linear search of up to 511 keys, or a binary search of about 9 comparisons), but that happens in fast memory once the block has arrived, and in the external-memory model it costs nothing. The nodes of this tree hold on average 363 keys, 71% of the 511 possible: random insertion again leaves nodes roughly two thirds to seven tenths full (64% to 68% in the table of §3, 71% here). The repository's chapter on [database internals](../../../../08_SQL/47_Theory_Deep_Dive_Database_Internals.md#t1-b-tree-internals--math) does the same page arithmetic for a database index with 8 KiB pages.

The repository's example in the proof corner linked in §2 (minimum degree t = 1000, 10¹² keys, at most 4 reads) is exactly the bound h ≤ log_a((n + 1)/2): with a = 1000, h ≤ log₁₀₀₀(5 · 10¹¹) = 3.9, so h ≤ 3 edges and at most 4 node visits. Range queries are cheap too, because the keys of a range lie in neighbouring subtrees. The same tree, with the range [400000, 400000 + k − 1]:

```text
--- a range query of k keys on the (256,512)-tree: nodes visited by an in-order walk of the range ---
range of 10 keys: 10 reported, 3 nodes visited
range of 1000 keys: 1000 reported, 6 nodes visited
range of 100000 keys: 100000 reported, 262 nodes visited
```

A range of 1,000 keys costs 6 block reads, about one per 363 keys plus the path down. (The repository's chapter on [advanced trees](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md) goes on to B+ trees, which keep all keys in linked leaves; we do not need that variant here.)

## 7. The binary form: red–black trees

For main memory, where the "block" is a cache line, a node of 2 to 4 children is a good size. A 2-3-4 tree is a (2,4)-tree; its nodes hold 1, 2 or 3 keys. The red–black tree is a **binary encoding** of the 2-3-4 tree, which we derive. Why encode at all? Because a binary node is simple to implement (fixed size, two pointers) and rotations (L09) can do the restructuring locally.

**The encoding.** A node with 1 key (a **2-node**, two children) is a single binary node, coloured **black**. A node with 2 keys (a **3-node**) is a black node with one **red** child: the red child holds the smaller or the larger of the two keys, so there are two encodings of the same node. A node with 3 keys (a **4-node**) is a black node with **two red children**, the middle key on top. The three children of a 3-node or four of a 4-node hang below the binary nodes, in key order.

```mermaid
flowchart LR
    subgraph two["2-node [20]"]
        direction TB
        a20["20 (black)"]
    end
    subgraph three["3-node [20 30]: two encodings"]
        direction TB
        b20["20 (black)"] --> b30["30 (red)"]
        c30["30 (black)"] --> c20["20 (red)"]
    end
    subgraph four["4-node [20 30 40]"]
        direction TB
        d30["30 (black)"] --> d20["20 (red)"]
        d30 --> d40["40 (red)"]
    end
    classDef red fill:#ffcdd2,stroke:#b71c1c,color:#111
    classDef black fill:#424242,stroke:#000,color:#fff
    class a20,b20,c30,d30 black
    class b30,c20,d20,d40 red
```

**How to read this diagram.** Each box shows one node of a 2-3-4 tree and the binary nodes that encode it. A red node is *not* a separate node of the 2-3-4 tree: it is a key that shares a node with its black parent. The 3-node has two encodings, one with the red key on the right, one on the left; both are legal. The thing to notice is the 4-node: the middle key is on top and is black, the two others are its red children.

**The colour rules follow.** Decoding is the inverse of the encoding: merge every red node into its black parent. The rules are exactly the conditions under which this works.

1. Every node is red or black, and a **red node's parent is black** and it has no red child: a red node is merged into its parent, and a group has only two levels (a black node with at most two red children), so a red node cannot have a red child. That is "no two reds in a row".
2. The **root is black**: it is the top of the root group (a red root would have no parent to merge into).
3. A group has one to three keys, so a black node has 0, 1 or 2 red children, which gives nodes with two to four children: the 2-3-4 rule.
4. **Every path from the root to an empty position has the same number of black nodes** (the black height): the path passes through one group per level of the 2-3-4 tree, and exactly one black node per group, and all leaves of the 2-3-4 tree lie at the same depth.

Conversely, a binary search tree that satisfies the four rules decodes to a valid 2-3-4 tree, so it is balanced for the reason of §2. The repository states the same rules as ["the 5 sacred invariants"](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md) (counting the empty positions as black leaves); here they are consequences, not decrees. The encoding of the tree of 1 … 7 inserted in ascending order (`DemoL10 rb`; `b` is black, `r` is red; the program counts rotations and **recolourings** per insertion):

```text
$ java -Xss1m -Xmx2g DemoL10 rb
--- insert 1..7 in ascending order into a red-black tree: shape (b = black, r = red) and the 2-3-4 tree it encodes ---
insert 1: 1b   rotations 0, recolourings 0
insert 2: (. 1b 2r)   rotations 0, recolourings 0
insert 3: (1r 2b 3r)   rotations 1, recolourings 0
insert 4: (1b 2b (. 3b 4r))   rotations 0, recolourings 1
insert 5: (1b 2b (3r 4b 5r))   rotations 1, recolourings 0
insert 6: (1b 2b (3b 4r (. 5b 6r)))   rotations 0, recolourings 1
insert 7: (1b 2b (3b 4r (5r 6b 7r)))   rotations 1, recolourings 0
2-3-4 tree: [[1] 2 [3] 4 [5 6 7]]
```

Read insertion 3: the new key lands below the red 2 and extends a chain of two reds, which is not a legal group shape (a 4-node must have the middle key on top); one rotation turns the chain into the proper 4-node (1r 2b 3r), the group [1 2 3]. Insertion 4 has an uncle, the sibling of the red parent, that is red: the group [1 2 3] is already a 4-node and the new key makes it a fourth key; the recolouring turns the root group into [2] on top and the children [1] and [3 4]. That is **a split**, and it moves the middle key up by recolouring: the top node of the split group turns red (it joins the group above, or is made black again if it is the root) and its two children turn black.

```mermaid
flowchart TD
    r2["2 (black)"] --> r1["1 (black)"]
    r2 --> r4["4 (red)"]
    r4 --> r3["3 (black)"]
    r4 --> r6["6 (black)"]
    r6 --> r5["5 (red)"]
    r6 --> r7["7 (red)"]
    classDef red fill:#ffcdd2,stroke:#b71c1c,color:#111
    classDef black fill:#424242,stroke:#000,color:#fff
    class r2,r1,r3,r6 black
    class r4,r5,r7 red
```

**How to read this diagram.** It is the red–black tree after inserting 1 … 7 in ascending order, the last shape of the output above, `(1b 2b (3b 4r (5r 6b 7r)))`. Merge each red node into its black parent. The root 2 takes its red child 4 and forms the 3-node [2 4]; the node 6 takes its two red children and forms the 4-node [5 6 7]; the black nodes 1 and 3 are 2-nodes. The 2-3-4 tree is therefore [[1] 2 [3] 4 [5 6 7]], the last line of the output: the root [2 4] has the three children 1 (left of 2), 3 (between 2 and 4) and the group [5 6 7] (right of 4). The thing to notice is that the colours carry no information that the 2-3-4 tree does not have: they only say which binary nodes share a 2-3-4 node.

**Insertion in two cases.** The new key becomes a red leaf, a new key in a leaf group. If the parent is black, the new key fits into the group (no rule is broken). If the parent is red, the shape is a chain of two reds, and the **uncle** (the parent's sibling) decides: a **red uncle** means the grandparent group is a full 4-node, so the new key causes an overflow, a **split**, done by recolouring (parent and uncle black, grandparent red) and continuing at the grandparent; a **black uncle** (or none) means the group has room but the wrong shape, and one or two **rotations** (single or double, as in L09) with a recolouring fix it and **end** the insertion. The repository's chapter on [tree variants](../../../../02_Data_Structures/02b_DS_Variants_Advanced/03_tree_variants.md#43-red-black-tree) states the rules and draws a larger example. The repository's [insert fix-up table](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md#111-insert-fix-up) lists the same four cases and states that insertion needs at most two rotations after the recolouring chain stops. The measurement (`DemoL10 rb`, third table) confirms it:

```text
--- n keys, three insertion orders: height, black height, 2-3-4 tree height, rotations and recolourings per insertion ---
      n   order        height  2lg(n+1)  black h.  2-3-4 levels  nodes with 1/2/3 keys     rotations  recolourings  max rot. in one insertion  colour rules ok
   1000   random          11     19.93         6             6        139/219/141            584           493                    2                  yes
   1000   ascending       16     19.93         9             9        979/3/5            983           978                    1                  yes
   1000   alternating     16     19.93         9             9        979/3/5           1477           978                    2                  yes
 100000   random          20     33.22        11            11      15953/22078/13297          58175         51317                    2                  yes
 100000   ascending       30     33.22        16            16      99965/10/5          99969         99964                    1                  yes
 100000   alternating     30     33.22        16            16      99965/10/5         149958         99964                    2                  yes
1000000   random          23     39.86        12            12     159433/220557/133151         583112        513129                    2                  yes
1000000   ascending       36     39.86        19            19     999958/12/6         999963        999957                    1                  yes
1000000   alternating     36     39.86        19            19     999958/12/6        1499949        999957                    2                  yes
```

(Column "black h." is the black height, which equals the number of levels of the decoded 2-3-4 tree, shown in the next column; "nodes with 1/2/3 keys" counts the nodes of the decoded tree. The program checks the colour rules on every tree: the last column.) No insertion used more than 2 rotations. Recolourings (splits) per insertion: 0.51 for random order at n = 10⁶; for ascending order about 1.0, because the decoded tree has almost only 1-key nodes, the same sorted-input effect as in §3.

**The height bound.** Let the decoded 2-3-4 tree have L levels. Every node has at least two children, so level i has at least 2ⁱ⁻¹ nodes, each with at least one key, and **n ≥ 2ᴸ − 1**, i.e. L ≤ log₂(n + 1). On a root-to-leaf path of the red–black tree each group contributes at most two nodes (the black one and one red child), so the path has at most 2L nodes: the number of levels is at most 2L, and the height in edges at most 2L − 1:

**height < 2 log₂(n + 1).**

The measured heights obey it: 36 against 39.86 for a million ascending keys, 23 for random keys. Note the contrast with L09: the AVL tree built from the same ascending keys has height **19** (Lab 5 measures the same), and the red–black tree has 36, almost twice as tall. Random order gives 23 in both. The red–black tree allows a taller tree because a path may alternate black and red nodes.

🔬 **Section Challenge — Decoding**

**Challenge 3 (Trace):** The red–black tree (1b 2b (3b 4r (5r 6b 7r))) encodes which 2-3-4 tree? What is its black height, and how many nodes does the shortest and the longest root-to-empty path have?

<details><summary>Answer</summary>

Merging each red node into its black parent gives the groups [2 4] (black 2 with its red child 4), [1], [3] and [5 6 7] (black 6 with its red children 5 and 7), that is the tree [[1] 2 [3] 4 [5 6 7]] with two levels. The black height is **2**: the path 2 → 1 → empty has the black nodes 2 and 1, the path 2 → 4 → 3 → empty has 2 and 3, and the path 2 → 4 → 6 → 5 → empty has 2 and 6 (4 and 5 are red). The shortest path to an empty position has 2 nodes and the longest 4: a path can be at most twice as long as another, because between two black nodes there is at most one red node.

</details>

## 8. java.util.TreeMap

The Javadoc of `java.util.TreeMap` states that it is "a Red-Black tree based NavigableMap implementation" and that it provides guaranteed log(n) time cost for `containsKey`, `get`, `put` and `remove`. That is all this lecture takes from the documentation; the field layout below is an implementation detail and is read here only to measure. `DemoL10 treemap` reads the root and the colours of a `TreeMap` by reflection (JDK 8 field names `root`, `left`, `right`, `color`) and counts height, average depth and colour violations:

```text
$ java -Xss1m -Xmx2g DemoL10 treemap
--- java.util.TreeMap read through reflection (JDK 8 field names root/left/right/color) ---
      n   order        height  2lg(n+1)  average depth  red nodes  red-red edges  root black
   1000   random          11     19.93           8.24        501              0         yes
   1000   ascending       16     19.93           8.41         13              0         yes
 100000   random          20     33.22          15.00      48672              0         yes
 100000   ascending       30     33.22          15.10         20              0         yes
1000000   random          23     39.86          18.45     486859              0         yes
1000000   ascending       36     39.86          18.33         24              0         yes
```

The `TreeMap` has the black root, no red node with a red child (the colour rules of §7), and heights below 2 log₂(n + 1), as the theory says. The heights equal the heights of our own insertion-only tree of §7 in all six cases (11, 16, 20, 30, 23, 36), which is consistent with both inserting as §7 describes (this is an observation, not a proof). Which of AVL and red–black is better? From what was **measured** in L09 and here, per insertion: for random keys the AVL tree used 0.47 rebalancing steps (0.70 single rotations) at n = 10⁵, the red–black tree 0.58 rotations and 0.51 recolourings at n = 10⁶; for ascending keys both rotate about once per insertion; for ascending keys the AVL tree is 19 levels deep, the red–black tree 36. The differences in rotation counts are small, and the tree-height difference favours AVL for lookups. Deletion in a red–black tree is not implemented or measured in this unit, so nothing is claimed about it; the repository's tables of [AVL against red–black](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md#113-why-java-uses-red-black-not-avl-for-treemap) assert more than these measurements show, and the exercises of Sheet 5 do not rely on them.

## 9. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| A B-tree index is far larger than the data (nodes 30–50% full) | Sorted (ascending) insertion splits the full rightmost node in the middle and never fills the left halves (33% to 50% measured) | Print keys per node (§3: 1.0 for ascending against 1.3 to 21 for random) | Bulk-load sorted data with full nodes, or split the rightmost node unevenly |
| Every update is slow although the average is fine | b = 2a − 1: an insertion and a deletion at the boundary cascade up the whole tree (§5) | Count splits and merges per operation on a repeated insert/delete of one key | Use b ≥ 2a (split at half, merge below half) |
| Underfull node left after a deletion | Borrow tried only from one side, or merge arithmetic wrong at the root | Validate "every non-root node has ≥ a − 1 keys" after every operation | Try both siblings; shrink the root when it has one child |
| Tree gets taller on every insert at the top | Root split creates a new root but forgets to link both halves, or splits at the wrong index | Check that all leaves have the same depth after each split | Test splits with b = 3 and b = 4, the smallest cases |
| Red–black tree with two red nodes in a row | The uncle case skipped: recolouring done but no continuing at the grandparent | Validate the four colour rules (§7) after every insertion | Loop until the parent is black or the root is reached |
| `TreeMap` iteration or `get` fails on mutable keys | Keys changed after insertion violate the search order; the structure is balanced but the order is not (the repository's [comparator trap](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md#141-comparator-contract-trap)) | Check the order invariant, not only the colours | Immutable keys; a comparator consistent with equals |
| Index lookups cost many disk reads although the tree is a B-tree | Node size far below the block size (small b), so the height is that of a binary tree | Compute b from the block size as in §6 and compare with the measured height | Size nodes to blocks; larger b |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A balanced binary tree is the best search tree." | It is optimal when a comparison costs one step. When a node read costs a block, a 512-way node needs 3.00 visits where the binary tree needs 19.45 (sections 1 and 6). |
| "An (a,b)-tree stays balanced by rotations, like an AVL tree." | It uses splits, borrows and merges, and grows or shrinks only at the root, so all leaves stay at one depth (sections 2 to 4). |
| "A split makes the tree taller." | Only a split of the root does, and then every leaf moves down one level together (section 3). |
| "b = 2a − 1 is the best choice because it wastes the least space." | It is the smallest legal b, but an insert and a delete of one key can restructure every level each time. With b ≥ 2a the same workload costs nothing after the first insert (section 5). |
| "A red–black tree is never taller than an AVL tree." | For a million ascending keys it is 36 levels against 19 (section 7). |
| "Every red–black insertion rotates." | A red uncle means a recolouring and the repair moves up; only a black uncle rotates, and no measured insertion needed more than 2 rotations (section 7). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Block** | the unit in which memory or disk is read; reading more of the same block is almost free |
| **External-memory model** | a cost model that counts block transfers and nothing else |
| **(a,b)-tree** | a search tree with a to b children per node (the root 2 to b), all leaves at the same depth, b ≥ 2a − 1 |
| **Black height** | the number of black nodes on a path from the root to an empty position, equal for all paths; the number of levels of the 2-3-4 tree |
| **Uncle** | the sibling of a node's parent; its colour decides between recolouring and rotating |

## 10. The lecture on one page

- A binary tree costs a block transfer per comparison: 19.45 node visits per search among 10⁶ keys in a `TreeMap`. A node as large as a block cuts this to 3.00 (b = 512) or 5.90 (b = 16).
- An **(a,b)-tree** (a ≥ 2, b ≥ 2a − 1) keeps all leaves at the same depth, with a to b children per node. Its height is at most log_a((n + 1)/2) and at least log_b(n + 1) − 1 (derived and measured).
- **Insertion** splits an overfull node and moves its middle key up; a root split adds a level. At most n/(a − 1) splits happen in n insertions (derived; measured 99,978 of 100,000 for a = 2 with ascending keys). **Deletion** borrows from a sibling with spare keys, or merges, and the repair may travel up; the root shrinks when it has one child.
- With **b = 2a − 1** an insert/delete pair at the right place restructures h + 1 nodes every time (measured: 2.00 per operation at h = 3, 3.50 at h = 6); with **b ≥ 2a** the same workload restructures nothing after the first insertion.
- A **B-tree** is an (a,b)-tree with b chosen from the block size: 511 keys and 512 child numbers of 4 bytes fit a 4 KiB block; a range of 1,000 keys cost 6 node visits.
- A **red–black tree** encodes a 2-3-4 tree: black node = 2-node, black with one red child = 3-node, black with two red children = 4-node. The colour rules are the conditions for decoding; insertion with a red uncle is a split, with a black uncle one or two rotations (at most 2, measured). Height < 2 log₂(n + 1), measured 36 for a million ascending keys against 19 for AVL. `java.util.TreeMap` is a red–black tree by its Javadoc, and its measured structure obeys the rules.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in parentheses.

1. In the (2,4)-tree [[10] 20 [30 40]] delete 10. Which repair happens, and what is the tree afterwards? (4)
2. A block holds 8 KiB, and keys and child numbers take 8 bytes each. What is the largest b with b − 1 keys and b child numbers in one block? With a = b/2, how many nodes does a search among 10⁶ keys visit at most? (6, 2)
3. A 2-3-4 tree holds 10⁶ keys. How many levels can it have at most, and at most how tall can the red–black tree that encodes it be? (7)

<details><summary>Answers with reasons</summary>

1. Deleting 10 empties the leaf (the minimum is a − 1 = 1 key). The right sibling [30 40] has 2 keys, more than the minimum, so a **borrow** happens: 20 moves down, 30 moves up. The tree is [[20] 30 [40]].
2. (b − 1) · 8 + b · 8 = 16b − 8 ≤ 8,192 gives b ≤ 512.5, so b = 512 (8,184 bytes). With a = 256, h ≤ log₂₅₆(500,000.5) = 2.37, so h ≤ 2 edges and at most 3 node visits.
3. Levels L satisfy n ≥ 2ᴸ − 1, so L ≤ log₂(1,000,001) = 19.93, that is L ≤ 19. A root-to-leaf path has at most 2 nodes per level, 38 nodes, which is 37 edges.

</details>

If all three are right, do [Lab 5](../labs/LAB5_Balanced_Search_Trees.md).

**Next:** [L11 Graphs I](L11_Graphs_Traversal_Topological_Order_And_Components.md) leaves keys and order behind: the same pointers now connect arbitrary vertices, BFS and DFS replace the descent from the root, and the question changes from "where does this key belong?" to "what can be reached from here?".

## Reading

- algs4 §3.3 *Balanced Search Trees* and §6.2 *B-trees* (read before Lab 5 and Sheet 5, Part A).
- ODS Ch 9 *Red-Black Trees* and Ch 14 *External Memory Searching*.
- Repository material used above: [database internals, T1](../../../../08_SQL/47_Theory_Deep_Dive_Database_Internals.md#t1-b-tree-internals--math), [tree variants, 4.3](../../../../02_Data_Structures/02b_DS_Variants_Advanced/03_tree_variants.md#43-red-black-tree), [B-tree architecture](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md#31-b-tree-internal-architecture), [the B-tree height proof corner](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md#proof-corner----b-tree-minimum-degree-and-height), [the red–black insert fix-up](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md#111-insert-fix-up).

Chapter and section titles were checked against each book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the books'.
