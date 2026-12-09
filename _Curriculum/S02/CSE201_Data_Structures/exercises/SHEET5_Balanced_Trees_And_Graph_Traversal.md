> **Navigation**: [← B2-ADS syllabus](../README.md) · Weeks 10–11 · Lectures: [L10 (search trees II)](../lectures/L10_AB_Trees_B_Trees_And_Red_Black_Trees.md), [L11 Graphs I](../lectures/L11_Graphs_Traversal_Topological_Order_And_Components.md) · Labs: [Lab 5](../labs/LAB5_Balanced_Search_Trees.md), [Lab 6](../labs/LAB6_Graph_Traversal.md)

# Exercise Sheet 5 — Balanced Trees and Graph Traversal

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md): outcome 6 is maintaining balanced search trees, outcome 7 is applying BFS and DFS to reachability, topological order, and strongly and biconnected components, outcome 1 is analysis) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Every computed answer in Part B is reproduced by [`../labs/lab6/Sheet5PartBCheck.java`](../labs/lab6/Sheet5PartBCheck.java) (`javac Sheet5PartBCheck.java && java Sheet5PartBCheck`). Adjacency lists are always in increasing order unless an exercise gives them.

## Part A — (a,b)-trees, B-trees and red–black trees (L10)

Every computed answer in Part A is reproduced by [`../labs/lab5/Sheet45Check.java`](../labs/lab5/Sheet45Check.java) (`javac DemoL09.java DemoL10.java Sheet45Check.java && java Sheet45Check`, run in `labs/lab5/`). Nodes of (a,b)-trees are written `[c₀ k₁ c₁ k₂ …]` with the children in brackets between the keys. In red–black trees `b` after a key means black and `r` red.

### Exercise A1 ★ — Heights and block transfers (outcome 6; L10 §2, §6)

(a) Between which heights (in edges) can an (2,4)-tree with n = 1,000 keys lie? (b) A B-tree is an (a,b)-tree with a = 256 and b = 512 and stores 10⁹ keys. Between which heights does it lie, and how many nodes does a search visit at most? (c) A block holds 4,096 bytes; keys and child block numbers take 4 bytes each. What is the largest b, and how many bytes does a full node use?

<details><summary>Solution</summary>

(a) Upper bound h ≤ log_a((n + 1)/2) = log₂(500.5) = 8.97, so h ≤ **8**. Lower bound h ≥ log_b(n + 1) − 1 = log₄(1001) − 1 = 4.98 − 1 = 3.98, so h ≥ **4**. The height lies between 4 and 8.

(b) h ≤ log₂₅₆((10⁹ + 1)/2) = 3.61, so h ≤ 3; h ≥ log₅₁₂(10⁹ + 1) − 1 = 3.32 − 1 = 2.32, so h ≥ 3. The height is **exactly 3** and a search visits at most **4 nodes**.

(c) A node with b children holds b − 1 keys: 4(b − 1) + 4b = 8b − 4 ≤ 4,096 gives b ≤ 512. A full node has 511 keys and 512 child numbers: 511 · 4 + 512 · 4 = **4,092 bytes**.

</details>

**Grading.** Full: both bounds in (a) and (b) with the formulas, and the correct b and byte count in (c). Partial: only the upper bound, or b = 512 without the check of the byte count. None: using log₂ n for a B-tree.

---

### Exercise A2 ★★ — Splits, borrows and merges (outcome 6; L10 §3, §4)

Insert 5, 3, 8, 1, 4, 7, 9, 2, 6, 10, in this order, into an empty (2,4)-tree (every node has 1 to 3 keys; a node with 4 keys is split, and the key at position 1, counting from 0, moves up). Give the tree after every insertion that splits, and the number of splits. Then delete 8, 1, 3, 2, in this order, and give the tree after each deletion, naming borrows and merges.

<details><summary>Solution</summary>

Insertions: 5, 3, 8 fill the root leaf: [3 5 8]. **Insert 1** makes [1 3 5 8], which splits: 3 moves up: **[[1] 3 [5 8]]**. Insert 4: [[1] 3 [4 5 8]]. **Insert 7** overfills the right leaf [4 5 7 8]: 5 moves up: **[[1] 3 [4] 5 [7 8]]**. Insert 9: [[1] 3 [4] 5 [7 8 9]]; insert 2: [[1 2] 3 [4] 5 [7 8 9]]. **Insert 6** is larger than 5 and smaller than 7, so it goes into the leaf to the right of 5, which is [7 8 9]: the leaf becomes [6 7 8 9], splits, and 7 moves up: **[[1 2] 3 [4] 5 [6] 7 [8 9]]**. Insert 10: [[1 2] 3 [4] 5 [6] 7 [8 9 10]]. **3 splits** in total (at the insertions of 1, 7 and 6).

Deletions: delete 8 from [8 9 10]: [[1 2] 3 [4] 5 [6] 7 [9 10]]. Delete 1: [[2] 3 [4] 5 [6] 7 [9 10]]. **Delete 3** is in the root; replace it by its successor 4, taken from the leaf [4], which becomes empty. Its left sibling [2] and its right sibling [6] both have the minimum of one key, so no borrow is possible: **merge** the empty leaf with the left sibling [2] and the separator 4 into [2 4]: **[[2 4] 5 [6] 7 [9 10]]**. Delete 2: [[4] 5 [6] 7 [9 10]]. Totals: 0 borrows, 1 merge.

</details>

**Grading.** Full: all three split trees, the count 3, and the merge with the successor reasoning. Partial: trees right but the merge described as a borrow, or the successor step missed. None: splitting at the wrong key (moving up the largest key) so that the node sizes are wrong.

---

### Exercise A3 ★★ — Red–black trees and 2-3-4 trees (outcome 6; L10 §7)

(a) Insert 1, 2, …, 10 in ascending order into an empty red–black tree (insertion as in L10 §7). Give the final tree with colours, the 2-3-4 tree it encodes, and the number of rotations and of recolourings (splits) used. (b) The 2-3-4 tree [[10] 20 [[30 40] 50 [60 70 80]]] has the root 20 with children [10] and [50]; [50] has children [30 40] and [60 70 80]. In how many ways can it be written as a red–black tree? Give them.

<details><summary>Solution</summary>

(a) The tree is **((1b 2b 3b) 4b (5b 6b (7b 8r (. 9b 10r))))**: root 4, left child 2 with children 1 and 3 (all black), right child 6 with left child 5 and right child 8 (red), whose children are 7 (black) and 9 (black) with the red right child 10. Merging each red node into its black parent gives the 2-3-4 tree **[[[1] 2 [3]] 4 [[5] 6 [7] 8 [9 10]]]**: the root [4], children [2] and [6 8], and so on. The sequence used **5 rotations** and **5 recolourings**.

(b) The nodes [20], [10], [50], [60 70 80] each have one encoding (2-nodes are black, the 4-node is the black middle key with two red children). The only 3-node [30 40] has two: black 30 with red right child 40, or black 40 with red left child 30. So there are **2 encodings**: **(10b 20b ((. 30b 40r) 50b (60r 70b 80r)))** and **(10b 20b ((30r 40b .) 50b (60r 70b 80r)))**; the program decodes both and gets the same 2-3-4 tree.

</details>

**Grading.** Full: tree, 2-3-4 tree and both counts in (a); both encodings in (b). Partial: right tree and encoding but counts missing, or only one encoding in (b). None: colouring that puts two red nodes in a row, or decoding by merging a red node into its red child.

---

### Exercise A4 ★★★ — Why b = 2a − 1 is expensive (outcome 6; L10 §5)

A **full** (2,3)-tree of height 3 has 80 keys (every node has 2 keys; keys 0, 2, 4, …, 158). Insert the key 1, then delete it. (a) How many nodes split, what is the height afterwards, and what does the deletion do? (b) The same experiment on a full (2,4)-tree of height 3 (255 keys). (c) Explain the difference in terms of the arithmetic of splitting and merging, and say what happens if the pair is repeated 10 times.

<details><summary>Solution</summary>

(a) Every node on the path from the leaf to the root is full, so the leaf and all its three ancestors overflow: **4 splits**, the last one at the root, which creates a new root: the height becomes **4**. The deletion of 1 reverses this: **4 merges**, the root disappears again and the height is **3**. Repeating the pair 10 more times costs 40 splits and 40 merges: every operation restructures h + 1 = 4 nodes.

(b) In the (2,4)-tree the insertion also splits **4** nodes and the height becomes 4, but the deletion of 1 needs **no merge and no borrow** (the height stays 4), and 10 more pairs cost 0 restructurings.

(c) With b = 2a − 1 = 3, an overfull node has 3 keys, one goes up, and two nodes of exactly a − 1 = 1 key remain: both at the minimum. The deletion makes a node underfull (0 keys), its sibling has the minimum, so the repair is a merge: (a − 2) + (a − 1) + 1 = 2a − 2 = 2 keys = b − 1, a full node again, ready to split at the next insertion, at every level. With b = 4 ≥ 2a, the merge of the deletion would produce at most b − 2 keys, so a node always keeps room for one more key, and the split halves are not both at the minimum; the cycle does not start (measured: 0 restructurings in the repeated pairs).

</details>

**Grading.** Full: all counts in (a) and (b) and the arithmetic of (c) with the full node reproduced by the merge. Partial: counts right with a verbal explanation only ("more room"). None: claiming that deletions are always cheap in (a,b)-trees.

---

### Exercise A5 ★★★ — The height of a red–black tree (outcome 6; L10 §7)

A red–black tree has n keys and black height bh (the number of black nodes on every path from the root to an empty position). (a) Show n ≥ 2^bh − 1. (b) Show that every path has at most 2·bh nodes. (c) Conclude height < 2 log₂(n + 1) and evaluate for n = 10⁶; compare with the AVL bound of L09 and with the heights measured for ascending insertion.

<details><summary>Solution</summary>

(a) Decode the tree into a 2-3-4 tree: the groups of a black node with its red children are its nodes, and by the colour rule that all paths have the same number of black nodes, the 2-3-4 tree has bh levels, all leaves at the same depth. Every node has at least 2 children and at least 1 key, so level i has at least 2^(i−1) nodes and the tree has at least 1 + 2 + … + 2^(bh−1) = **2^bh − 1** keys. (Without decoding: the subtree below a black node of black height k has at least 2^k − 1 nodes, by induction: it has two subtrees of black height k − 1 or k, each with at least 2^(k−1) − 1 nodes, plus the node itself.)

(b) Red nodes have black parents, so between two black nodes on a path there is at most one red node, and a path of bh black nodes has at most bh red nodes: at most **2·bh nodes**, that is, height ≤ 2·bh − 1 edges.

(c) From (a), bh ≤ log₂(n + 1), so the number of nodes on a path is at most 2 log₂(n + 1) and the height in edges is **< 2 log₂(n + 1)**. For n = 10⁶: 2 log₂(1,000,001) = **39.86**, so h ≤ 39. The AVL bound of L09 for the same n is 27.38, so h ≤ 27; the measured heights are 36 for ascending keys and 23 for random keys (red–black) against 19 and 23 (AVL). The program also checks, for ascending insertion of n = 1 … 2,000 keys, that n ≥ 2^bh − 1 and that the number of nodes on a path never exceeds 2·bh; the largest ratio (number of nodes on the longest path) / log₂(n + 1) was 1.80, below the bound 2.

</details>

**Grading.** Full: all three parts, with the "at most one red between two blacks" argument in (b) and the numeric comparison in (c). Partial: (a) argued only for the decoded tree without justifying that all leaves lie at the same depth, or (c) without the comparison. None: assuming that the shortest and longest path are equal in length.

---

---

## Part B — Graph traversal (L11)

### Exercise B1 ★ — Choosing a representation (outcome 7; L11 §2)

(a) An undirected graph has 9 vertices with degrees 4, 3, 3, 3, 2, 2, 2, 1, 0. How many edges has it, and how many entries do its adjacency lists hold? (b) A road network has n = 2 × 10⁷ junctions and m = 5 × 10⁷ directed road segments. Estimate the memory of a one-bit-per-cell adjacency matrix and of offset arrays of 4-byte `int`s. (c) A program asks one million times "is there an edge u → v?" on a graph with n = 1,000 and m = 400,000 directed edges, and never lists neighbours. Which representation do you choose?

<details><summary>Solution</summary>

(a) The degrees sum to 20, so m = 20 / 2 = **10 edges** (handshaking lemma), and the lists hold **2m = 20 entries**, one per edge end.

(b) Matrix: n² = 4 × 10¹⁴ bits = 5 × 10¹³ bytes ≈ **50 TB**. Offset arrays: (n + 1 + m) × 4 bytes ≈ (2 × 10⁷ + 5 × 10⁷) × 4 = 2.8 × 10⁸ bytes ≈ **280 MB**. Only the lists are possible; the graph has 2.5 edges per vertex, so almost every matrix cell would be 0.

(c) The graph has 40% of the n(n − 1) ≈ 10⁶ possible edges, so it is dense, and the matrix needs only 10⁶ cells (1 MB as bytes, 125 kB as bits). Every query is then one array access, against O(deg u) ≈ 400 steps in a list (or O(log 400) ≈ 9 with sorted lists and binary search). **The matrix.**

</details>

**Grading.** Full: all three parts with numbers and the dense/sparse reasoning. Partial: (a) and (b) right, (c) chosen without the edge-test cost. None: answering (b) with "lists, because lists are always better" and no numbers.

---

### Exercise B2 ★ — BFS by hand (outcome 7; L11 §3)

Run BFS from vertex 0 on the undirected graph with vertices 0 … 7 and edges {0,1}, {0,2}, {1,3}, {2,3}, {2,4}, {3,5}, {4,5}, {5,6}. Write down the queue before each removal, the final distances and the BFS tree (the parent of each vertex). Then answer: is any edge inside a single BFS layer, and what does that tell you (see Exercise B7)?

<details><summary>Solution</summary>

Queue before each removal: [0], [1, 2], [2, 3], [3, 4], [4, 5], [5], [6].

- Remove 0: append 1 and 2 (distance 1).
- Remove 1: neighbours 0 (labelled), 3 → distance 2.
- Remove 2: neighbours 0 and 3 (labelled), 4 → distance 2.
- Remove 3: neighbours 1, 2 (labelled), 5 → distance 3.
- Remove 4: neighbours 2, 5 (labelled).
- Remove 5: neighbour 6 → distance 4.
- Remove 6: nothing new.

**dist = [0, 1, 1, 2, 2, 3, 4, −1]**, **parent = [−, 0, 0, 1, 2, 3, 5, −]**. Vertex 7 has no edges and keeps −1. Every edge joins two consecutive layers (for example {2, 3} joins layers 1 and 2, and {4, 5} joins layers 2 and 3); **no edge lies inside one layer**, so by Exercise B7 the graph is bipartite: even layers {0, 3, 4, 6} on one side, odd layers {1, 2, 5} on the other, and 7 on either.

</details>

**Grading.** Full: all seven queue states, the distances, the parents, and the layer observation. Partial: right distances with a wrong queue trace (for example, appending 3 twice). None: a DFS order instead of a BFS order.

---

### Exercise B3 ★★ — DFS timestamps and edge kinds (outcome 7; L11 §4)

A directed graph has vertices 0 … 5 and the adjacency lists 0: [1, 3, 4], 1: [2], 2: [0, 3], 3: [1], 4: [3, 5], 5: [] . Run DFS from 0 (then from any vertex still white, in increasing order), with the clock starting at 1. (a) Give d/f for every vertex. (b) Classify every edge as tree, back, forward or cross. (c) Name a cycle the back edges prove.

<details><summary>Solution</summary>

Edges in the order DFS examines them: 0→1 **tree**, 1→2 **tree**, 2→0 **back** (0 is gray), 2→3 **tree**, 3→1 **back** (1 is gray), 0→3 **forward** (3 is black and d[0] < d[3]), 0→4 **tree**, 4→3 **cross** (3 is black and d[4] > d[3]), 4→5 **tree**.

(a) d/f: **0: 1/12, 1: 2/7, 2: 3/6, 3: 4/5, 4: 8/11, 5: 9/10.** Every vertex was reached from 0, so no second start is needed.

(b) Tree edges 0→1, 1→2, 2→3, 0→4, 4→5; back edges 2→0 and 3→1; forward edge 0→3; cross edge 4→3.

(c) 2→0 closes **0 → 1 → 2 → 0**; 3→1 closes **1 → 2 → 3 → 1**.

</details>

**Grading.** Full: all six d/f pairs and all nine classifications. Partial: timestamps right, one or two classifications wrong (most often 0→3 called a tree edge: by the time 0 examines it, 3 is already finished). None: classifications based on the drawing rather than on colours at examination time.

---

### Exercise B4 ★★ — When is the topological order unique? (outcome 7; L11 §5)

(a) Show that a DAG has exactly one topological order if and only if Kahn's queue never holds more than one vertex. (b) Show that this happens exactly when the DAG has a directed path through all n vertices. (c) How many topological orders do the DAGs {0→1, 1→2, 0→2} and {0→1, 0→2} have?

<details><summary>Solution</summary>

(a) If the queue ever holds two vertices x and y, neither has a remaining incoming edge. Outputting x next or y next both continue to complete orders (what remains is still a DAG), and the two orders differ in the relative position of x and y. Conversely, if the queue always holds one vertex, every step has exactly one choice, and every topological order is a possible run of Kahn's algorithm (an order's first vertex has in-degree 0, and so on), so the order is unique.

(b) If the queue always holds one vertex, then for i ≥ 1 the queue was empty after vᵢ was removed, so vᵢ₊₁ entered while vᵢ's edges were processed: vᵢ → vᵢ₊₁ is an edge, and v₁ … vₙ is a path through all vertices. Conversely, if such a path exists, every topological order must respect its n − 1 edges, which fixes the order completely.

(c) **1** (0, 1, 2: the path 0 → 1 → 2 passes through all three vertices) and **2** (0, 1, 2 and 0, 2, 1). The checker counts them by trying all 3! permutations.

</details>

**Grading.** Full: both directions of (a) and (b), and (c). Partial: one direction of each, or (c) only. None: "unique because Kahn's algorithm is deterministic" (any implementation is deterministic; the question is whether other valid orders exist).

---

### Exercise B5 ★★ — Kosaraju by hand (outcome 7; L11 §6)

Use the graph of Exercise B3. (a) Give the finishing order of the first pass (it is the order of the f values). (b) Write down the reversed graph and run the second pass in decreasing finishing order; give each search's start vertex and the component it finds. (c) Draw the condensation and check the numbering rule comp[u] ≤ comp[v].

<details><summary>Solution</summary>

(a) By increasing f: **[3, 2, 1, 5, 4, 0]** (f = 5, 6, 7, 10, 11, 12).

(b) Reversed lists: 0: [2], 1: [0, 3], 2: [1], 3: [0, 2, 4], 4: [0], 5: [4]. Decreasing finishing order starts with 0.

- Search from **0** in the reversed graph: 0 → 2 → 1 → 3 → 4 (through 3 → 4, the reverse of 4 → 3), and 1 → 0, 3 → 0, 3 → 2 and 4 → 0 lead back to labelled vertices. **Component 0 = {0, 1, 2, 3, 4}.**
- Next unassigned in decreasing order: 4 is assigned, so **5**: its reversed list [4] leads only to an assigned vertex. **Component 1 = {5}.**

So 0, 1, 2, 3 and 4 are mutually reachable: 0 reaches 4 directly, and 4 → 3 → 1 → 2 → 0 leads back.

(c) The condensation has one edge, {0,1,2,3,4} → {5} (from 4 → 5), and comp[4] = 0 ≤ comp[5] = 1. Every other edge lies inside component 0.

</details>

**Grading.** Full: correct finishing order, both searches with start vertices, the two components and the numbering check. Partial: correct components found by inspection but the second pass not traced. None: searching the original graph in the second pass, which merges everything reachable from 0.

---

### Exercise B6 ★★★ — Biconnected components with an edge stack (outcome 7; L11 §7)

Use the graph of L11 §7: edges {0,1}, {1,2}, {2,0}, {1,3}, {3,4}, {4,5}, {5,3}, {4,6}. Run the low-link DFS from 0 and keep a stack of edges: push a tree edge v–w just before descending to w, and push a back edge v–x when you meet it (only once, from the lower end, that is when d[x] < d[v]). After returning from a child w of v, if low[w] ≥ d[v], pop edges up to and including v–w: they form one biconnected component. Give the edges of each component in the order they are popped.

<details><summary>Solution</summary>

Lists: 0: [1, 2], 1: [0, 2, 3], 2: [0, 1], 3: [1, 4, 5], 4: [3, 5, 6], 5: [3, 4], 6: [4]. The DFS pushes 0–1, 1–2, then the back edge 2–0, then 1–3, 3–4, 4–5, the back edge 5–3, and 4–6. Pops:

1. Returning from 6 to 4: low[6] = 7 ≥ d[4] = 5 → pop **[4–6]**.
2. Returning from 4 to 3: low[4] = 4 ≥ d[3] = 4 → pop **[5–3, 4–5, 3–4]**.
3. Returning from 3 to 1: low[3] = 4 ≥ d[1] = 2 → pop **[1–3]**.
4. Returning from 1 to 0: low[1] = 1 ≥ d[0] = 1 → pop **[2–0, 1–2, 0–1]**.

Four blocks: the bridge 4–6, the triangle 3–4–5, the bridge 1–3 and the triangle 0–1–2. The articulation points 1, 3, 4 are exactly the vertices that lie in more than one block. At the root the test low[w] ≥ d[root] always holds; that is correct, because each child subtree of the root is its own block.

</details>

**Grading.** Full: the four blocks with the correct pop moments and the low/d values that trigger them. Partial: the four blocks right but found by inspection, or one pop moment wrong. None: listing vertex sets that overlap incorrectly (for example putting 6 into the triangle 3–4–5).

---

### Exercise B7 ★★★ — Bipartite graphs and BFS (outcome 7; L11 §3)

A graph is **bipartite** if its vertices can be coloured with two colours so that every edge joins different colours. Prove: a connected undirected graph is bipartite if and only if no edge joins two vertices in the same BFS layer. Derive an O(n + m) algorithm that either returns a two-colouring or an **odd cycle** (a cycle with an odd number of edges), and explain why an odd cycle proves that no two-colouring exists.

<details><summary>Solution</summary>

*No edge inside a layer ⇒ bipartite.* Every edge of an undirected graph joins layers whose distances differ by at most 1 (if d[u] ≤ d[v] − 2, the edge would give v a shorter path). With no edge inside a layer, every edge joins layers d and d + 1, so colouring even layers one colour and odd layers the other is a two-colouring.

*An edge inside a layer ⇒ odd cycle ⇒ not bipartite.* Let {u, v} join two vertices of layer d. Follow BFS-tree parents from u and from v up to their lowest common ancestor a, at layer k < d. The two tree paths have length d − k each; with the edge {u, v} they form a cycle of length 2(d − k) + 1, which is odd. An odd cycle cannot be two-coloured: going around it, colours must alternate, and after an odd number of steps you arrive back at the start with the opposite colour.

*Algorithm.* Run BFS, recording parents. Scan all edges; if none joins equal distances, return colour = d mod 2. Otherwise take the offending edge and walk parents up from both ends in lockstep until they meet, which gives the odd cycle. BFS is O(n + m), the scan O(m), the walk O(n). For a disconnected graph, run it from every unlabelled vertex.

</details>

**Grading.** Full: both directions, the parity argument for odd cycles, and the algorithm with its cost. Partial: one direction, or the algorithm without the proof that an in-layer edge gives an odd cycle. None: "try both colourings" (exponential) or using DFS depth parity without handling back edges.

---

### Exercise B8 ★★ — Counting shortest paths (outcome 7; L11 §3)

Modify BFS so that it also computes cnt[v], the **number of different shortest paths** from s to v. Prove your rule correct, give its running time, and run it on the graph of Exercise B2 from vertex 0. Why must cnt be stored as a 64-bit integer or larger in practice?

<details><summary>Solution</summary>

*Rule.* cnt[s] = 1. When BFS examines the edge v → w: if w is new, set d[w] = d[v] + 1 and cnt[w] = cnt[v]; if w already has d[w] = d[v] + 1, add cnt[v] to cnt[w]; otherwise do nothing.

*Proof.* Every shortest path to w ends with an edge v → w with d[v] = d[w] − 1, and different last edges or different paths to v give different paths, so cnt[w] = Σ cnt[v] over those predecessors v. All of them are removed from the queue before w (they are in an earlier layer), and each adds its count when it scans its edge to w. By induction on the layer, each cnt[v] is final before it is used. The cost is unchanged: **O(n + m)**.

*On B2's graph from 0:* **cnt = [1, 1, 1, 2, 1, 3, 3, 0]**. Vertex 3 is reached by 0–1–3 and 0–2–3 (2 paths). Vertex 5 gets cnt[3] + cnt[4] = 2 + 1 = 3. Vertex 6 inherits 3 from 5. Unreachable 7 has 0.

*Overflow.* Counts multiply along layers. A chain of k "diamonds" (from each junction, two parallel two-edge routes to the next junction, so 3 new vertices per diamond) has 2ᵏ shortest paths to its last junction, so 31 diamonds, 94 vertices, already give 2³¹ paths and overflow a signed 32-bit `int`. Use `long`, a modulus, or `BigInteger`.

</details>

**Grading.** Full: the rule, the induction (predecessors in an earlier layer are final), O(n + m), the correct counts and the overflow example. Partial: correct counts by enumeration without the rule's proof. None: counting by enumerating all paths (exponential).
