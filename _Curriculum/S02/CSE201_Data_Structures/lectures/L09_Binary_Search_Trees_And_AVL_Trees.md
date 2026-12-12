> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 9 · Lab: [Lab 5](../labs/LAB5_Balanced_Search_Trees.md) · Exercises: [Sheet 4](../exercises/SHEET4_Priority_Queues_And_Search_Trees.md) (Part B) · Next: [L10 (a,b)-trees, B-trees and red–black trees](L10_AB_Trees_B_Trees_And_Red_Black_Trees.md)

# L09 — Search Trees I: Binary Search Trees and AVL Trees

| | |
| --- | --- |
| **Why this matters** | Many programs ask for more than "is this key present": the next timestamp after 14:03:07, all orders between two dates, the median. A hash table cannot answer these without reading every key, and a search tree can (the median once every node also stores the size of its subtree, section 7). In section 1 the successor of a key among 100,000 costs 100,000 key reads in a `HashSet` and 15 comparisons in a tree. But a plain tree fed sorted keys (timestamps and auto-increment identifiers arrive that way) turns into a linked list: 2,000 sorted keys cost 1,999,000 comparisons, against 25,124 for the same keys in random order (section 3). The AVL tree guarantees a height of at most about 1.44 log₂ n whatever the insertion order: never above 27 for a million keys, and a million sorted keys gave 19 (section 4). Java's `TreeMap` is built on this idea ([its methods are listed in the collections chapter](../../../../02_Data_Structures/03_Collections_Java/02_section_2_map_interface.md#treemap-methods-sorted-order)). |
| **Learning outcomes** | After this lecture you can (1) state the ordered-dictionary problem and explain why a hash table cannot answer its order queries; (2) search, insert into and delete from a binary search tree, including all three deletion cases, and count comparisons; (3) explain why the height of the tree, not its size, decides the cost, and predict the height for sorted and for random insertion order; (4) derive the AVL height bound from the recurrence N(h) = N(h−1) + N(h−2) + 1 and compare it with measured heights; (5) derive the four rebalancing cases from an imbalance and perform the rotations; (6) prove that an insertion needs at most one rebalancing step, and show why a deletion may need Θ(log n). |
| **Prerequisites** | L01 (recurrences, logarithms), L04–L05 (what a hash table can and cannot do), L07 (the quicksort recurrence, which reappears in §3); B1-DISC (induction, Fibonacci numbers) |
| **Reading** | algs4 §3.2 *Binary Search Trees*; ODS Ch 6 *Binary Trees* |
| **Time and route** | About 6 hours: 2 hours of lecture and 4 of reading, in three sittings. Sitting 1 is sections 1 to 3 (order queries, the search tree, why height decides the cost), sitting 2 is sections 4 and 5 (the AVL bound and rotations), sitting 3 is sections 6 to 9. Core path: sections 1, 2, 4, 5, 6, 7 and 8, with the results of section 3. Deep dives: the average-depth derivation in section 3, the sharper height bound in section 4, and the deletion measurements in section 6. Practice: three challenges, the self-test, then [Lab 5](../labs/LAB5_Balanced_Search_Trees.md) and [Sheet 4](../exercises/SHEET4_Priority_Queues_And_Search_Trees.md) (Part B). |
| **Verified on** | Every output below was produced on Windows 11 with Oracle JDK 1.8.0_211 (HotSpot 64-Bit Server VM 25.211-b12). The program is [`../labs/lab5/DemoL09.java`](../labs/lab5/DemoL09.java); run it with `javac DemoL09.java` and `java -Xss1m -Xmx2g DemoL09 <command>`, where the command is named above each output. Heights are counted in **edges**: the empty tree has height −1 and a single node has height 0. A "comparison" is one three-way comparison of the search key with a node's key. |

---

## Before you start

Six things from earlier are used all the time. Check that you can do the small example in each line.

- **Height counted in edges.** A single node has height 0, a path of three nodes has height 2, and the empty tree has height −1.
- **Binary search (L01).** In a sorted array of 1,000 keys, binary search needs at most 10 comparisons, because 2¹⁰ = 1,024 > 1,000.
- **Hash tables keep no order (L04).** Nothing in a hash table says which stored key comes after 41, so finding the successor means reading every key.
- **Fibonacci numbers (B1-DISC).** F(1) = F(2) = 1, and every further number is the sum of the two before it: 1, 1, 2, 3, 5, 8.
- **Induction (B1-DISC).** To show a claim for all h, show it for the first values and show that the claim for h − 1 and h − 2 gives it for h.
- **Harmonic numbers.** H₄ = 1 + 1/2 + 1/3 + 1/4 = 25/12; section 3 uses them.

## The big picture

```mermaid
flowchart LR
    A["Order queries: successor, range, minimum"] --> B["Binary search tree: left keys < node < right keys"]
    B --> C["Every operation costs about the height h"]
    C --> D{"In what order did the keys arrive?"}
    D -->|"random"| E["Measured height 2.2 to 2.5 log n, but order cannot be assumed"]
    D -->|"sorted"| F["Height n - 1: a linked list in disguise"]
    F --> G["AVL rule: the balance of every node is -1, 0 or +1"]
    G --> H["Height at most 1.44 log n, whatever the order"]
    G --> I["A rotation repairs a broken balance locally"]
    I --> J["Insertion needs one repair step, deletion up to log n"]
```

**How to read this diagram.** Follow the arrows from the left. The first three boxes are sections 1 to 3. The diamond asks about the order of arrival: the upper answer is the measurement of section 3, the lower one leads to the AVL rule of section 4, the rotations of section 5 and the repair counts of section 6.

**Three questions lead through the lecture.** Why does the cost of a search tree depend on the order in which keys arrive? How tall can a tree be if every node keeps its two subtrees within one level of each other? How much repair work does one insertion or deletion cause?

**The whole lecture in a few sentences.** An ordered dictionary answers order queries that a hash table cannot. A binary search tree does it by keeping smaller keys on the left and larger keys on the right, so a search discards one subtree per comparison, and its cost is the height. The height is small for random insertion order and equal to n − 1 for sorted order. An AVL tree forbids the bad shapes with one local rule, that the two subtrees of every node differ in height by at most 1. This rule forces the height below 1.44 log₂ n, because the thinnest such trees grow like the Fibonacci numbers. A broken balance is repaired by a single or a double rotation, which keeps the in-order sequence. One insertion needs at most one such repair; a deletion can need about half as many repairs as the tree has levels.

---

## 1. The problem: a dictionary that knows about order

A **dictionary** stores keys (with values) and answers three questions: is this key present, insert this key, delete this key. Hash tables (L04, L05) answer all three in expected constant time, so for a plain dictionary there is nothing to improve. Many programs, however, ask questions that **use the order of the keys**:

- *Successor and predecessor.* What is the next timestamp after 14:03:07? Which price is the closest one above 99.50?
- *Minimum and maximum.* Which pending job has the earliest deadline?
- *Range queries.* List all orders placed between two dates; count the users whose age lies in [20, 30].
- *Rank and selection.* How many keys are smaller than x? Which key is the median?

A structure that supports these together with insertion and deletion is an **ordered dictionary** (also called a sorted map). Java's `TreeMap` is one, and its methods `ceilingKey`, `firstKey` and `subMap` are the questions above.

**Why hashing cannot do it.** A good hash function scatters neighbouring keys over the whole table; that is the point of it (L04). The position of a key in the table therefore carries no information about its rank. The only way to find the successor of q in a hash table is to look at every key. The program `DemoL09 order` makes this concrete on 100,000 random keys, once in a `HashSet` and once in the tree of §2:

```text
$ java -Xss1m -Xmx2g DemoL09 order
n=100000 random keys. successor of 50000 in a HashSet: scanned 100000 keys, answer 50001
successor of 50000 in the BST: 15 comparisons, answer 50001
minimum in the BST: 10 nodes visited, answer 0; in a HashSet: 100000 keys scanned
height of this BST: 40
range of 10 keys [40000, 40009]: reported 10, visited 35 nodes (k + 2*(h+1) = 92)
range of 100 keys [40000, 40099]: reported 100, visited 129 nodes (k + 2*(h+1) = 182)
range of 1000 keys [40000, 40999]: reported 1000, visited 1031 nodes (k + 2*(h+1) = 1082)
range of 10000 keys [40000, 49999]: reported 10000, visited 10022 nodes (k + 2*(h+1) = 10082)
```

The hash set reads 100,000 keys to answer one successor query; the tree reads 15. Sorting the keys first does not help if the set changes: a sorted array answers successor queries by binary search in about log₂ n steps, but an insertion then moves on average half the array (L02). A sorted linked list inserts in constant time once the position is known, but finding the position costs n. The ordered dictionary asks for **O(log n) for every operation**, and the tree is the structure that gets there by combining the two ideas: the *branching* of binary search and the *pointers* of a linked list.

---

## 2. Binary search trees

A **binary tree** is either empty or a node with a key, a left subtree and a right subtree. A **binary search tree** (BST) adds one rule, the **search-tree invariant**: for every node x, every key in the left subtree of x is smaller than x.key, and every key in the right subtree is larger. (We assume distinct keys; a repeated key replaces the value.)

(The repository also proves that [search and insert keep the invariant](../../../../02_Data_Structures/A1_DS_Correctness_Invariants/02_bsts_bst_property_balance_invariant_avl.md#bst-property-invariant).) The invariant has a consequence that makes everything else short: the **in-order traversal** (left subtree, node, right subtree) visits the keys in increasing order. By induction on the tree: the left subtree's keys come out first and are all smaller than the node, then the node, then the larger keys of the right subtree. A rotation (§5) is therefore any re-linking that keeps the in-order sequence unchanged; the repository explains the same point in [the rotation section of the tree chapter](../../../../03_Algorithms/05_Trees/03_tree_traversals.md#why-balance-is-life-or-death--and-the-rotation-that-saves-it).

**Search.** To find key k, compare with the root. If equal, done; if k is smaller, the invariant says that k can only be in the left subtree, so continue there; otherwise continue right. Each comparison discards one subtree, and the search ends at the key or at an empty subtree. The cost is **at most h + 1 comparisons**, where h is the height, because each step goes one level down.

**Insert.** Search for k. If the search ends at an empty subtree, put a new leaf there: that is the only place the invariant allows k, since every comparison on the way down has already decided on which side of each ancestor k belongs. Cost: the same h + 1 comparisons.

**Delete.** Search for k; let x be the node found. Three cases, in increasing difficulty:

1. *x is a leaf.* Unlink it.
2. *x has one child.* Replace x by its child. The child's subtree already lies on the correct side of all of x's ancestors.
3. *x has two children.* Neither child can take x's place by itself, since the other would have no parent. Instead, find the **successor** s of x: the smallest key in x's right subtree, reached by going right once and then left as far as possible. The node s has no left child, so removing it is case 1 or 2. Copy s.key into x and delete s from the right subtree. The invariant survives because s is larger than everything in the left subtree (it came from the right) and smaller than everything else in the right subtree (it was the minimum). The predecessor works symmetrically.

Here is the three-case delete as Java, on a node class with `key`, `left` and `right`:

```java
static Node delete(Node x, int k) {
    if (x == null) return null;
    if (k < x.key) x.left = delete(x.left, k);
    else if (k > x.key) x.right = delete(x.right, k);
    else {
        if (x.left == null) return x.right;        // cases 1 and 2
        if (x.right == null) return x.left;
        Node m = x.right;                           // case 3: the successor
        while (m.left != null) m = m.left;
        x.key = m.key;
        x.right = delete(x.right, m.key);
    }
    return x;
}
```

`DemoL09 bst` inserts 50, 30, 70, 20, 40, 60, 80, 35, 45, 65 into an empty tree, searches, and deletes one node of each kind. A subtree is written `(left key right)`, a leaf as its key and an empty subtree as a dot:

```text
$ java -Xss1m -Xmx2g DemoL09 bst
BST after inserting 50 30 70 20 40 60 80 35 45 65: ((20 30 (35 40 45)) 50 ((. 60 65) 70 80))
in-order: [20, 30, 35, 40, 45, 50, 60, 65, 70, 80]
search 45: true, 4 comparisons (path 50, 30, 40, 45)
search 66: false, 4 comparisons (path 50, 70, 60, 65, then null)
delete 20 (leaf: unlink it): 3 comparisons, in-order [30, 35, 40, 45, 50, 60, 65, 70, 80]
   shape ((. 30 (35 40 45)) 50 ((. 60 65) 70 80))
delete 60 (one child: the child takes its place): 3 comparisons, in-order [30, 35, 40, 45, 50, 65, 70, 80]
   shape ((. 30 (35 40 45)) 50 (65 70 80))
delete 50 (two children: copy the successor 65 here, then delete it from the right subtree): 3 comparisons, in-order [30, 35, 40, 45, 65, 70, 80]
   shape ((. 30 (35 40 45)) 65 (. 70 80))
```

```mermaid
flowchart TD
    n50["50"] --> n30["30"]
    n50 --> n70["70"]
    n30 --> n20["20"]
    n30 --> n40["40"]
    n40 --> n35["35"]
    n40 --> n45["45"]
    n70 --> n60["60"]
    n70 --> n80["80"]
    n60 --> n65["65"]
    classDef path fill:#ffe0b2,stroke:#e65100,color:#111
    classDef plain fill:#e3f2fd,stroke:#1565c0,color:#111
    class n50,n30,n40,n45 path
    class n20,n35,n70,n60,n80,n65 plain
```

**How to read this diagram.** The tree is the one built by `DemoL09 bst`; the orange nodes are the search path for key 45. Read the path top to bottom: at 50 the key is smaller, so go left; at 30 it is larger, so go right; at 40 it is larger, so go right again; 45 is found, after four comparisons. The thing to notice is what the path leaves out: the whole subtree under 70 (six keys) was never touched, because the very first comparison proved that 45 cannot be there. Search for the missing key 66 follows 50, 70, 60, 65 and falls off the tree below 65: the empty position to the right of 65 is exactly where an insertion of 66 would put its leaf.

**Other operations come for free.** The minimum is reached by going left from the root until there is no left child; the maximum goes right. The successor of a key q is the smallest key larger than q: walk down from the root, and whenever the current key is larger than q remember it and go left, otherwise go right. The last remembered key is the answer (the measured output above: 15 comparisons for a tree of height 40). A **range query** for [lo, hi] is an in-order walk that skips subtrees which cannot contain keys of the range: it visits the k answers, plus the nodes on the two root-to-leaf paths that bound the range, that is at most k + 2(h + 1) nodes. The output of §1 shows this: 35 visits for 10 answers, 1,031 for 1,000, always below the bound.

---

## 3. The height decides the cost

Search, insert and delete cost at most h + 1 comparisons, where h is the height. How large is h? It depends on **the order in which the keys arrived**, because the first key inserted becomes the root and every later key follows a path decided by comparisons with earlier ones. Insert 1, 2, 3, …, n in this order: each key is larger than all its predecessors and goes to the right of the last one, so the tree is a **path** of height n − 1, a linked list in disguise. **Predict before you read on.** The keys can also arrive in the alternating order: smallest, largest, second smallest, second largest, and so on. For 2,000 keys, will the height be about 10 (balanced), about 1,000 or about 2,000? Then `DemoL09 heights` measures four insertion orders of 2,000 keys:

```text
$ java -Xss1m -Xmx2g DemoL09 heights
--- insertion order decides the shape (n = 2,000) ---
sorted                 height  1999, average depth   999.50,   1999000 comparisons for the 2000 insertions
reverse sorted         height  1999, average depth   999.50,   1999000 comparisons for the 2000 insertions
alternating low/high   height  1999, average depth   999.50,   1999000 comparisons for the 2000 insertions
random (seed 1)        height    25, average depth    12.56,     25124 comparisons for the 2000 insertions
n(n-1)/2 for n = 2,000: 1999000
--- sorted insertion: total comparisons against n(n-1)/2 ---
n=1000: height 999, comparisons 499500, n(n-1)/2 = 499500
n=5000: height 4999, comparisons 12497500, n(n-1)/2 = 12497500
n=20000: height 19999, comparisons 199990000, n(n-1)/2 = 199990000
```

The alternating order (smallest, largest, second smallest, second largest, …) looks balanced to the eye, but it also gives height n − 1: each new key lies between the last small key and the last large key, which sit on a single path, so it extends that path. Sorted insertion costs 0 + 1 + … + (n − 1) = n(n − 1)/2 comparisons in total, which the output confirms exactly, and the tree gives no advantage at all over a linked list. This matters because **sorted or nearly sorted input is common**: timestamps, auto-increment identifiers and files exported in key order all arrive that way.

**Random order is good.** If the n keys arrive in uniformly random order, the tree is shallow. The repository's one-line justification is "halving", but halving is only the best case; here is the derivation of the *average depth*. The first key becomes the root. It is the i-th smallest with probability 1/n for each i, which leaves i − 1 keys to the left and n − i to the right, and each side is again a random BST. Let I(n) be the expected **internal path length** (the sum of the depths of all n nodes, the root having depth 0). Every non-root node is one level deeper in its subtree than in the whole tree, which adds n − 1:

I(n) = (n − 1) + (1/n) Σᵢ [ I(i − 1) + I(n − i) ] = (n − 1) + (2/n) Σₖ₌₀ⁿ⁻¹ I(k).

This is exactly the recurrence for the expected number of comparisons of randomised quicksort (L07): the root plays the pivot, and building the tree performs the same comparisons. Its solution is I(n) = 2(n + 1)Hₙ − 4n, where Hₙ = 1 + 1/2 + … + 1/n is the harmonic number, so the **average depth of a node is I(n)/n = 2 ln n + 2γ − 4 + o(1) ≈ 1.386 log₂ n − 2.85** (γ = 0.5772 is Euler's constant). We verify it by enumeration and by measurement. For n = 3 the six insertion orders give the balanced shape (depths 0, 1, 1: total 2) twice and a path (total 3) four times, so I(3) = (2 × 2 + 4 × 3)/6 = 8/3, and the formula gives 2 · 4 · (11/6) − 12 = 8/3. For larger n, the program builds 20 trees per size from random permutations (seeds 1 to 20):

```text
      n   mean height  min..max   mean depth   2 ln n   2 ln n+2g-4   exact formula   log2 n
    1000       21.50    18.. 25       11.206   13.816        10.970          10.986     9.97
   10000       30.15    27.. 34       15.565   18.421        15.575          15.577    13.29
  100000       39.15    36.. 42       20.243   23.026        20.180          20.181    16.61
 1000000       49.45    46.. 53       24.742   27.631        24.785          24.785    19.93
```

(The column `2 ln n+2g-4` is 2 ln n + 2γ − 4.) The measured mean depth agrees with the exact formula to within sampling noise at every size: 11.206 against 10.986, 24.742 against 24.785. Two things stand out. The **average** node of a random BST lies only about 24.7 − 19.9 = 4.8 levels below the optimum log₂ n at a million keys, so searches for random keys are cheap. The **height** (the deepest node) is larger: 49.45 on average at n = 10⁶, about 2.5 log₂ n. This lecture does not derive the height of a random BST, and it states no asymptotic constant for it: only what was measured. What matters is that random order is not something a program can rely on. A balanced tree must guarantee a height of O(log n) **whatever the insertion order**.

🔬 **Section Challenge — Depth of random trees**

**Challenge 1 (Compute):** Use I(n) = 2(n + 1)Hₙ − 4n to find the expected total depth for n = 4 and check it against the 24 insertion orders of 1, 2, 3, 4. (Hint: H₄ = 25/12.)

<details><summary>Answer</summary>

I(4) = 2 · 5 · 25/12 − 16 = 250/12 − 16 = 58/12 = 29/6 ≈ 4.833. Enumerating the 24 orders ([`Sheet45Check.java`](../labs/lab5/Sheet45Check.java), which also backs Sheet 4, does this) gives a mean total depth of 4.8333…, which agrees. The 24 orders produce 14 distinct shapes. Eight orders give height 3 (each of the eight shapes of height 3 arises from exactly one order) and 16 give height 2; shapes differ in probability: the four shapes with root 2 or 3 arise from 3 orders each, and the two shapes of height 2 with root 1 or 4 arise from 2 orders each (4 · 3 + 2 · 2 = 16).

</details>

---

## 4. The AVL invariant and the height bound

We want a tree whose height is O(log n) after **every** operation. The oldest answer, due to Adelson-Velsky and Landis (1962), is to forbid the shapes that make a BST degenerate. Call the **balance** of a node x the height of its left subtree minus the height of its right subtree. An **AVL tree** is a BST in which **every node has balance −1, 0 or +1**.

The invariant is local (it looks only at the two children), which makes it easy to check and to repair, and yet it is strong enough to control the height of the whole tree. We prove this. Let N(h) be the **fewest nodes an AVL tree of height h can have**. An AVL tree of height h has a root and two subtrees; one of them has height h − 1 (otherwise the height would be smaller), and the other has height h − 1 or h − 2, by the balance rule. To have as few nodes as possible, choose the smaller allowed height for the second subtree, and make both subtrees as small as possible themselves:

**N(h) = N(h − 1) + N(h − 2) + 1, with N(−1) = 0 and N(0) = 1.**

The recurrence is the Fibonacci recurrence plus one. Adding 1 to both sides, N(h) + 1 = (N(h−1) + 1) + (N(h−2) + 1), so N(h) + 1 follows the Fibonacci numbers: with F(1) = F(2) = 1, we get **N(h) = F(h + 3) − 1** (check: N(0) + 1 = 2 = F(3), N(1) + 1 = 3 = F(4)). The repository states the same fact in [its AVL proof](../../../../02_Data_Structures/01f_Trees_Heaps/04_university_level_addendum_trees_heaps_as.md#avl-height-bound-a3-proof), where the constant in the final inequality was wrong and is corrected as part of this unit. To turn the Fibonacci number into a logarithm we need an elementary lower bound. With φ = (1 + √5)/2 ≈ 1.618, which satisfies φ² = φ + 1, one shows **N(h) ≥ φ^(h+1) − 1** by induction: N(0) = 1 ≥ φ − 1 and N(1) = 2 ≥ φ² − 1, and for h ≥ 2

N(h) = N(h−1) + N(h−2) + 1 ≥ (φ^h − 1) + (φ^(h−1) − 1) + 1 = φ^(h−1)(φ + 1) − 1 = φ^(h+1) − 1.

An AVL tree with n nodes and height h has n ≥ N(h) ≥ φ^(h+1) − 1, hence **h ≤ log_φ(n + 1) − 1 = 1.4404 · log₂(n + 1) − 1** (1/log₂ φ = 1.4404). The sharper form uses F(k) ≈ φᵏ/√5 and gives **h ≤ 1.4405 · log₂(n + 2) − 1.3277**, the form quoted by Knuth with the height counted in nodes (constant −0.3277); in edges it is one less. For large n an AVL tree is at most about **44% higher** than a perfect tree (which has height ⌈log₂(n + 1)⌉ − 1, the lower bound for any binary tree); for small n the ratio can be larger: 7 nodes allow AVL height 3 against 2. Run `DemoL09 avlbound` to check the recurrence and the measured heights:

```text
$ java -Xss1m -Xmx2g DemoL09 avlbound
--- N(h) = fewest nodes in an AVL tree of height h:  N(h) = N(h-1) + N(h-2) + 1,  N(-1) = 0, N(0) = 1 ---
N(h) == F(h+3) - 1 for every h in 0..60: true   (F(1) = F(2) = 1)
  h   N(h)   perfect tree 2^(h+1)-1   built Fibonacci tree: nodes, height, AVL-valid
  0      1            1                      1       0       yes
  1      2            3                      2       1       yes
  2      4            7                      4       2       yes
  3      7           15                      7       3       yes
  4     12           31                     12       4       yes
  5     20           63                     20       5       yes
  6     33          127                     33       6       yes
  7     54          255                     54       7       yes
  8     88          511                     88       8       yes
  9    143          1023                    143       9       yes
 10    232          2047                    232      10       yes
 11    376          4095                    376      11       yes
 12    609          8191                    609      12       yes
```

The program also *builds* the smallest AVL tree of each height by the recurrence, the **Fibonacci tree** T(h) with T(h−1) on the left and T(h−2) on the right, and its AVL validator accepts every one of them with exactly N(h) nodes, so the minimal trees exist and the bound cannot be improved. T(4) is drawn next, with the height of each subtree.

```mermaid
flowchart TD
    k7["7 (height 4)"] --> k4["4 (height 3)"]
    k7 --> k10["10 (height 2)"]
    k4 --> k2["2 (height 2)"]
    k4 --> k5["5 (height 1)"]
    k2 --> k1["1 (height 1)"]
    k2 --> k3["3 (height 0)"]
    k1 --> k0["0 (height 0)"]
    k5 --> k6["6 (height 0)"]
    k10 --> k9["9 (height 1)"]
    k10 --> k11["11 (height 0)"]
    k9 --> k8["8 (height 0)"]
    classDef tall fill:#ffcdd2,stroke:#b71c1c,color:#111
    classDef short fill:#c8e6c9,stroke:#1b5e20,color:#111
    class k4,k2,k1,k0,k3,k5,k6 tall
    class k10,k9,k8,k11 short
```

**How to read this diagram.** This is T(4), the smallest AVL tree of height 4: 12 nodes, the keys 0 to 11 in in-order position. The root 7 has a left subtree of height 3 (red, a copy of T(3) with 7 nodes) and a right subtree of height 2 (green, a copy of T(2) with 4 nodes); 12 = 7 + 4 + 1 is the recurrence. Every node's two subtrees differ in height by exactly one, or are both empty, so the tree is AVL, but it has no spare room: remove any node on the shallow side and the balance condition breaks (§6 does exactly that). The thing to notice is how thin the tree is: a perfect tree of height 4 would have 31 nodes, T(4) has 12.

How do the real trees compare? The next table (same program) builds AVL trees by insertion from four orders and prints their heights against the bound; the last column is the largest height any AVL tree with n nodes can have, computed from N(h):

```text
--- height of real AVL trees against the bound  h <= 1.4405 lg(n+2) - 1.3277 ---
      n     lg(n+1)-1   sorted   reverse  alternating  random  bound   largest h any AVL tree with n nodes can have
    1000       8.97         9        9         11        11   13.03   13
   10000      12.29        13       13         16        15   17.81   17
  100000      15.61        16       16         20        19   22.60   22
 1000000      18.93        19       19         24        23   27.38   27
sorted insertion, every n = 1..200000: bound respected = true, smallest slack 0.3959 at n = 4
Fibonacci trees h = 0..40: smallest slack of the bound 0.0013 at h = 19 (n = 17710)
1 / lg(phi) = 1.4404, log_phi(sqrt 5) = 1.6723
elementary bound h <= log_phi(n + 1) - 1 = 1.4404 lg(n + 1) - 1 checked on Fibonacci trees h = 0..40: true
```

Three observations. First, the sorted insertion that ruined the plain BST (height 999,999 for a million keys, up to n − 1 by §3) now gives height 19, the optimum 18.93 rounded up. Second, the alternating order, the worst of the four, reaches 24 at n = 10⁶, and the theoretical worst case is 27; typical trees stay far from the worst case. Third, the bound is **tight for the Fibonacci trees**: the smallest slack over h = 0 … 40 is 0.0013, so a proof that is not off by more than 0.0013 cannot be improved, and the repository's earlier statement "height ≤ 30 for 10⁶ nodes" is true but 3 higher than necessary; the bound says 27.

🔬 **Section Challenge — The height bound**

**Challenge 2 (Compute):** What is the smallest number of nodes an AVL tree of height 7 can have, and what is the largest height an AVL tree with 100 nodes can have?

<details><summary>Answer</summary>

N(7) = N(6) + N(5) + 1 = 33 + 20 + 1 = 54 (the table above). For 100 nodes: N(8) = 88 ≤ 100 < N(9) = 143, so a tree of height 9 needs at least 143 nodes, and the largest possible height is 8. The bound formula gives 1.4405 · log₂(102) − 1.3277 = 8.28, whose floor is also 8.

</details>

---

## 5. Rotations: restoring balance locally

An insertion or deletion changes the height of one subtree by at most one, so it can only break the balance of the nodes **on the path from the changed position to the root**, and only by making a balance equal to +2 or −2. We repair such a node x. Suppose the left subtree is too tall: balance(x) = +2. Let c be the left child of x. The repair must (a) lower the tall left side, (b) keep the in-order sequence, so the search-tree invariant stays true, and (c) change only O(1) pointers. The tool is a **rotation**:

```text
rotateRight(y):        y                x
                      / \              / \
                     x   C    ==>     A   y        (x = y.left; A, B, C are subtrees)
                    / \                  / \
                   A   B                B   C
```

Both shapes have the in-order sequence A, x, B, y, C, so the rotation keeps the invariant; the node x moves up one level and y moves down one level, A rises one level and C sinks one level, and B changes parent but keeps its level. Three pointers change. `rotateLeft` is the mirror image.

Which rotation helps depends on **where the extra height sits** below c. Let the subtrees below x have the heights shown: the right child of x has height h, and c has height h + 2. Below c, one subtree is the cause of the excess; the other, by the AVL property of c, has height h or h + 1 (§6 shows that after an *insertion* it is exactly h). Two cases:

- **Left-left (LL).** The excess is in the left child of c: c.left has height h + 1, c.right has height h or h + 1. A single `rotateRight(x)` lifts c. The old x becomes c's right child and receives c.right (height h or h + 1) as its left subtree, next to its own right subtree (height h): x gets a height of h + 1 or h + 2, and its balance becomes 0 or +1, within the rule. The new root c has the left subtree A of height h + 1 and the right subtree x of height h + 1 or h + 2: its balance is 0 or −1, also within the rule.
- **Left-right (LR).** The excess is in the right child of c: g = c.right has height h + 1 and c.left has height h. A single `rotateRight(x)` does **not** help here: x would receive g (height h + 1) as its left subtree, so the old x would sit at height h + 2 as the right child of c, against c.left of height h, and the imbalance would only have moved to the other side. The fix is a **double rotation**: first `rotateLeft(c)`, which lifts g above c and turns the shape into LL, then `rotateRight(x)`. The grandchild g becomes the root of the subtree, with c as its left child and x as its right child. The two subtrees of g, B and C, have heights h or h − 1 (at least one of them has h) and go to c and to x: c then has A (height h) and B, x has C and the old right subtree (height h), so both have height h + 1 and differ from their neighbours by at most 1.

The mirror cases, **right-right (RR)** (single `rotateLeft`) and **right-left (RL)** (`rotateRight` at the child, then `rotateLeft`), are symmetric. The decision rule is therefore: *if balance(x) = +2, look at the left child c: if the left subtree of c is at least as tall as its right subtree, rotate right at x; otherwise rotate left at c and then right at x.* The condition "at least as tall" includes equal heights, which cannot occur after an insertion but do occur after a deletion (§6). `DemoL09 rotcases` runs the four cases on the smallest trees and two deeper trees:

```text
$ java -Xss1m -Xmx2g DemoL09 rotcases
left-left: insert [3, 2, 1] -> (1 2 3), 1 single rotation(s), 1 rebalancing step(s)
right-right: insert [1, 2, 3] -> (1 2 3), 1 single rotation(s), 1 rebalancing step(s)
left-right: insert [3, 1, 2] -> (1 2 3), 2 single rotation(s), 1 rebalancing step(s)
right-left: insert [1, 3, 2] -> (1 2 3), 2 single rotation(s), 1 rebalancing step(s)
left-left deeper: insert [50, 30, 70, 20, 40, 10] -> ((10 20 .) 30 (40 50 70)), 1 single rotation(s), 1 rebalancing step(s)
left-right deeper: insert [50, 30, 70, 20, 40, 45] -> ((20 30 .) 40 (45 50 70)), 2 single rotation(s), 1 rebalancing step(s)
```

(The program also prints one detail line after each case that rotated; they repeat the information above.) All four orders of three keys end in the same perfect tree (1 2 3), whichever case produced it, because that is the only AVL tree on three keys. A **rebalancing step** means one single or one double rotation, so a double rotation counts as two single rotations and one step.

```mermaid
flowchart LR
    subgraph LL["Left-left: one rotation"]
        direction TB
        x1["x (balance +2)"] --> c1["c"]
        x1 --> R1["right subtree, height h"]
        c1 --> A1["A, height h+1"]
        c1 --> B1["B, height h or h+1"]
    end
    subgraph LLafter["after rotateRight(x)"]
        direction TB
        c2["c"] --> A2["A, height h+1"]
        c2 --> x2["x"]
        x2 --> B2["B"]
        x2 --> R2["right subtree, height h"]
    end
    subgraph LR["Left-right: two rotations"]
        direction TB
        x3["x (balance +2)"] --> c3["c"]
        x3 --> R3["right subtree, height h"]
        c3 --> A3["A, height h"]
        c3 --> g3["g"]
        g3 --> B3["B, height h or h-1"]
        g3 --> C3["C, height h or h-1"]
    end
    subgraph LRafter["after rotateLeft(c), rotateRight(x)"]
        direction TB
        g4["g"] --> c4["c"]
        g4 --> x4["x"]
        c4 --> A4["A"]
        c4 --> B4["B"]
        x4 --> C4["C"]
        x4 --> R4["right subtree"]
    end
    LL ==> LLafter
    LR ==> LRafter
```

**How to read this diagram.** The top row is the single-rotation case, the bottom row the double-rotation case; the arrow shows the result of the rotations. In the left-left case the tall subtree A sits outside, so rotating x down to the right brings it up one level and balances the two sides at c. In the left-right case the tall material is in the middle, under g, and a single rotation would only hand it to the other side; the double rotation instead lifts g, the grandchild, to the top and splits its two subtrees between c and x. The thing to notice is the heights of B and C: one of them may be one lower than the other, and the balance of c and x after the rotation depends on which, which is why the code recomputes both heights bottom-up.

**The order of the height updates matters.** Every node stores its height, so after a rotation the heights of the two nodes that changed their children must be recomputed. The node that moved *down* is now a child of the node that moved *up*, so the lower node must be updated first: after `rotateRight(y)` compute the height of y, then that of x. Updating x first reads the stale height of y. This is the mistake that Lab 5 contains as a mutant. The complete rebalancing function used by the lab's reference solution is:

```java
static Node rebalance(Node x) {
    fix(x);                                           // x.height = 1 + max(height(left), height(right))
    int balance = height(x.left) - height(x.right);
    if (balance > 1) {
        if (height(x.left.left) < height(x.left.right)) x.left = rotL(x.left);   // left-right case
        return rotR(x);
    }
    if (balance < -1) {
        if (height(x.right.right) < height(x.right.left)) x.right = rotR(x.right);   // right-left case
        return rotL(x);
    }
    return x;
}
```

Insertion and deletion are then the plain BST algorithms of §2 with one change: after the recursive call returns, the function returns `rebalance(x)` instead of `x`, so every node on the path is repaired on the way back up. The cost is O(h) = O(log n) for the walk down, the same for the walk up, and O(1) per rebalancing.

🔬 **Section Challenge — Rotations**

**Challenge 3 (Trace):** Insert 20, 10, 30, 25, 40 into an empty AVL tree, giving the tree (10 20 (25 30 40)). Then insert 27. Which node becomes unbalanced, which case is it, and what is the tree afterwards?

<details><summary>Answer</summary>

The key 27 goes right of 20, left of 30, right of 25. Heights: 25 now has height 1, 30 has height 2, and 20 has left subtree 10 (height 0) and right subtree 30 (height 2): balance −2. The lowest unbalanced node is the root 20; its right child 30 has left subtree (25, height 1) taller than the right subtree (40, height 0), so it is the **right-left** case: rotate right at 30, then left at 20. The result is ((10 20 .) 25 (27 30 40)) with root 25: one rebalancing step, two single rotations (`DemoL09`'s `aIns` run on this sequence prints exactly this tree).

</details>

---

## 6. How many rotations? Insertion needs one step, deletion may need many

An insertion walks down to a leaf and rebalances on the way back up, but how many nodes on that path actually need a rotation? The answer is **at most one rebalancing step per insertion**, and the proof is short.

**Claim.** After inserting a key into an AVL tree, at most one rebalancing step (a single or a double rotation) is needed to make the tree an AVL tree again.

**Proof.** Walk up from the new leaf. As long as the height of the current subtree did not change, the nodes above are unaffected and we can stop. Let x be the first node (going up) whose balance became ±2, and say the left side is too tall. Let c be x's left child. Before the insertion, the subtree of x had a left subtree of height h + 1 and a right subtree of height h or h + 1 (balanced), and now c's height has grown to h + 2, while the right subtree of x was not touched. For the balance to be 2 now, the right subtree of x must have height exactly h, and so the left was h + 1 before: **x's subtree had height h + 2 before the insertion**. Now look at c. The insertion made the height of c grow, and the insertion changed only one of c's two subtrees. If both subtrees of c had the same height after the insertion, the grown one would have been the shorter before, and c's height could not have grown; so c has **balance ±1**, with one subtree of height h + 1 (call it the tall one) and the other of height h. Now the two cases of §5: if the tall one is on the outside (LL), a single rotation gives a root c with subtrees of heights h + 1 and h + 1 (x has the old c.right of height h and its own right subtree of height h, so x has height h + 1), so the new subtree has height h + 2. If the tall one is inside (LR), the double rotation puts g on top with subtrees c and x of height h + 1 each, again height h + 2. **In both cases the repaired subtree has height h + 2, the same as before the insertion.** So the height of the subtree rooted at this position is what it was before the insertion, and no ancestor sees any change: all of them stay balanced. ∎

The measurement (n = 100,000 keys, four insertion orders, same program):

```text
$ java -Xss1m -Xmx2g DemoL09 rotations
--- insertions: rebalancing steps and single rotations (n = 100,000) ---
sorted            99983 steps (1.000 per insertion),   99983 single rotations, most steps in one insertion 1, most single rotations 1
reverse sorted    99983 steps (1.000 per insertion),   99983 single rotations, most steps in one insertion 1, most single rotations 1
alternating       99979 steps (1.000 per insertion),  162462 single rotations, most steps in one insertion 1, most single rotations 2
random            46526 steps (0.465 per insertion),   69622 single rotations, most steps in one insertion 1, most single rotations 2
```

No insertion ever needed more than one step. The proof is also verified exhaustively in the sheet's check program: for all 40,320 insertion orders of the keys 1 … 8, the maximum number of steps in one insertion is 1, and every resulting tree is a valid AVL tree. Sorted input costs one step per insertion on average (all but 17 of the 100,000 insertions trigger a step), random input about 0.47 steps. This is a bounded **amortised and worst-case** cost: the total rebalancing work of n insertions is at most n steps.

**Deletion is different.** The same argument fails because a deletion can *shorten* a subtree. After a rotation that repairs a node, the subtree's height may drop by one compared with before the deletion, so the **parent** may now be out of balance too, and so on up to the root. Also, the child c of the unbalanced node may have balance 0 (equal subtrees), a case that cannot happen after an insertion; then a single rotation is correct, and it leaves the height unchanged (which is why the rule of §5 says "at least as tall"). How bad can it get? Take the smallest AVL tree T(h) from §4 and delete a key in its shallow part: the repair shortens the subtree, so the parent loses its balance, and the same can happen again higher up. The program deletes **every key in turn** from T(h) (a fresh copy each time) and reports the worst:

```text
--- worst single deletion from the smallest AVL tree of height h (Fibonacci tree): try every key ---
  h   nodes   most steps   most single rotations   the key that causes it (in-order rank, 0-based)
  2       4          1                      1                        2
  3       7          1                      1                        2
  4      12          2                      2                       10
  5      20          2                      2                       10
  6      33          3                      3                       31
  7      54          3                      3                       31
  8      88          4                      4                       86
  9     143          4                      4                       86
 10    232          5                      5                      230
 11    376          5                      5                      230
 12    609          6                      6                      607
 13    986          6                      6                      607
 14   1596          7                      7                     1594
 15   2583          7                      7                     1594
 16   4180          8                      8                     4178
 17   6764          8                      8                     4178
```

The worst deletion needs ⌊h/2⌋ rebalancing steps, so **it grows with the height**: for a tree of 6,764 nodes, 8 steps in a single deletion, against at most 1 for any insertion. (This is the measured behaviour for h ≤ 17; the lecture does not prove that the pattern ⌊h/2⌋ continues, only that every step is paid for by an extra level of the tree, hence O(log n) in all cases.) For T(4) it is the key 10 (rank 10, the second largest key; Exercise B4 of Sheet 4 traces it). A deletion costs O(log n) rotations in the worst case; the typical case is mild: deleting all 100,000 keys of the random-order tree in random order needed 26,730 steps in total, 0.267 per deletion, with at most 4 in one deletion. Note that the **comparisons** are O(log n) for both operations anyway; the point is that if rotations are expensive (for instance because other threads hold locks on the nodes, or because a persistent tree must copy every changed node), the difference between "one per insertion" and "Θ(log n) per deletion" matters. The next lecture shows a tree family whose restructuring after an update is O(1) amortised.

---

## 7. Choosing between the structures

Now we can compare the structures on one workload. `DemoL09 mixed` inserts 100,000 keys and measures the average comparisons of a successful search over all keys:

```text
$ java -Xss1m -Xmx2g DemoL09 mixed
--- search cost: average comparisons for a successful search, n = 100,000 ---
AVL tree built from random order      : 15.913 comparisons per search, height 19
AVL tree built from sorted order      : 15.689 comparisons per search, height 16
AVL tree built from alternating order : 16.242 comparisons per search, height 20
plain BST built from random order    : 20.528 comparisons per search, height 40
binary search in a sorted array of 100000 (ceil lg(n+1)) : 17 comparisons at most
```

The AVL tree answers a search in about 16 comparisons whatever the order of insertion, which is below even the **worst case** of binary search in a sorted array (17), and 22% fewer than the random plain BST (20.5), whose height is twice as large. The price is the extra height field in every node and the rebalancing code. Summary of the options for an ordered dictionary of n keys:

| Structure | Search | Insert / delete | Successor, min, range | Worst case guaranteed? |
| --- | --- | --- | --- | --- |
| Hash table (L04–L05) | O(1) expected | O(1) expected | Θ(n) (scan everything) | No (expected) |
| Sorted array | O(log n) | Θ(n) (shift) | O(log n) (+ k for a range) | Yes, but updates are slow |
| Plain BST | O(h) | O(h) | O(h) (+ k) | **No**: h = n − 1 for sorted input |
| AVL tree | ≤ 1.44 log₂ n | O(log n); insertion ≤ 1 rotation step, deletion O(log n) | O(log n) (+ k) | Yes |

Two further remarks. The same invariant carries other balancing rules: the repository's chapter on [advanced trees](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md#the-asymptotic-height-constraint) states that red–black trees allow a taller tree but rotate less, a trade-off that L10 measures instead of asserting. And the AVL tree can store more than keys: if every node also stores the size of its subtree, `rank(key)` (the number of smaller keys) and `select(i)` (the i-th smallest) cost O(log n) as well, because a rotation can recompute the sizes of the two nodes it moves, just as it recomputes heights. This is the trick behind order-statistic trees in the repository's [tree-augmentation section](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md).

---

## 8. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Operations on a tree map get slower and slower as data arrives (n²/2 comparisons for n keys) | Plain BST fed with sorted or nearly sorted keys: the tree is a path | Print the height: it is about n, not about log₂ n | A self-balancing tree (AVL, red–black), or shuffle the input if it is known up front |
| `StackOverflowError` in search, insert or in-order traversal on large inputs | Recursion depth equals the height, and the height is n | The stack trace repeats one frame thousands of times; height check as above | Balance the tree; or write the traversal with an explicit stack |
| Balanced tree loses keys after a delete | Delete case 3 loses a subtree (successor removal returns `null` instead of the successor's right child) | Compare `size` with an in-order count; compare with `TreeMap` on random operations | Re-link the right child of the removed minimum |
| Tree passes small tests but the height drifts | Height of a node updated before the height of its new child after a rotation, or the balance sign inverted for the double-rotation test | Validate stored height against true height, and balance, after every operation (the Lab 5 grader does) | Update the lower node first; test both orientations of every case |
| Rebalancing only at the parent of the new leaf | An imbalance can appear anywhere on the path to the root | Insert 1, 2, …, 15: the height must be 3 | Rebalance every node on the way back up, not just the first |
| Some keys are found by `get` but missing from `ceiling` or the in-order walk | Search-order invariant broken, for instance by a rotation that moves the wrong subtree | Check `left < node < right` with bounds passed down, not just the parent | Write the check once and run it in every test |
| `put` of an existing key changes `size` | The insertion code increments the counter on both paths | Replace a key 1,000 times and look at `size()` | Count only when a new node is created |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A binary search tree has O(log n) operations." | The cost is h + 1 comparisons, and h = n − 1 for sorted input: 2,000 sorted keys cost 1,999,000 comparisons (section 3). |
| "Random insertion order gives a balanced tree." | The average depth is only about 1.4 log₂ n, but the mean height of 20 random trees with a million keys was 49.45, about 2.5 log₂ n (section 3). |
| "An AVL tree has equal subtrees everywhere." | The two heights may differ by 1; the thinnest AVL tree of height 4 has 12 nodes, not 31 (section 4). |
| "One rotation fixes every imbalance." | When the extra height is on the inner side, a single rotation only moves the problem; a double rotation is needed (section 5). |
| "Deleting rebalances as cheaply as inserting." | An insertion needs at most one repair step; one deletion needed 8 steps in a tree of 6,764 nodes (section 6). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Ordered dictionary** | a dictionary that also answers successor, minimum, range and rank queries |
| **Binary search tree (BST)** | a binary tree in which, for every node, the left subtree holds smaller keys and the right subtree larger keys |
| **In-order traversal** | left subtree, node, right subtree; on a BST it lists the keys in increasing order |
| **Successor** | the smallest key larger than a given key |
| **Height** | the number of edges on the longest path down; the empty tree has height −1 |
| **Internal path length** | the sum of the depths of all nodes |
| **Balance of a node** | the height of its left subtree minus the height of its right subtree |
| **AVL tree** | a BST in which every node has balance −1, 0 or +1 |
| **Fibonacci tree** | the thinnest AVL tree of a given height; its left subtree is the thinnest tree one level lower |
| **Rotation** | a re-linking of two nodes that keeps the in-order sequence and moves one subtree up a level |
| **Double rotation** | two rotations for the inner case: first at the child, then at the unbalanced node |
| **Rebalancing step** | one single or one double rotation |

## 9. The lecture on one page

- An **ordered dictionary** adds order queries (successor, minimum, range, rank) to a dictionary. Hashing scatters the order, so a successor query reads all n keys (100,000 in the measurement); a BST answers it in a number of comparisons proportional to its height (15 here).
- A **BST** keeps the invariant "left < node < right", so the in-order traversal is sorted. Search, insert and delete cost at most h + 1 comparisons. Deleting a node with two children copies its **successor** into it and removes the successor, which has no left child.
- The **height decides the cost**: sorted, reverse and alternating insertion give height n − 1 and n(n − 1)/2 comparisons in total (measured exactly). For random order the average depth is 2 ln n + 2γ − 4 (derived from the quicksort recurrence, measured: 24.74 against 24.79 at n = 10⁶), but the height was 2.2 to 2.5 times log₂ n at the four sizes measured, and random order cannot be assumed.
- An **AVL tree** keeps |height(left) − height(right)| ≤ 1 everywhere. The smallest AVL tree of height h has N(h) = F(h + 3) − 1 nodes, so **h ≤ log_φ(n + 1) − 1 ≤ 1.4404 log₂(n + 1) − 1**; the sharper bound is 1.4405 log₂(n + 2) − 1.3277, tight on the Fibonacci trees (slack 0.0013). Measured: 19 for a million sorted keys, 23 to 24 for random and alternating order, 27 as the worst case.
- A node that is out of balance is repaired by a **single rotation** (outer case) or a **double rotation** (inner case), derived from where the extra height sits; the lower node's height must be recomputed first.
- **Insertion needs at most one rebalancing step**, because the repaired subtree regains its old height (proved; checked on all 8! insertion orders). **Deletion may need Θ(log n)**: ⌊h/2⌋ steps measured in the worst case for h ≤ 17.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in parentheses.

1. Insert 40, 20, 60, 10, 30, 50, 70, 25 into an empty plain BST. How many comparisons does a search for 25 use, and what is the height of the tree? (2, 3)
2. Delete 20 from that tree. Which case is it, which key replaces it, and what is the in-order sequence afterwards? (2)
3. Insert 1, 2, 3, 4, 5, 6, 7 into an empty plain BST. Give the height and the total number of comparisons. Then insert them into an empty AVL tree: what is the height, and how many rebalancing steps happen? (3, 5, 6)
4. Why does an insertion need at most one rebalancing step, although it can unbalance every node on its path? (6)
5. Which structure would you choose: (a) lookups by key only, no order queries; (b) keys arriving in increasing order, with successor queries and deletions anywhere; (c) data loaded once, then many range queries? (7)

<details><summary>Answers with reasons</summary>

1. The search for 25 goes 40, 20, 30, 25: 4 comparisons. The tree is `((10 20 (25 30 .)) 40 (50 60 70))`. The longest path is 40, 20, 30, 25, so the height is 3.
2. Node 20 has two children (10 and 30), so it is case 3. The successor is the smallest key of the right subtree: from 30 go left to 25. Copy 25 into the node and delete the leaf 25. The tree is `((10 25 30) 40 (50 60 70))` and the in-order sequence is 10, 25, 30, 40, 50, 60, 70.
3. In the plain BST every key goes to the right of the last one: height 6 and 0 + 1 + … + 6 = 21 = 7 · 6 / 2 comparisons. The AVL tree ends as `((1 2 3) 4 (5 6 7))` with height 2 after 4 rebalancing steps (all single rotations, at the insertions of 3, 5, 6 and 7).
4. Take the first node on the way up whose balance becomes ±2, and let its subtree have height H before the insertion. The insertion made it H + 1, and the single or double rotation brings it back to H (section 6 proves this from the balance of the child). The subtree then has its old height, so no node above it sees a change; the nodes above would have been unbalanced only if nothing had been repaired.
5. (a) A hash table: expected constant time and no order is needed. (b) An AVL tree: a plain BST would become a list on increasing keys, a sorted array would shift Θ(n) elements per deletion, and the hash table cannot find successors. (c) A sorted array is enough: binary search finds the start of a range in O(log n) and the k answers follow; there are no updates, so the Θ(n) insertion does not matter.

</details>

If all five are right, do [Lab 5](../labs/LAB5_Balanced_Search_Trees.md). For more practice on plain trees, [the BST problems chapter](../../../../05_Problem_Solving/09_Trees/05_binary_search_tree_bst_problems.md) has validation, successor and k-th smallest problems.

**Next:** L10 changes the node. A binary node holds one key and reads one pointer; a memory hierarchy moves **blocks**, so a tree with hundreds of keys per node needs a tenth of the block reads. It also removes the Θ(log n) deletion problem seen above, and shows that red–black trees are the binary encoding of the same idea. [L10 (a,b)-trees, B-trees and red–black trees](L10_AB_Trees_B_Trees_And_Red_Black_Trees.md).

## Reading

- algs4 §3.2 *Binary Search Trees* (read before Lab 5).
- ODS Ch 6 *Binary Trees* (read before Sheet 4, Part B).
- Repository material used above: [the rotation and balance discussion](../../../../03_Algorithms/05_Trees/03_tree_traversals.md#why-balance-is-life-or-death--and-the-rotation-that-saves-it), [the AVL height proof](../../../../02_Data_Structures/01f_Trees_Heaps/04_university_level_addendum_trees_heaps_as.md#avl-height-bound-a3-proof) (its constants were corrected with this unit), [the height constraint of balanced trees](../../../../03_Algorithms/07c_Advanced_Trees_Deep.md#the-asymptotic-height-constraint) (the formula was corrected from ⌊log₂(N+1)⌋ to ⌈log₂(N+1)⌉ − 1).

Chapter and section titles were checked against each book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the books'.
