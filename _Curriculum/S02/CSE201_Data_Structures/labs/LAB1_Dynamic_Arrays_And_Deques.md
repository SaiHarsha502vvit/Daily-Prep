> **Navigation**: [← B2-ADS syllabus](../README.md) · Weeks 2 and 3 · Lectures: [L02 Dynamic arrays](../lectures/L02_Dynamic_Arrays_And_Amortised_Analysis.md), [L03 Linked lists, stacks, queues, deques](../lectures/L03_Linked_Lists_Stacks_Queues_Deques.md) · Exercises: [Sheet 1](../exercises/SHEET1_Analysis_And_Sequences.md)

# Lab 1 — Dynamic Arrays and Deques

| | |
| --- | --- |
| **Goal** | Measure what growth and shrink rules cost by counting element copies, then implement a growable array (amortised O(1) append, shrink at one quarter) and a circular-buffer deque, and have a grader check both for correctness and for the amortised bound. |
| **Outcomes tested** | B2-ADS outcome 2 (derive amortised cost, choose between sequence structures) and outcome 10 (compare implementations by measured operation counts) |
| **Time** | about 5 hours |
| **Environment** | Any OS with a JDK 8 or newer (`javac`, `java` on the path) and Python 3.10 or newer. All code is Java 8 syntax. Nothing to install or download. No timing thresholds: the grader counts element copies. |
| **Files** | Everything is in [`lab1/`](lab1/): provided `Mem.java` and `Lab1Check.java` (the harness); your starter `Lab1Student.java`; the grader `check_lab1.py`; measurement programs `GrowthMeasure.java`, `ShrinkMeasure.java`, `ListCapacity.java`, `RingTrace.java`, `SentinelDeque.java`, `DequeMeasure.java`; Python scripts `l01_count_ops.py`, `l01_recurrences.py`, `shrink_threshold.py` (used by L01 and L02) |
| **Graded by** | `python check_lab1.py Lab1Student.java` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | Windows 11, JDK 1.8.0_211 (Git Bash), Python 3.13.14. Not run on Linux, macOS or a JDK newer than 8 (the code is Java 8 syntax and should work there; `ListCapacity` needs `--add-opens` on JDK 9 and later and was not tried). |

## Setup

Copy the `lab1/` folder somewhere you can write (the originals stay clean), then compile everything once:

```bash
cp -r lab1 ~/ads-lab1 && cd ~/ads-lab1       # Windows: copy the folder in Explorer and open a terminal in it
java -version                                 # expected: 1.8 or newer
python --version                              # expected: Python 3.10 or newer
javac -encoding UTF-8 *.java                  # compiles the starter too (its methods throw "TODO")
```

**Expected output:** no output from `javac` (a successful compile prints nothing). **Check:** `ls *.class` lists `Mem.class`, `Lab1Check.class`, `GrowableArray.class` and `CircularDeque.class`, among others.

## Step 1 — Predict, then run: what does a growth rule cost?

Before running anything, write down on paper your prediction for these three numbers, using the derivations of L02 sections 5 and 6:

1. The number of element copies for **1,000 appends** when the capacity starts at 4 and **doubles** when full.
2. The same for a rule that **adds 16** slots when full, at **10,000** appends.
3. Which of the six rules in the program grows the **copies per append** without bound as n grows?

Then run:

```bash
java GrowthMeasure
```

**Expected output** (the counts must match exactly; they are arithmetic, not timings):

```text
rule                      n=1000                 n=10000                n=100000               n=1000000
+1              499494 (499.49/n)      49994994 (4999.50/n)    4999949994 (49999.50/n)  499999499994 (499999.50/n)
+16              31500 ( 31.50/n)       3122500 (312.25/n)     312475000 (3124.75/n)   31249750000 (31249.75/n)
+1024                4 (  0.00/n)         46120 (  4.61/n)       4867464 ( 48.67/n)     488222532 (488.22/n)
x1.5              2131 (  2.13/n)         24278 (  2.43/n)        276515 (  2.77/n)       2099747 (  2.10/n)
x2                1020 (  1.02/n)         16380 (  1.64/n)        131068 (  1.31/n)       1048572 (  1.05/n)
x4                 340 (  0.34/n)          5460 (  0.55/n)         87380 (  0.87/n)        349524 (  0.35/n)

largest single append (copies) for n = 1,000,000:
  +1     999999
  +16    999988
  +1024  999428
  x1.5   699913
  x2     524288
  x4     262144
```

**Check:** your prediction 1 is 4 + 8 + … + 512 = 1,020; prediction 2 is about n²/(2k) = 10⁸/32 = 3,125,000 (the program prints 3,122,500); prediction 3 is the three constant-increment rules. Explain in one sentence why `+1024` looks *better* than `×2` at n = 1,000 (4 copies against 1,020) and worse at n = 10⁶.

## Step 2 — Predict, then run: the shrink rule

**Predict:** if the array shrinks to half its capacity as soon as it is at most **half** full, how many elements are copied per operation on an alternating `append`/`removeLast` sequence that starts at size 2,048 in capacity 4,096? And under the quarter rule?

```bash
java ShrinkMeasure
python shrink_threshold.py
```

**Expected output:**

```text
shrink at size <= cap/2: 20000 alternating operations cost 40960000 copies (2048.00 per op), cap=2048
shrink at size <= cap/4: 20000 alternating operations cost 0 copies (0.00 per op), cap=4096
random walk, cap/2: 1,000,000 operations cost 4032512 copies (4.033 per op)
random walk, cap/4: 1,000,000 operations cost 0 copies (0.000 per op)
potential check over 3000000 operations: largest amortised cost 3.0, smallest -1.0, smallest phi 0.0
  actual total 4976608 <= 3*ops + phi(start) = 9000002, phi(start) = 2
```

and the threshold table (L02, Challenge 5): `0.125 → 0.85`, `0.250 → 1.54`, `0.400 → 4.60`, `0.450 → 9.69`, `0.490 → 49.48` copies per operation.

**Check:** the quarter rule copies **nothing** on the adversary and the naive rule copies the whole half-full array every time. State in your notes, in two sentences, which thresholds make the array "half full right after a resize".

## Step 3 — What does the JDK do?

```bash
java ListCapacity
```

**Expected output:**

```text
ArrayList capacity after 0 appends: 0; changes at append #: 1->10  11->15  16->22  23->33  34->49  50->73  74->109  110->163  164->244  
after removing 190 of 200 elements the capacity is still 244
after trimToSize() it is 10
Vector capacity at start: 10; changes at append #: 11->20  21->40  41->80  81->160  161->320
```

**Check:** compute the growth factor of `ArrayList` from two consecutive capacities (for example 163 → 244 is a factor of 1.50) and of `Vector`. On JDK 9 and later the reflection in this program is blocked; run it with `java --add-opens java.base/java.util=ALL-UNNAMED ListCapacity` (not tried here).

## Step 4 — Predict, then run: the ring and the linked deque

**Predict** with pencil and paper, for the circular buffer of capacity 8 in `RingTrace.java`: after `addLast(A)`, `addLast(B)`, `addLast(C)`, two `removeFirst()`s and then `addLast` of D, E, F, G, H, what are `head`, `size` and the **next free slot**? Which slot is the next free slot after H, and why?

```bash
java RingTrace
java SentinelDeque
java DequeMeasure
```

**Expected output (RingTrace, the lines to compare with your prediction):**

```text
addLast(G)     head=2 size=5 next free slot=7  [_ _ C D E F G _]
addLast(H)     head=2 size=6 next free slot=0  [_ _ C D E F G H]
```

and the last line of the trace, which shows the head wrapping to the **left**:

```text
addFirst(X)    head=7 size=8 next free slot=7  [Y Z C D E F G X]
```

**Expected output (SentinelDeque):** it ends with `still usable:          [9], consistent() = true` followed by `100000 random operations against java.util.ArrayDeque, consistent() after each: true`. **Expected output (DequeMeasure):** the shifting queue needs `800045532` moves at n = 40,000, the ring `65532`, and the linked queue `40000 / 120001` (allocations / pointer writes).

**Check:** explain in your notes why `next free slot == head` appears both in the first line of the trace (empty) and after `addLast(J)` (full), and what the grader of this lab uses to tell the two apart (answer: the `size` field).

## Step 5 — The graded task

Open `Lab1Student.java`. It contains two classes whose methods all throw `UnsupportedOperationException("TODO")`. Implement them.

**Rules (the grader checks all of them):**

- Allocate arrays **only** with `Mem.alloc(n)` and move elements **only** with `Mem.copy(src, srcPos, dst, dstPos, len)`. The grader counts the copies; `System.arraycopy`, `Arrays.copyOf`, `clone()` and `new int[...]` in your file are rejected.
- **Minimum capacity 4.** A new structure has capacity 4 and size 0. When an add finds the structure **full**, it **doubles** the capacity first.
- After a removal, if the capacity is greater than 4 and `size <= capacity / 4`, **halve** the capacity (never below 4). The copy always moves exactly `size` elements.
- `get(i)` / `set(i, x)` outside `0 … size − 1` throw `IndexOutOfBoundsException`; removing from, or peeking at, an empty structure throws `NoSuchElementException`.
- **Task A, `GrowableArray`:** `size()`, `capacity()`, `get`, `set`, `append`, `removeLast`.
- **Task B, `CircularDeque`:** `size()`, `capacity()`, `get(i)` (i-th from the front), `addFirst`, `addLast`, `removeFirst`, `removeLast`, `peekFirst`, `peekLast`, as a **circular buffer** with a `head` index and a `size` field: no element may move on `removeFirst`, and a resize must copy the elements in **logical order** (front first) into slots 0 … size − 1 of the new array and reset `head` to 0.

**Check:**

```bash
python check_lab1.py Lab1Student.java ; echo "exit=$?"
```

**Expected when done** (the copy counts printed in the details are those of the reference solution; yours must be at or below the stated limits and will be equal if you follow the rules exactly):

```text
[PASS] Rules: arrays come from Mem.alloc and elements move with Mem.copy only: ok
[PASS] GrowableArray: append, get, set, removeLast on 1000 elements: 1000 appends, sets, 1000 removals
[PASS] GrowableArray: bad indices and empty removal throw the right exceptions: get/set/removeLast reject bad indices
[PASS] GrowableArray: capacity doubles when full and halves at size <= capacity/4: capacity follows 4, 8, 16, ... up and halves at size <= capacity/4 down
[PASS] GrowableArray: 200000 random operations match java.util.ArrayList, copies <= 2/op: 200000 random ops match java.util.ArrayList; copies=117820 (limit 400000)
[PASS] GrowableArray: 100000 appends need at most 2n element copies: 100000 appends cost 131068 element copies (limit 200000)
[PASS] GrowableArray: operations on the shrink boundaries do not thrash: 40000 operations at the 1/2 and 1/4 boundaries cost 1024 copies (limit 3000)
[PASS] CircularDeque: queue, stack and reverse-queue order: queue, stack and reverse-queue use of 1000 elements
[PASS] CircularDeque: addFirst wraps below index 0 and growth keeps the order: addFirst on an empty deque wraps; growth keeps front-to-back order
[PASS] CircularDeque: empty and full are told apart; exceptions on empty: empty vs full is told apart; exceptions on empty
[PASS] CircularDeque: resizing a wrapped, full buffer keeps the logical order: resizing a wrapped, full buffer keeps the logical order
[PASS] CircularDeque: 300000 random operations match java.util.ArrayDeque, copies <= 2/op: 300000 random two-ended ops match java.util.ArrayDeque; copies=111024 (limit 600000)
[PASS] CircularDeque: a steady queue of 50000 elements needs no copying: 100000 enqueue+dequeue pairs on 50000 elements cost 0 copies (limit 100)
[PASS] CircularDeque: operations on the shrink boundaries do not thrash: 40000 operations at the 1/2 and 1/4 boundaries cost 1024 copies (limit 3000)
RESULT: ALL PASS
exit=0
```

## How the grader was tested

The lab counts only if the grader passes the reference, fails the empty starter and fails plausible wrong implementations. All three were run (Windows 11, JDK 1.8.0_211, Python 3.13.14); the whole grader takes about two seconds on a correct solution.

**1. The empty starter fails.** The rule check passes (the starter uses neither `System.arraycopy` nor `new int[]`), and every one of the 13 behavioural checks fails with "not implemented yet (TODO)" or the unexpected `UnsupportedOperationException`:

```text
[PASS] Rules: arrays come from Mem.alloc and elements move with Mem.copy only: ok
[FAIL] GrowableArray: append, get, set, removeLast on 1000 elements: not implemented yet (TODO)
[FAIL] GrowableArray: bad indices and empty removal throw the right exceptions: removeLast() on empty: expected NoSuchElementException but got java.lang.UnsupportedOperationException: TODO
[FAIL] GrowableArray: capacity doubles when full and halves at size <= capacity/4: not implemented yet (TODO)
[FAIL] GrowableArray: 200000 random operations match java.util.ArrayList, copies <= 2/op: not implemented yet (TODO)
[FAIL] GrowableArray: 100000 appends need at most 2n element copies: not implemented yet (TODO)
[FAIL] GrowableArray: operations on the shrink boundaries do not thrash: not implemented yet (TODO)
[FAIL] CircularDeque: queue, stack and reverse-queue order: not implemented yet (TODO)
[FAIL] CircularDeque: addFirst wraps below index 0 and growth keeps the order: not implemented yet (TODO)
[FAIL] CircularDeque: empty and full are told apart; exceptions on empty: removeFirst() on empty: expected NoSuchElementException but got java.lang.UnsupportedOperationException: TODO
[FAIL] CircularDeque: resizing a wrapped, full buffer keeps the logical order: not implemented yet (TODO)
[FAIL] CircularDeque: 300000 random operations match java.util.ArrayDeque, copies <= 2/op: not implemented yet (TODO)
[FAIL] CircularDeque: a steady queue of 50000 elements needs no copying: not implemented yet (TODO)
[FAIL] CircularDeque: operations on the shrink boundaries do not thrash: not implemented yet (TODO)
RESULT: SOME FAILED
exit=1
```

**2. Plausible wrong implementations fail.** They are kept in [`lab1/mutants/`](lab1/mutants/) (all but the endless-loop variant), so you can run the grader on them yourself: `python check_lab1.py mutants/w1_plus1.java`. Each was made from the reference solution with one change; the table lists the change and the checks that caught it (check names are those printed by the grader):

| Wrong implementation | One-line change | Checks that fail |
| --- | --- | --- |
| Grow by +1 | `resize(data.length + 1)` in `append` | capacity sequence; 200000 random operations (copy budget); 100000 appends (copy budget) |
| Grow by a constant, never shrink | `resize(data.length + 1024)`, shrink removed | the same three |
| Shrink at half full (thrashing) | `size <= data.length / 2` instead of `/ 4` | capacity sequence; **thrash** test (more than 3000 copies) |
| Deque: head wraps wrongly to the left | `head = (head - 1) % data.length` | basic order; `addFirst` wrap; resize of a wrapped buffer; random; thrash (5 checks, `ArrayIndexOutOfBoundsException: -1`) |
| Deque: head wraps to `capacity` instead of `capacity − 1` | `head = (head == 0) ? data.length : head - 1` | the same five |
| Deque: resize copies in physical order | `Mem.copy(data, 0, fresh, 0, size)` with `head` kept | basic order; **wrapped resize**; random; thrash |
| Deque: `removeFirst` shifts the elements left | copies `size − 1` elements per removal | basic order; wrapped resize; random; **steady queue (copy budget)**; thrash |
| Deque: grows one element too early (one slot kept free) | resize when `size == capacity` after the add | wrapped resize (capacity 8 instead of 4); thrash |
| Endless loop in `append` (run with a 5 s timeout instead of 60) | `while (true)` | the five `GrowableArray` checks that call `append` past capacity 4 report "timed out"; the grader finishes and exits 1 |

Every wrong implementation printed `RESULT: SOME FAILED` and exit code 1. The grader reports **every** failing check, not only the first, so a student sees which mistake class remains.

**3. The reference solution passes.** The solution at the end of this page was extracted from this page, saved as `Lab1Student.java` and run:

```text
[PASS] Rules: arrays come from Mem.alloc and elements move with Mem.copy only: ok
[PASS] GrowableArray: append, get, set, removeLast on 1000 elements: 1000 appends, sets, 1000 removals
[PASS] GrowableArray: bad indices and empty removal throw the right exceptions: get/set/removeLast reject bad indices
[PASS] GrowableArray: capacity doubles when full and halves at size <= capacity/4: capacity follows 4, 8, 16, ... up and halves at size <= capacity/4 down
[PASS] GrowableArray: 200000 random operations match java.util.ArrayList, copies <= 2/op: 200000 random ops match java.util.ArrayList; copies=117820 (limit 400000)
[PASS] GrowableArray: 100000 appends need at most 2n element copies: 100000 appends cost 131068 element copies (limit 200000)
[PASS] GrowableArray: operations on the shrink boundaries do not thrash: 40000 operations at the 1/2 and 1/4 boundaries cost 1024 copies (limit 3000)
[PASS] CircularDeque: queue, stack and reverse-queue order: queue, stack and reverse-queue use of 1000 elements
[PASS] CircularDeque: addFirst wraps below index 0 and growth keeps the order: addFirst on an empty deque wraps; growth keeps front-to-back order
[PASS] CircularDeque: empty and full are told apart; exceptions on empty: empty vs full is told apart; exceptions on empty
[PASS] CircularDeque: resizing a wrapped, full buffer keeps the logical order: resizing a wrapped, full buffer keeps the logical order
[PASS] CircularDeque: 300000 random operations match java.util.ArrayDeque, copies <= 2/op: 300000 random two-ended ops match java.util.ArrayDeque; copies=111024 (limit 600000)
[PASS] CircularDeque: a steady queue of 50000 elements needs no copying: 100000 enqueue+dequeue pairs on 50000 elements cost 0 copies (limit 100)
[PASS] CircularDeque: operations on the shrink boundaries do not thrash: 40000 operations at the 1/2 and 1/4 boundaries cost 1024 copies (limit 3000)
RESULT: ALL PASS
exit=0
```

**Timing thresholds.** There are none: every bound is a number of element copies, which is the same on every machine, so no `taskset` or two-core check applies. The per-check timeout (60 s) exists only so that a hang is reported as a failure.

<details><summary>Reference solution (open only after your checker passes or after a real attempt)</summary>

```java
import java.util.NoSuchElementException;

class GrowableArray {
    private static final int MIN_CAP = 4;
    private int[] data = Mem.alloc(MIN_CAP);
    private int size = 0;

    public int size()     { return size; }
    public int capacity() { return data.length; }

    public int get(int i) {
        if (i < 0 || i >= size) throw new IndexOutOfBoundsException("index " + i + ", size " + size);
        return data[i];
    }
    public void set(int i, int x) {
        if (i < 0 || i >= size) throw new IndexOutOfBoundsException("index " + i + ", size " + size);
        data[i] = x;
    }
    public void append(int x) {
        if (size == data.length) resize(2 * data.length);
        data[size++] = x;
    }
    public int removeLast() {
        if (size == 0) throw new NoSuchElementException("empty");
        int x = data[--size];
        if (data.length > MIN_CAP && size <= data.length / 4) {
            resize(Math.max(MIN_CAP, data.length / 2));
        }
        return x;
    }
    private void resize(int newCap) {
        int[] bigger = Mem.alloc(newCap);
        Mem.copy(data, 0, bigger, 0, size);
        data = bigger;
    }
}

class CircularDeque {
    private static final int MIN_CAP = 4;
    private int[] data = Mem.alloc(MIN_CAP);
    private int head = 0;   // index of the first element
    private int size = 0;

    public int size()     { return size; }
    public int capacity() { return data.length; }

    public int get(int i) {
        if (i < 0 || i >= size) throw new IndexOutOfBoundsException("index " + i + ", size " + size);
        return data[(head + i) % data.length];
    }
    public void addLast(int x) {
        if (size == data.length) resize(2 * data.length);
        data[(head + size) % data.length] = x;
        size++;
    }
    public void addFirst(int x) {
        if (size == data.length) resize(2 * data.length);
        head = (head - 1 + data.length) % data.length;   // +length: Java's % can be negative
        data[head] = x;
        size++;
    }
    public int removeFirst() {
        if (size == 0) throw new NoSuchElementException("empty");
        int x = data[head];
        head = (head + 1) % data.length;
        size--;
        shrinkIfSparse();
        return x;
    }
    public int removeLast() {
        if (size == 0) throw new NoSuchElementException("empty");
        int x = data[(head + size - 1) % data.length];
        size--;
        shrinkIfSparse();
        return x;
    }
    public int peekFirst() {
        if (size == 0) throw new NoSuchElementException("empty");
        return data[head];
    }
    public int peekLast() {
        if (size == 0) throw new NoSuchElementException("empty");
        return data[(head + size - 1) % data.length];
    }
    private void shrinkIfSparse() {
        if (data.length > MIN_CAP && size <= data.length / 4) {
            resize(Math.max(MIN_CAP, data.length / 2));
        }
    }
    /** Copies the elements in LOGICAL order (front first) to the start of a new array. */
    private void resize(int newCap) {
        int[] fresh = Mem.alloc(newCap);
        int firstRun = Math.min(size, data.length - head);   // elements from head to the end of the array
        Mem.copy(data, head, fresh, 0, firstRun);
        Mem.copy(data, 0, fresh, firstRun, size - firstRun); // the wrapped part, if any
        data = fresh;
        head = 0;
    }
}
```

**Why it is correct.** Both classes keep the invariants `0 ≤ size ≤ capacity`, `capacity ≥ 4`, and (after a removal) `capacity == 4 || size > capacity / 4`. `GrowableArray.resize` copies exactly `size` elements, so elements `0 … size − 1` survive. `CircularDeque` stores element i in slot `(head + i) % capacity`; `addFirst` uses `head − 1 + capacity` because Java's `%` keeps the sign of its left operand; `resize` copies the run from `head` to the end of the old array and then the wrapped run from slot 0, so the new array holds the elements in logical order with `head = 0`. The `size` field tells empty from full. **Why the bound holds:** the potential function of L02 (Φ = 2·size − capacity above half full, capacity/2 − size below) shows that every operation has amortised cost at most 3, so at most 2 copies per operation, which is below the grader's limit of 2 per operation. The measured totals printed above (131,068 copies for 100,000 appends; 117,820 for 200,000 random operations) agree.

</details>

## Questions to answer in your lab notes

1. In Step 1, `x1.5` has fewer copies per append at n = 10⁶ (2.10) than at n = 10⁵ (2.77). Is that a contradiction of "amortised O(1)"? What does the position of n relative to the last resize do?
2. The grader's random run uses *waves* of mostly-appends and mostly-removals. Describe in two sentences what would be missed by a run in which each operation is an append or a removal with probability ½.
3. Your `CircularDeque` needs `+ capacity` in `addFirst`. Name one way to avoid it without changing the capacity rule (hint: L03, Challenge 5).
4. Both structures can still have a **single slow operation**. How many elements does the worst single `append` copy after 100,000 appends in the reference solution (use `Mem.copies()` before and after one call), and what are two ways to avoid the spike (L02, Section 15)?
5. A linked queue allocates one node per element and the circular buffer does not. In what workload would you still choose the linked queue? (L03, Section 15.)

## Clean-up

```bash
cd ~ && rm -rf ~/ads-lab1
```
