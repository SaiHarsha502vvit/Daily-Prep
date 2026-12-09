> **Navigation**: [← B2-ADS syllabus](../README.md) · Weeks 9–10 · Lectures: [L09 Search trees I](../lectures/L09_Binary_Search_Trees_And_AVL_Trees.md), [L10 Search trees II](../lectures/L10_AB_Trees_B_Trees_And_Red_Black_Trees.md) · Exercises: [Sheet 4](../exercises/SHEET4_Priority_Queues_And_Search_Trees.md) (Part B), [Sheet 5](../exercises/SHEET5_Balanced_Trees_And_Graph_Traversal.md) (Part A)

# Lab 5 — Balanced Search Trees: an AVL Tree Map

| | |
| --- | --- |
| **Goal** | Measure how rotations behave, then implement an AVL tree map with `put`, `get`, `remove`, `min`, `ceiling` and in-order iteration, and keep its invariant (search order, true stored heights, balance, logarithmic height) under random and adversarial operation sequences, with a counted budget of rotations. |
| **Outcomes tested** | B2-ADS outcomes 6 (maintain balanced search trees under insertion and deletion and prove their height bounds), 1 (analysis) and 10 (compare implementations by counted operations) |
| **Time** | about 5 hours |
| **Environment** | Any OS with a JDK 8 or newer (`javac` and `java` on the path) and Python 3.10 or newer. Nothing is downloaded by this lab; if you have no JDK, install one yourself first (the syllabus gives the command for WSL2). All code is Java 8 syntax. No check depends on speed: the budgets are **counts of rotations** and the structure of the tree, and the 120-second timeout per check only stops endless loops. |
| **Files** | Everything is in [`lab5/`](lab5/). Lecture demos: [`DemoL09.java`](lab5/DemoL09.java), [`DemoL10.java`](lab5/DemoL10.java). Provided classes: [`Node.java`](lab5/Node.java) (the tree node), [`Rot.java`](lab5/Rot.java) (counted rotations), [`AvlMap.java`](lab5/AvlMap.java) (the interface you implement) and `Lab5Check.java` (the test harness). **Your file: [`Lab5Student.java`](lab5/Lab5Student.java).** Checker: `check_lab5.py`. Wrong implementations to try the checker on: [`mutants/`](lab5/mutants/). Sheet answers: [`Sheet45Check.java`](lab5/Sheet45Check.java) |
| **Graded by** | `python check_lab5.py Lab5Student.java` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | Windows 11 Home (10.0.26200), Oracle JDK 1.8.0_211 (Git Bash), Python 3.13. Every count below depends only on the Java code and the fixed random seeds, so your numbers must match exactly. |

## Setup

Work on a copy, so that the repository stays clean (from this course's `labs/` folder):

```bash
cp -r lab5 ~/ads-lab5 && cd ~/ads-lab5
javac -version && java -version     # expected: 1.8 or newer
python --version                    # expected: 3.10 or newer (use python3 on Linux or macOS)
javac DemoL09.java                  # compiles the lecture demo; no output means success
```

## Step 1 — The four rotation cases (predict, then run)

**Predict first.** Insert the keys 3, 2, 1, then 1, 2, 3, then 3, 1, 2, then 1, 3, 2 into empty AVL trees. Which of the four orders needs a double rotation, and how many *single* rotations does the double rotation consist of? Write down the final tree of each. Then run:

```bash
java DemoL09 rotcases
```

**Expected output:**

```text
left-left: insert [3, 2, 1] -> (1 2 3), 1 single rotation(s), 1 rebalancing step(s)
right-right: insert [1, 2, 3] -> (1 2 3), 1 single rotation(s), 1 rebalancing step(s)
left-right: insert [3, 1, 2] -> (1 2 3), 2 single rotation(s), 1 rebalancing step(s)
right-left: insert [1, 3, 2] -> (1 2 3), 2 single rotation(s), 1 rebalancing step(s)
left-left deeper: insert [50, 30, 70, 20, 40, 10] -> ((10 20 .) 30 (40 50 70)), 1 single rotation(s), 1 rebalancing step(s)
left-right deeper: insert [50, 30, 70, 20, 40, 45] -> ((20 30 .) 40 (45 50 70)), 2 single rotation(s), 1 rebalancing step(s)
```

**Check.** All four orders of three keys end in the same tree, because only one AVL tree on three keys exists. In your notes, draw the tree of `[50, 30, 70, 20, 40, 45]` before and after the insertion of 45, mark the lowest unbalanced node, and name the case (L09 §5).

## Step 2 — Heights of real AVL trees

```bash
java DemoL09 avlbound
```

The last lines of the output (the full output also lists N(h) for h = 0 … 12):

```text
--- height of real AVL trees against the bound  h <= 1.4405 lg(n+2) - 1.3277 ---
      n     lg(n+1)-1   sorted   reverse  alternating  random  bound   largest h any AVL tree with n nodes can have
    1000       8.97         9        9         11        11   13.03   13
   10000      12.29        13       13         16        15   17.81   17
  100000      15.61        16       16         20        19   22.60   22
 1000000      18.93        19       19         24        23   27.38   27
sorted insertion, every n = 1..200000: bound respected = true, smallest slack 0.3959 at n = 4
```

**Check.** (a) Sorted insertion into a plain BST gives height n − 1. What does the table say for the AVL tree with n = 1,000,000? (b) The column "largest h any AVL tree with n nodes can have" is 27 for n = 10⁶; the measured heights are 19 to 24. Which insertion order comes closest to the worst case, and why does the Fibonacci tree of L09 §4 never arise from sorted insertion? (c) With height in edges the bound is 1.4405 · log₂(n + 2) − 1.3277. The grader uses it, so a tree that is a few levels too tall is rejected even when every balance factor looks fine.

## Step 3 — How many rotations?

```bash
java DemoL09 rotations
```

**Expected output (first part):**

```text
--- insertions: rebalancing steps and single rotations (n = 100,000) ---
sorted            99983 steps (1.000 per insertion),   99983 single rotations, most steps in one insertion 1, most single rotations 1
reverse sorted    99983 steps (1.000 per insertion),   99983 single rotations, most steps in one insertion 1, most single rotations 1
alternating       99979 steps (1.000 per insertion),  162462 single rotations, most steps in one insertion 1, most single rotations 2
random            46526 steps (0.465 per insertion),   69622 single rotations, most steps in one insertion 1, most single rotations 2
```

and then the deletion measurements:

```text
--- deletions of all keys in random order from the random-order tree (n = 100,000) ---
26730 steps (0.267 per deletion), 37424 single rotations, most steps in one deletion 4, tree empty: true
--- worst single deletion from the smallest AVL tree of height h (Fibonacci tree): try every key ---
```

**Check.** No insertion needed more than one rebalancing step: that is the claim of L09 §6, and the grader enforces it as **at most 2 single rotations per insertion of a new key** (a double rotation is two). Insertion of a key that is already present must not rotate at all. Deletion has no such bound; the grader only measures it.

## Step 4 — The provided classes and the rules

Open [`Node.java`](lab5/Node.java), [`Rot.java`](lab5/Rot.java) and [`AvlMap.java`](lab5/AvlMap.java).

- A **`Node`** has public `key`, `value`, `height`, `left`, `right`. The height is in **edges**: a new node is a leaf with height 0, and a missing child counts as −1. The grader walks the tree through these fields, so your tree must really be made of `Node` objects and `height` must be true after every operation.
- **`Rot.rotateLeft(x)`** and **`Rot.rotateRight(y)`** re-link two nodes, return the new root of the rotated subtree and increase `Rot.count`. They do **not** update heights: you do, and the order matters (L09 §5: the node that moved down is now the child of the node that moved up, so repair it first).
- **`AvlMap`** is the interface your class `Lab5Student` implements: `put`, `get` (null if absent), `remove` (true if it was present), `size`, `min` (null if empty), `ceiling(key)` (smallest key ≥ the argument, or null), `keys()` (all keys in increasing order) and `root()` (for the grader's inspection).

Rules, checked by the grader: rotate only through `Rot` (the source must call both methods); no `java.util.TreeMap`, `TreeSet` or other library tree; no threads and no reflection. The tree depth is logarithmic, so recursion along one root-to-leaf path is fine; the grader runs Java with a 1 MB stack, so a tree that is not balanced overflows it.

## Step 5 — The graded task

Implement the methods of [`Lab5Student.java`](lab5/Lab5Student.java); the comments in the file are the specification. Run the checker on the starter first; every task must fail:

```bash
python check_lab5.py Lab5Student.java
```

```text
[FAIL] Rules: rotate only through Rot, no library trees, threads or reflection: found no calls of Rot.rotateLeft and Rot.rotateRight
[FAIL] Task 1 shapes: four rotation cases, empty map, replace, removal kinds: put is not written yet
[FAIL] Task 2 random: 300 random sequences vs TreeMap, structure after every operation: remove is not written yet
[FAIL] Task 3 adversarial: ascending, descending, alternating, organ pipe; insert then remove: put is not written yet
[FAIL] Task 4 removals: random-order removal with structure check, sliding window: put is not written yet
[FAIL] Task 5 rotations: ascending 2^k-1 keys give perfect trees, replacement never rotates: put is not written yet
[FAIL] Task 6 large: 1,000,000 keys, height bound, keys(), remove half, ceiling: put is not written yet
RESULT: SOME FAILED
```

When your code is finished, the same command must print:

```text
[PASS] Rules: rotate only through Rot, no library trees, threads or reflection: ok
[PASS] Task 1 shapes: four rotation cases, empty map, replace, removal kinds: the four rotation cases give the expected roots, heights and rotation counts; empty map, replace, three kinds of removal
[PASS] Task 2 random: 300 random sequences vs TreeMap, structure after every operation: 300 random sequences of 150 operations (put, remove, get, min, ceiling) checked against TreeMap and structurally after every operation; most rotations in one insertion 2
[PASS] Task 3 adversarial: ascending, descending, alternating, organ pipe; insert then remove: four adversarial orders of 50,000 keys inserted and then removed in the same order, structure checked every 1,000 operations; ascending: height 15, 49984 rotations; descending: height 15, 49984 rotations; alternating low/high: height 18, 81217 rotations; organ pipe: height 15, 24999 rotations
[PASS] Task 4 removals: random-order removal with structure check, sliding window: 3,000 keys removed one by one in random order with the full structure check after each removal (most single rotations in one removal 5), then a sliding window of 50 keys over 4,000 insertions
[PASS] Task 5 rotations: ascending 2^k-1 keys give perfect trees, replacement never rotates: ascending insertion of 2^k - 1 keys (k = 1..16) gives the perfect tree; n = 65,535 ascending keys gave a perfect tree of height 15 with 65519 single rotations; 19,000 replacements without rotation
[PASS] Task 6 large: 1,000,000 keys, height bound, keys(), remove half, ceiling: n = 1,000,000: random order height 23, ascending order height 19 (bound 27.38); keys(), get, remove half, ceiling checked
RESULT: ALL PASS
```

The counts in these lines (rotations, heights) are those of the reference solution below; yours must match for the ascending and descending orders, because the rotation sequence of AVL insertion is determined by the algorithm, but they may differ if you rebalance in a different, equally valid way after a deletion.

## How the grader decides what is correct

Answers are compared with `java.util.TreeMap` (the reference, used only by the grader), and the tree itself is inspected through `Node`. After every operation on small trees, and after every batch of 1,000 operations on large ones, the harness checks:

- **search order**: every key lies strictly between the bounds given by its ancestors (not just between its parent and children: a rotation that moves the wrong subtree breaks this only at a distance);
- **stored heights**: `node.height` equals 1 + max of the children's true heights, recomputed bottom-up, so a consistent lie is caught;
- **balance**: the true heights of the two subtrees differ by at most 1 everywhere;
- **node count**: the number of nodes equals `size()` and the number of keys that `TreeMap` holds (a delete that loses a subtree fails here);
- **height bound**: root height ≤ 1.4405 · log₂(n + 2) − 1.3277 (and a depth guard of 64 levels, so that a degenerate tree fails with a message instead of overflowing the stack);
- **rotation budget**: at most 2 single rotations when a new key is inserted, 0 when an existing key is replaced.

The six checks cover: the four rotation cases and the removal kinds on tiny trees; 300 random sequences of 150 operations on small key ranges (many duplicates, removals of absent keys); four adversarial orders (ascending, descending, alternating low/high, "organ pipe") of 50,000 keys, inserted and removed; 3,000 removals in random order with the structure checked after each one, followed by a sliding window; ascending insertion of 2^k − 1 keys for k = 1 … 16, which must give the **perfect** tree each time (a strong test of the rebalancing, because any missed rotation leaves a taller tree); and a million keys in random and ascending order with `keys()`, removal of half and `ceiling`.

## How the grader was tested

The checker counts only if it rejects wrong code. It was run on the empty starter (every task fails, output above), on the reference solution below (all pass, output above), and on eight plausible mistakes kept in [`mutants/`](lab5/mutants/):

| Mutant | The mistake | Result (first failing line) |
| --- | --- | --- |
| `w1_height_order.java` | After a rotation, the height of the node that moved up is repaired before that of the node that moved down | FAIL: Task 1 shapes: left-left case: stored heights must be 1, 0, 0 |
| `w2_no_double_rotation.java` | The left-right and right-left cases are handled with a single rotation | FAIL: Task 1 shapes: left-right case [3, 1, 2]: expected 2 at the root with children 1 and 3 |
| `w3_delete_loses_subtree.java` | `removeMin` returns `null` and so drops the right subtree of the minimum | FAIL: Task 2 random: random sequence #0, step 18: the tree holds 9 nodes but 10 keys were stored |
| `w4_balance_sign.java` | The test for the double-rotation case on the left side is reversed | FAIL: Task 1 shapes: NullPointerException: null at Rot.rotateLeft(Rot.java:33) |
| `w5_rebalance_parent_only.java` | After an insertion only the lowest ancestors are rebalanced; the others only update their height | FAIL: Task 5 rotations: ascending keys 0..14: the tree must be perfect with height 3, got height 4 |
| `w6_remove_no_rebalance.java` | `remove` repairs heights but never rotates | FAIL: Task 2 random: random sequence #0, step 59: node 5 is out of balance: left height 2, right height 0 |
| `w7_ceiling_strict.java` | `ceiling` returns the next larger key even when the key itself is present | FAIL: Task 2 random: ceiling(4) = 5, expected 4 |
| `w8_size_on_replace.java` | Replacing the value of an existing key increments `size` | FAIL: Task 1 shapes: put of an existing key must replace the value and keep size 7 |

Each mutant fails at least one check and passes the others it should: for example `w3` passes every insertion-only check, and `w7` passes every structural check (only the comparison with `TreeMap` exposes it). Try them yourself: `python check_lab5.py mutants/w5_rebalance_parent_only.java`. The reference solution was extracted from this page and run through the checker, with the result shown above.

## Reference solution

Read this only after your own attempt passes or after you have spent the lab time on it.

<details><summary>Reference solution and why it is correct</summary>

```java
/** Lab 5 reference solution: an AVL tree map. */
public class Lab5Student implements AvlMap {
    private Node root;
    private int size;
    private boolean removed;   // set by remove(Node, int) when a node was really unlinked
    private int[] out;         // output array and write position of keys()
    private int pos;

    // ---- height bookkeeping and rebalancing -------------------------------------------------------

    private static int h(Node x) { return x == null ? -1 : x.height; }

    private static void fix(Node x) { x.height = 1 + Math.max(h(x.left), h(x.right)); }

    /** Rotation plus height repair. The node that moved DOWN is a child of the one that moved UP,
     *  so it must be repaired first. */
    private static Node rotR(Node y) { Node x = Rot.rotateRight(y); fix(y); fix(x); return x; }

    private static Node rotL(Node x) { Node y = Rot.rotateLeft(x); fix(x); fix(y); return y; }

    /** Restores the AVL invariant at x, given that both subtrees are AVL trees whose heights differ by at most 2. */
    private static Node rebalance(Node x) {
        fix(x);
        int balance = h(x.left) - h(x.right);
        if (balance > 1) {                                   // left side too tall
            if (h(x.left.left) < h(x.left.right)) x.left = rotL(x.left);   // left-right case: straighten first
            return rotR(x);
        }
        if (balance < -1) {                                  // right side too tall
            if (h(x.right.right) < h(x.right.left)) x.right = rotR(x.right);   // right-left case
            return rotL(x);
        }
        return x;
    }

    // ---- operations -------------------------------------------------------------------------------

    public void put(int key, int value) { root = put(root, key, value); }

    private Node put(Node x, int key, int value) {
        if (x == null) { size++; return new Node(key, value); }
        if (key < x.key) x.left = put(x.left, key, value);
        else if (key > x.key) x.right = put(x.right, key, value);
        else { x.value = value; return x; }                  // existing key: nothing above can change
        return rebalance(x);
    }

    public Integer get(int key) {
        Node x = root;
        while (x != null) {
            if (key < x.key) x = x.left; else if (key > x.key) x = x.right; else return x.value;
        }
        return null;
    }

    public boolean remove(int key) {
        removed = false;
        root = remove(root, key);
        if (removed) size--;
        return removed;
    }

    private Node remove(Node x, int key) {
        if (x == null) return null;
        if (key < x.key) x.left = remove(x.left, key);
        else if (key > x.key) x.right = remove(x.right, key);
        else {
            removed = true;
            if (x.left == null) return x.right;              // zero or one child: the child takes its place
            if (x.right == null) return x.left;
            Node m = x.right;                                // two children: copy the successor, delete it below
            while (m.left != null) m = m.left;
            x.key = m.key; x.value = m.value;
            x.right = removeMin(x.right);
        }
        return rebalance(x);
    }

    private Node removeMin(Node x) {
        if (x.left == null) return x.right;
        x.left = removeMin(x.left);
        return rebalance(x);
    }

    public int size() { return size; }

    public Integer min() {
        if (root == null) return null;
        Node x = root;
        while (x.left != null) x = x.left;
        return x.key;
    }

    public Integer ceiling(int key) {
        Node x = root;
        Integer best = null;
        while (x != null) {
            if (key == x.key) return x.key;
            if (key < x.key) { best = x.key; x = x.left; } else x = x.right;
        }
        return best;
    }

    public int[] keys() {
        out = new int[size];
        pos = 0;
        inorder(root);
        return out;
    }

    private void inorder(Node x) {                           // recursion depth = tree height, never n
        if (x == null) return;
        inorder(x.left);
        out[pos++] = x.key;
        inorder(x.right);
    }

    public Node root() { return root; }
}
```

**Why it is correct.**

- *Heights.* `fix` recomputes a node's height from its children. `rotR` and `rotL` call the counted rotation and then repair the node that moved **down** first and the one that moved **up** second, because the second reads the first's new height.
- *Rebalancing.* `rebalance` first repairs the height of x, reads the balance, and then applies the case analysis of L09 §5: if the left side is too tall, a single right rotation, preceded by a left rotation of the left child when that child's right subtree is strictly taller (the inner case; equal heights, which only a deletion can produce, take the single rotation). It is called on every node on the way back up from both `put` and `remove`, so the invariant holds again at every ancestor.
- *Insertion.* A new key creates one leaf (`size++`); an existing key only replaces the value and returns before `rebalance`, so it never rotates. By the proof of L09 §6 a new key needs at most one step, so at most two single rotations.
- *Deletion.* The three cases of L09 §2: a missing child is replaced by the other child, and with two children the successor's key and value are copied into x and the successor, which has no left child, is removed from the right subtree by `removeMin`, whose result is the successor's right child.
- *`ceiling`* walks down once and remembers the last key that was larger than the argument; an equal key ends the search. *`keys`* fills a preallocated array by in-order recursion whose depth is the tree height (at most 27 for a million keys), so no recursion happens per key.

</details>

## Questions to answer in your lab notes

1. In the grader's ascending test, 65,535 keys gave 65,519 single rotations. Which simple formula in n and the number of bits of n describes this (compare the output of Step 3 for n = 100,000: 99,983)? Check it on three more values of n by running your own code, and say what it means for the cost of a sorted bulk load.
2. The reference rebalances every node on the way back up, even where the height did not change. Change a copy so that it stops as soon as a node's height is unchanged after the recursive call. Which operation does that make cheaper, and is the result still correct for deletion? Use the grader to find out.
3. `remove` with two children copies the successor. Change a copy to copy the **predecessor** instead (the maximum of the left subtree). Does anything in the grader notice? Does the shape of the tree after a long sequence of deletions change, and in which direction?
4. Replace `height` by a stored **balance factor** (−1, 0, +1) per node. What must the rotations update then, and why is the height-based version easier to make correct?

## Clean-up

```bash
cd ~ && rm -rf ~/ads-lab5
```
