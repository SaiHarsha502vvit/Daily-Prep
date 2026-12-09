> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 8 · Lecture: [L08 Priority queues](../lectures/L08_Priority_Queues_Binary_Heaps_And_Decrease_Key.md) · Exercises: [Sheet 4](../exercises/SHEET4_Priority_Queues_And_Search_Trees.md) (Part A)

# Lab 4 — Priority Queues: an Indexed Binary Heap with Decrease-Key

| | |
| --- | --- |
| **Goal** | Trace sift-up and sift-down by hand and by program, predict how many comparisons bottom-up construction saves, then implement an indexed binary min-heap (insert, extract-min, decrease-key, bottom-up heapify) that stays within counted comparison budgets and keeps its position map consistent. |
| **Outcomes tested** | B2-ADS outcomes 5 (implement a binary heap with decrease-key) and 10 (compare implementations by counted operations), and outcome 1 (the bounds are checked per operation) |
| **Time** | about 5 hours |
| **Environment** | Any OS with a JDK 8 or newer (`javac` and `java` on the path) and Python 3.10 or newer. Nothing is downloaded by this lab; if you have no JDK, install one yourself first (the syllabus gives the command for WSL2). All code is Java 8 syntax. No check depends on speed: the budgets are **counts of priority comparisons**, and the 90-second timeout per check only stops endless loops. |
| **Files** | Everything is in [`lab4/`](lab4/). Lecture demo: [`DemoL08.java`](lab4/DemoL08.java). Provided classes: [`PrioCounter.java`](lab4/PrioCounter.java) (the comparison counter) and `Lab4Check.java` (the test harness). **Your file: [`IndexedMinHeap.java`](lab4/IndexedMinHeap.java).** Checker: `check_lab4.py`. Wrong implementations to try the checker on: [`mutants/`](lab4/mutants/). Sheet 4 answers: [`sheet4a_check.py`](lab4/sheet4a_check.py) |
| **Graded by** | `python check_lab4.py IndexedMinHeap.java` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | Windows 11 Home (10.0.26200), Oracle JDK 1.8.0_211 (Git Bash), Python 3.13. Every count below depends only on the Java code and fixed random seeds, so your numbers must match exactly. |

## Setup

Work on a copy, so that the repository stays clean (from this course's `labs/` folder):

```bash
cp -r lab4 ~/ads-lab4 && cd ~/ads-lab4
javac -version && java -version     # expected: 1.8 or newer
python --version                    # expected: 3.10 or newer (use python3 on Linux or macOS)
javac DemoL08.java                  # compiles the lecture demo; no output means success
```

## Step 1 — Trace the heap by hand and by program

```bash
java DemoL08 trace
```

**Expected output:**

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

**Check.** Redo the insertion of 10 and the first extract-min on paper (L08 §4) and confirm the comparison counts 2 and 4. Then answer: why does the last extract-min cost only 2 comparisons? (The heap `[50, 70, 60, 80, 90]` has 5 elements. Moving 90 to the root gives `[90, 70, 60, 80]`; one comparison picks 60 as the smaller child, one shows 60 < 90 and swaps, and position 2 has no children, so the sift stops.)

## Step 2 — Predict, then run: building a heap

**Predict first.** `DemoL08 heapify` builds heaps of 10⁶ priorities in three ways: bottom-up heapify, and 10⁶ inserts, on random, increasing and decreasing input. Write down for each of the six cases whether you expect fewer than n, between n and 2n, or more than 2n comparisons. Then run it:

```bash
java DemoL08 heapify
```

**Expected output:**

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

**Check.** (a) The heapify counts for the decreasing arrays equal 2n − 2k exactly: confirm k = 4 by hand (15 elements, 22 comparisons). (b) Which of the six cases beat your prediction? (c) The grader's heapify test uses decreasing input as well as random: which of the two would catch a heapify written as n inserts, and why? (Only the decreasing input pushes n inserts above 2n for sure; on random input they cost 2.28n.)

## Step 3 — Where decrease-key gets its position, and what the library does instead

```bash
java DemoL08 pitfalls
```

**Expected output:**

```text
$ java DemoL08 pitfalls
PriorityQueue.remove(Object) on a queue of 100,000: 53,620 equals() calls per removal on average (n/2 = 50,000)
priorities 5 3 8 1 9 2 7, the 9 edited to 0 inside the queue; polled in the order: 1 2 3 0 5 7 8 
12 items of equal priority inserted as 0..11 come out as: 0 11 10 9 8 7 6 5 4 3 2 1 
```

**Check.** Which line shows that `PriorityQueue` has no cheap decrease-key? Which line shows that editing an element inside the queue silently breaks it? Why must your `swap` update `pos` for **both** items it moves?

## Step 4 — The counter and the budgets

Open [`PrioCounter.java`](lab4/PrioCounter.java). Every comparison between two priorities in your heap must be written `PrioCounter.less(a, b)`: it returns `a < b` and counts one comparison. The grader sets a limit before each call and `less` throws when the limit is passed.

| Method | Comparisons allowed | Why that is enough (L08) |
| --- | --- | --- |
| `insert` | ⌊log₂ s⌋, s = size after the insert | one comparison per level of sift-up |
| `extractMin` | 2 · ⌊log₂ s⌋, s = size before the call | two comparisons per level of sift-down |
| `decreaseKey` | ⌊log₂ s⌋, s = current size | one comparison per level of sift-up |
| `heapify` | 2n in total | the sum of L08 §5: at most 2n − 2k |

Only comparisons **between priorities** count; comparing positions or array indices is free. A sift-down that compares each child with the sinking element separately uses up to three comparisons per level and exceeds the budget even though its answers are right.

## Step 5 — The graded task

Implement four methods in [`IndexedMinHeap.java`](lab4/IndexedMinHeap.java). The fields, constructor and accessors are given; the comments are the specification:

1. **`insert(int key, long priority)`**: add the key at the end, sift up. Throws `IllegalArgumentException` if the key is out of range or already present.
2. **`int extractMin()`**: remove and return the key with the smallest priority (last element to the root, sift down). Throws `NoSuchElementException` if empty. The returned key must no longer be `contains`.
3. **`decreaseKey(int key, long priority)`**: lower the priority of a key in the heap and sift up from `pos[key]`. Throws `IllegalArgumentException` if the key is absent or the new priority is larger (equal is allowed).
4. **`static IndexedMinHeap heapify(long[] p)`**: keys 0 … p.length − 1 with priorities p[i], built bottom-up.

Rules, checked by the grader: compare priorities only through `PrioCounter.less`; no `PriorityQueue`, `Arrays.sort`, `Collections.sort`, `TreeMap`, `TreeSet`; no threads and no reflection. The grader also checks that your counter is really used: sorting 2,000 keys through your heap must use at least log₂(2000!) = 19,053 counted comparisons, the lower bound of L06 for any comparison sort.

Run the checker on the starter first; every task must fail:

```bash
python check_lab4.py IndexedMinHeap.java
```

```text
[PASS] Rules: comparisons through PrioCounter, no library queues or sorts, no threads, no reflection: ok
[FAIL] Task 1-3 basics: hand-made scenario, misuse rejected, re-insertion: Task 2 (extractMin) is not written yet
[FAIL] Task 1-3 correctness: 300 random runs against a plain-array model, structure checked after every operation: Task 1 (insert) is not written yet
[FAIL] Task 1 insert: n=100,000, each insert at most floor(log2 size) comparisons: Task 1 (insert) is not written yet
[FAIL] Task 2 extractMin: n=100,000 in sorted order, each at most 2*floor(log2 size) comparisons: Task 1 (insert) is not written yet
[FAIL] Task 3 decreaseKey: 200,000 decreases, each at most floor(log2 size) comparisons: Task 1 (insert) is not written yet
[FAIL] Task 4 heapify: n=100,000 random, increasing, decreasing, at most 2n comparisons: Task 4 (heapify) is not written yet
RESULT: SOME FAILED
```

When your code is finished, the same command must print:

```text
[PASS] Rules: comparisons through PrioCounter, no library queues or sorts, no threads, no reflection: ok
[PASS] Task 1-3 basics: hand-made scenario, misuse rejected, re-insertion: 5 inserts, extractions in priority order, decreaseKey, five kinds of misuse rejected, re-insertion, capacity 1
[PASS] Task 1-3 correctness: 300 random runs against a plain-array model, structure checked after every operation: 300 random runs, 86916 operations, every one compared with a plain-array model and followed by a full structure check
[PASS] Task 1 insert: n=100,000, each insert at most floor(log2 size) comparisons: n=100000: every insert within floor(log2 size) comparisons; totals random 227,968, increasing 99,999, decreasing 1,468,946
[PASS] Task 2 extractMin: n=100,000 in sorted order, each at most 2*floor(log2 size) comparisons: n=100000: all extractions in sorted order, each within 2*floor(log2 size) comparisons (largest used 32, total 2,831,810); counter plausible (38,444 >= log2(2000!) = 19053)
[PASS] Task 3 decreaseKey: 200,000 decreases, each at most floor(log2 size) comparisons: n=50000, 200,000 decreases (every fourth to a new minimum): each within floor(log2 size) comparisons (largest used 15, total 881,502); extraction order matches sorting the final priorities
[PASS] Task 4 heapify: n=100,000 random, increasing, decreasing, at most 2n comparisons: n=100000: comparisons within 2n = 200,000 (random 188,130, increasing 99,999, decreasing 199,978); structure and extraction order correct
RESULT: ALL PASS
```

The counts in the detail text are those of the reference solution. Yours may differ slightly (for example, a different but valid tie-breaking in sift-down changes the totals), but never above the per-operation limits.

## How the grader decides what is correct

- **Against a model.** The 300 random runs apply random inserts, extractions and decreases to your heap and to a plain-array model (priorities drawn from 0 … 29 so that ties occur). After every operation the harness compares `size()`, `contains(k)` and `priorityOf(k)` for every key, and checks that `extractMin` returned a present key whose priority equals the model's minimum.
- **Structure, read through the accessors.** `heapArray()` must hold each present key exactly once, `contains` must agree with it, and every position must hold a priority no smaller than its parent's, with the parent of position i at (i − 1) / 2. This catches a stale position map and a wrong child formula directly.
- **Against sorting.** On the large inputs the priorities that `extractMin` returns must equal the sorted list of the priorities that went in (or of the final priorities after the decreases).
- **Budgets.** Each single operation runs under its own limit (table above). The decrease test makes every fourth decrease a new global minimum, so some of them must climb the whole height.
- **What the grader does not check.** It cannot see *how* `decreaseKey` finds the position, so an implementation that scans the array instead of using `pos` makes no extra priority comparisons and passes; that is Question 3 below. Speed is never measured.

## How the grader was tested

The checker counts only if it rejects wrong code. It was run on the empty starter (every task fails, output above), on the reference solution below (all pass, output above), and on nine plausible mistakes kept in [`mutants/`](lab4/mutants/). The table gives the first failing line of each:

| Mutant | The mistake | First failing check (exact line from the grader) |
| --- | --- | --- |
| `w1_swap_forgets_positions.java` | The swap exchanges the keys but not their positions in pos[]. | `[FAIL] Task 1-3 correctness: 300 random runs against a plain-array model, structure checked after every operation: run 0 (capacity 8), step 27: key 7 is in the heap array but contains(7) is false` |
| `w2_decrease_sifts_down.java` | decreaseKey sifts down instead of up. | `[FAIL] Task 1-3 basics: hand-made scenario, misuse rejected, re-insertion: after decreaseKey(4, 5): heap order violated: position 0 (key 1, priority 10) is larger than its child at position 2 (key 4, priority 5)` |
| `w3_heapify_by_inserts.java` | heapify is n repeated inserts (top-down): correct, but Theta(n log n) in the worst case. | `[FAIL] Task 4 heapify: n=100,000 random, increasing, decreasing, at most 2n comparisons: heapify of 100000 random priorities (limit 2n = 200000) made more than 200000 comparisons` |
| `w4_children_2i_and_2i_plus_1.java` | 0-based array with the 1-based formulas: children 2i and 2i+1, parent i/2. | `[FAIL] Task 1-3 correctness: 300 random runs against a plain-array model, structure checked after every operation: run 0 (capacity 8), step 48: heap order violated: position 2 (key 7, priority 22) is larger than its child at position 6 (key 6, priority 18)` |
| `w5_extract_does_not_shrink.java` | extractMin forgets to decrement the size. | `[FAIL] Task 1-3 basics: hand-made scenario, misuse rejected, re-insertion: size after extraction 1 is 5, expected 4` |
| `w6_siftdown_always_left.java` | sift-down follows the left child without comparing it with the right sibling. | `[FAIL] Task 1-3 basics: hand-made scenario, misuse rejected, re-insertion: after extraction 1: heap order violated: position 0 (key 0, priority 20) is larger than its child at position 2 (key 1, priority 10)` |
| `w7_heapify_skips_last_parent.java` | heapify starts one non-leaf too early (off by one). | `[FAIL] Task 4 heapify: n=100,000 random, increasing, decreasing, at most 2n comparisons: heapify of 2 priorities: heap order violated: position 0 (key 0, priority 2) is larger than its child at position 1 (key 1, priority 1)` |
| `w8_decrease_without_sift.java` | decreaseKey changes the priority but never restores heap order. | `[FAIL] Task 1-3 basics: hand-made scenario, misuse rejected, re-insertion: after decreaseKey(4, 5): heap order violated: position 0 (key 1, priority 10) is larger than its child at position 2 (key 4, priority 5)` |
| `w9_three_comparisons_per_level.java` | Correct, but sift-down compares each child with the key separately: up to 3 comparisons per level. | `[FAIL] Task 2 extractMin: n=100,000 in sorted order, each at most 2*floor(log2 size) comparisons: extractMin (size before = 100000, limit 2*floor(log2 size) = 32) made more than 32 comparisons` |

Each mutant fails at least one check and passes the others it should: `w1` passes the hand-made scenario (the stale map only matters after several swaps), `w3` and `w9` pass every correctness check and are caught only by the budgets, `w7` passes everything except heapify on tiny sizes. Try them yourself: `python check_lab4.py mutants/w3_heapify_by_inserts.java`.

## Reference solution

Read this only after your own attempt passes or after you have spent the lab time on it.

<details><summary>Reference solution and why it is correct</summary>

```java
import java.util.NoSuchElementException;

/** Lab 4 reference solution. */
public class IndexedMinHeap {
    private final long[] prio;
    private final int[] heap;
    private final int[] pos;
    private int n;

    public IndexedMinHeap(int capacity) {
        prio = new long[capacity];
        heap = new int[capacity];
        pos = new int[capacity];
        java.util.Arrays.fill(pos, -1);
    }

    public int size() { return n; }

    public boolean contains(int key) { return key >= 0 && key < pos.length && pos[key] >= 0; }

    public long priorityOf(int key) {
        if (!contains(key)) throw new IllegalArgumentException("key " + key + " is not in the heap");
        return prio[key];
    }

    public int minKey() {
        if (n == 0) throw new NoSuchElementException("heap is empty");
        return heap[0];
    }

    public int[] heapArray() { return java.util.Arrays.copyOf(heap, n); }

    /** Exchanges two heap positions and keeps the position map in step. */
    private void swap(int i, int j) {
        int a = heap[i], b = heap[j];
        heap[i] = b; heap[j] = a;
        pos[b] = i;  pos[a] = j;
    }

    /** Moves the key at position i up while it is smaller than its parent: one comparison per level. */
    private void siftUp(int i) {
        while (i > 0) {
            int p = (i - 1) / 2;
            if (!PrioCounter.less(prio[heap[i]], prio[heap[p]])) break;
            swap(i, p);
            i = p;
        }
    }

    /** Moves the key at position i down: pick the smaller child (1 comparison), compare it with the key (1 more). */
    private void siftDown(int i) {
        while (true) {
            int c = 2 * i + 1;
            if (c >= n) break;
            if (c + 1 < n && PrioCounter.less(prio[heap[c + 1]], prio[heap[c]])) c++;
            if (!PrioCounter.less(prio[heap[c]], prio[heap[i]])) break;
            swap(i, c);
            i = c;
        }
    }

    public void insert(int key, long priority) {
        if (key < 0 || key >= pos.length) throw new IllegalArgumentException("key " + key + " out of range");
        if (pos[key] >= 0) throw new IllegalArgumentException("key " + key + " is already in the heap");
        prio[key] = priority;
        heap[n] = key;
        pos[key] = n;
        n++;
        siftUp(n - 1);
    }

    public int extractMin() {
        if (n == 0) throw new NoSuchElementException("heap is empty");
        int top = heap[0];
        swap(0, n - 1);        // the last key becomes the root, the minimum goes to the end
        pos[top] = -1;
        n--;
        siftDown(0);
        return top;
    }

    public void decreaseKey(int key, long priority) {
        if (!contains(key)) throw new IllegalArgumentException("key " + key + " is not in the heap");
        if (priority > prio[key]) throw new IllegalArgumentException("new priority is larger than the current one");
        prio[key] = priority;
        siftUp(pos[key]);
    }

    public static IndexedMinHeap heapify(long[] p) {
        IndexedMinHeap h = new IndexedMinHeap(p.length);
        for (int i = 0; i < p.length; i++) { h.prio[i] = p[i]; h.heap[i] = i; h.pos[i] = i; }
        h.n = p.length;
        for (int i = h.n / 2 - 1; i >= 0; i--) h.siftDown(i);   // last non-leaf down to the root
        return h;
    }
}
```

**Why it is correct and within budget.**

- *`swap`* is the only place that moves keys. It writes both `heap` slots and both `pos` entries, so the invariants `heap[pos[k]] == k` and `pos[heap[i]] == i` hold after every operation.
- *`siftUp`* compares the key with its parent once per level and stops at the first parent that is not larger: at most ⌊log₂ s⌋ comparisons, where the key starts at depth ≤ ⌊log₂ s⌋. `insert` and `decreaseKey` both end in it.
- *`siftDown`* picks the smaller child with one comparison (only if a right child exists), then compares it with the key: two comparisons per level, at most ⌊log₂ s⌋ levels. `extractMin` swaps the root with the last position first, so `top` ends beyond the shrunken heap and its `pos` entry is set to −1; the heap has s − 1 elements afterwards and at most ⌊log₂ (s − 1)⌋ ≤ ⌊log₂ s⌋ levels.
- *`heapify`* sifts down from the last non-leaf `n/2 − 1` to 0. A node at height h sinks at most h levels at two comparisons each, so the total is at most 2n − 2k for n = 2ᵏ − 1 (L08 §5), and below 2n for every n tried. Starting the loop one position too early (the `w7` mutant) leaves the last parent unrepaired.
- *Ties.* Equal priorities never swap (`less` is strict), so the code is correct with ties, which the random runs exercise.

</details>

## Questions to answer in your lab notes

1. The `extractMin` budget is 2⌊log₂ s⌋ but the reference's measured average on random input is 28.31 comparisons for n = 100,000 against a budget of 32. Why is the average so close to the maximum? (L08 §4.)
2. `heapify` by repeated inserts is correct. Give a family of inputs on which it exceeds 2n, say how many comparisons it makes on one of them, and explain why a grader that tested only random input would accept it.
3. Change a copy of `decreaseKey` so that it finds the key by scanning `heap[]` instead of reading `pos[key]`. The grader still passes. Add a counter of array positions examined to your copy, and measure the average number of positions per decrease on n = 100,000 (L08 §6 reports about n/2). Which of the budgets would you have to add to make the grader reject it?
4. Turn your heap into a d-ary heap (children d·i + 1 … d·i + d). Reproduce, for d = 2, 3, 4 and 8, the W1 extraction totals of L08 §7 using your own counter, and say whether your numbers match the lecture's; if they differ, which implementation detail explains it?
5. Write the lazy-deletion alternative with `java.util.PriorityQueue` (new entry per decrease, skip stale entries when polled) and count its comparisons with a counting comparator on the same workload as `DemoL08 decrease`. Do you get the lecture's factor of about 5.8?

## Clean-up

```bash
cd ~ && rm -rf ~/ads-lab4
```
