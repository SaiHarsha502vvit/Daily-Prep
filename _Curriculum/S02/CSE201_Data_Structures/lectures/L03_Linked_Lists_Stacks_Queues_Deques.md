> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 3 · Previous: [L02 Dynamic arrays](L02_Dynamic_Arrays_And_Amortised_Analysis.md) · Lab: [Lab 1](../labs/LAB1_Dynamic_Arrays_And_Deques.md) · Exercises: [Sheet 1](../exercises/SHEET1_Analysis_And_Sequences.md)

# L03 — Linked Lists, Stacks, Queues and Deques

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) state which operations of an array, a singly linked list and a doubly linked list are constant time and which are linear, and count them; (2) remove every special case from a linked list with a sentinel node; (3) derive the index arithmetic of a circular buffer, including the wrap-around to the left and the empty-versus-full ambiguity; (4) show that a queue built from two stacks has amortised O(1) operations; (5) choose a structure for a stated workload from counted costs. |
| **Prerequisites** | L01 (counting, Θ); L02 (dynamic arrays, amortised cost) |
| **Reading** | algs4 §1.3 *Stacks and Queues*; ODS Ch 3 *Linked Lists* |
| **Time** | 2 hours lecture, 4 hours reading and lab |
| **Verified on** | Windows 11, JDK 1.8.0_211, Python 3.13.14. Every output below was produced by [`DequeMeasure.java`](../labs/lab1/DequeMeasure.java), [`SentinelDeque.java`](../labs/lab1/SentinelDeque.java) or [`RingTrace.java`](../labs/lab1/RingTrace.java) in [`../labs/lab1/`](../labs/lab1/). |

---

## 1. The problem: work at both ends

The dynamic array of L02 is excellent at three things: reading `a[i]` in one step, appending at the end in amortised O(1), and removing from the end in amortised O(1). Many programs need something else. A browser's undo history pushes and pops at one end; a print spooler or a network buffer adds at one end and takes from the **other**; a sliding window over a stream adds at the back and drops from the front; a text editor's gap and a work-stealing scheduler take from both ends. These are the **stack** (last in, first out), the **queue** (first in, first out) and the **deque** (double-ended queue: add and remove at both ends).

Start constraint-first, as the course always does: write down **which operations at which positions** the workload needs, then ask what each structure charges for them. For a sequence of n elements the costs of the obvious choice, a dynamic array, are:

| Operation | Dynamic array | Why |
| --- | --- | --- |
| `get(i)`, `set(i, x)` | 1 step | the address is base + i |
| append / remove at the **end** | amortised O(1) | L02 |
| insert / remove at the **front** | **Θ(n)** | every element shifts one slot |
| insert / remove in the middle at position i | Θ(n − i) | the elements after i shift |

The expensive row is the front. A queue implemented as "append at the back, remove at index 0 and shift the rest left" pays Θ(n) per `dequeue`. Count it. [`DequeMeasure.java`](../labs/lab1/DequeMeasure.java) runs n enqueues followed by n dequeues on three queue implementations and counts element **moves** (an array element copied to another slot) and, for the linked version, node allocations and pointer writes:

```text
A. n enqueues, then n dequeues (FIFO order checked)
       n     shift: moves      ring: moves linked: allocs/ptr writes
    1000           500520             1020           1000 / 3001
   10000         50011380            16380          10000 / 30001
   40000        800045532            65532          40000 / 120001
```

The "shift" column is quadratic: multiply n by 10 and the moves grow about 100-fold (500,520 → 50,011,380), reaching 800 million moves for a queue of only 40,000 elements. The sum is the familiar (n − 1) + (n − 2) + … = n(n − 1)/2 from L01 (for n = 1,000 it is 499,500; the other 1,020 moves come from growing the array). The other two columns are linear: the **ring** (circular buffer) needs only the copies of the growth rule of L02 (1,020 for n = 1,000, which is 4 + 8 + … + 512, exactly as in L02), and the **linked** queue needs one allocation and three pointer writes per element. The rest of the lecture explains these two linear solutions and when to prefer each.

## 2. Linked lists: a pointer per element

A **linked list** gives up the contiguous block. Each element lives in its own **node** that holds the value and a reference to the next node (and, in the doubly linked version, to the previous one). The list is reached through a reference to its first node, the **head**.

```text
singly linked:   head -> [3 | * ] -> [8 | * ] -> [5 | null]

doubly linked:   null <- [3] <-> [8] <-> [5] -> null          (each node: prev, value, next)
```

Count what the structure charges. Let n be the length, and assume we hold references to the **head** (and optionally the **tail**):

| Operation | Singly, head only | Singly, head + tail | Doubly, head + tail |
| --- | --- | --- | --- |
| `addFirst` | O(1) | O(1) | O(1) |
| `removeFirst` | O(1) | O(1) | O(1) |
| `addLast` | Θ(n) hops to find the end | O(1) | O(1) |
| `removeLast` | Θ(n) | **Θ(n)**: the new tail is the *predecessor* of the old tail, which only a walk from the head can find | O(1) |
| `get(i)` | Θ(i) hops | Θ(i) | Θ(min(i, n − i)) hops, walking from the nearer end |
| insert or remove **next to a node you already hold** | O(1) | O(1) | O(1) |

Two points deserve emphasis. First, the singly linked list has a one-way street: it cannot move *backwards*, so `removeLast` pays a full traversal even with a tail pointer; the doubly linked list buys O(1) there with a second pointer per node. Second, the last row is where a linked list really wins: **if you already hold the node**, inserting or removing next to it is a handful of pointer writes and no element moves. The qualification is the whole story: *finding* the node costs Θ(i) hops. The experiment in `DequeMeasure.java` (part C) inserts 5,000 values at random positions into a sequence that starts with 5,000 elements, once with an array and once with a doubly linked list that walks from the nearer end:

```text
C. 5000 inserts at random positions into a sequence that starts with 5000 elements
  array: 18422177 element moves;  linked list: 9416781 hops to find the places + 20000 pointer writes to link
```

The list's O(1) link step shrinks to a rounding error (20,000 pointer writes), but the **walk to the right place** costs 9.4 million hops, about half the array's 18.4 million moves. Both are Θ(n) per insertion; the linked list is not asymptotically better for "insert at a position", only for "insert at a position you are already holding". And each hop is a pointer dereference to a node that may sit anywhere in memory, whereas each array move touches the next cell of a contiguous block; the RAM model counts the two as equal, real caches do not (L01, Section 2). **Not verified here:** the wall-clock ratio, which depends on the machine and is exactly the kind of number this course does not use.

### 2.1 Sentinels: removing the special cases

Write `addFirst` and `removeFirst` for a plain doubly linked list with `head` and `tail` fields and count the cases: the list may be empty (so `head` is null and the new node must also become `tail`), may have one node (so `head == tail` and removing it must clear both), or have several. Every operation tests for these, and every test is a place to forget a pointer. The standard remedy is a **sentinel node**: one extra node that holds no element and is **always present**, linked in a *circle* with the real nodes. An empty list is a sentinel whose `prev` and `next` both point to itself; the first element is `sentinel.next`, the last is `sentinel.prev`. Now there are no null pointers anywhere in the structure and no node is "the first one" in the sense of having a null neighbour.

```mermaid
flowchart LR
    S(("sentinel")) -->|"next"| A["3"]
    A -->|"next"| B["8"]
    B -->|"next"| C["5"]
    C -->|"next"| S
    S -->|"prev"| C
    C -->|"prev"| B
    B -->|"prev"| A
    A -->|"prev"| S
```

**How to read this diagram.** The circle is a list of three elements (3, 8, 5) with the sentinel closing the ring. Follow the `next` arrows clockwise from the sentinel to visit the elements front to back, and the `prev` arrows the other way for back to front. The thing to notice is that **every node, including the sentinel, has both a predecessor and a successor**: the "first element" is just the sentinel's successor, so inserting or removing at either end is the same code as inserting or removing anywhere else.

Here is the whole deque as a compile-checked class ([`SentinelDeque.java`](../labs/lab1/SentinelDeque.java)); read the two private methods, which contain all the pointer logic:

```java
private void linkAfter(Node p, int x) {        // insert a new node between p and p.next
    Node n = new Node();  n.value = x;
    Node q = p.next;
    n.prev = p;  n.next = q;                   // 2 writes: the new node's two pointers
    p.next = n;  q.prev = n;                   // 2 writes: its neighbours now point at it
    size++;                                    // (no null check, no "empty list" case)
}
private int unlink(Node n) {                   // remove node n (never the sentinel)
    n.prev.next = n.next;                      // 1 write
    n.next.prev = n.prev;                      // 1 write
    size--;
    return n.value;
}
public void addFirst(int x) { linkAfter(sentinel, x); }
public void addLast(int x)  { linkAfter(sentinel.prev, x); }
public int removeFirst()    { if (size == 0) throw new NoSuchElementException("empty"); return unlink(sentinel.next); }
public int removeLast()     { if (size == 0) throw new NoSuchElementException("empty"); return unlink(sentinel.prev); }
```

Run the class:

```text
empty:                 [] size 0
after addLast 1,2, addFirst 0, addLast 3: [0, 1, 2, 3] size 4, pointer writes 16
removeFirst -> 0, removeLast -> 3: [1, 2], pointer writes 20
emptied again:         [] size 0
removeFirst on empty -> NoSuchElementException(empty)
still usable:          [9], consistent() = true
100000 random operations against java.util.ArrayDeque, consistent() after each: true
```

The counts match the code: four insertions at 4 writes each give 16, two removals at 2 writes each give 4 more. All four end operations are the same two private methods applied to different nodes, which is the entire benefit of the sentinel. There is **one place where the sentinel does not help**, shown by the guard in `removeFirst`: on an empty list `sentinel.next` is the sentinel itself, and unlinking it would corrupt the structure instead of failing loudly (Challenge 2). The repository chapter [01c Linked List, Derivation 3: the sentinel node trick](../../../../02_Data_Structures/01c_LinkedList/04_proof_corner_three_derivations_from_first.md#derivation-3-the-sentinel-node-trick--why-it-eliminates-edge-cases) makes the same argument for the singly linked case (its code blocks are fragments, not complete classes, and were not compiled; the idea is the one run above). The JDK's own `java.util.LinkedList` does *not* use a sentinel (it keeps `first` and `last` references and tests for null); that is stated from the JDK source and **not run here**.

---

🔬 **Section Challenge — Linked lists**

**Challenge 1 (Calculation):** A singly linked list has head and tail pointers and 1,000 nodes. How many hops does `removeLast` need, and how many does `addLast` need? What does a doubly linked list need for each?

<details><summary>Answer</summary>

`removeLast` must reach the **second-to-last** node (the tail's predecessor) to set its `next` to null and make it the new tail; starting from the head that takes **998 hops** (node 1 is the head, node 999 is the one before the tail, so 998 steps). `addLast` needs 0 hops: the tail pointer gives the end directly (two pointer writes: `tail.next = n; tail = n`). The doubly linked list needs 0 hops for both, because `tail.prev` is the predecessor (two pointer writes for the removal). The asymmetry is the argument for a second pointer per node.

</details>

**Challenge 2 (Debug):** In `SentinelDeque`, a developer deletes the `if (size == 0) throw ...` line from `removeFirst`. What happens when the list is empty, and why is it worse than a `NullPointerException`?

<details><summary>Answer</summary>

On an empty list `sentinel.next` is the sentinel, so `unlink(sentinel)` runs: `sentinel.prev.next = sentinel.next` sets the sentinel's `next` to itself (no change) and the same for `prev`, so the **pointers survive unchanged**, but `size--` makes the size **−1**, and the call returns the sentinel's unused `value` (0) as if it were an element. The next `addLast` makes the list contain one element while `size` says 0. Nothing crashes; the structure silently lies, and the error shows up later, far from its cause. A plain linked list would have thrown a `NullPointerException` at the cause. `consistent()` reports **false** after the call (the size is wrong), and after the later `addLast` the list holds one element while `size` says 0 (verified by running the guard-less class). The sentinel removes the null checks, so **the emptiness check must be explicit**.

</details>

---

## 3. Stack, queue, deque: the interface and its implementations

A **stack**, a **queue** and a **deque** are **interfaces** (abstract data types): they promise behaviour, not layout.

| Type | Operations | Order | Typical use |
| --- | --- | --- | --- |
| Stack | `push`, `pop`, `peek` | last in, first out | undo, expression evaluation, the call stack, depth-first search |
| Queue | `enqueue`, `dequeue`, `peek` | first in, first out | job scheduling, buffering, breadth-first search |
| Deque | `addFirst`, `addLast`, `removeFirst`, `removeLast`, peeks | both ends | sliding windows, work stealing, a stack and a queue in one |

Each can be implemented on either representation, and the counted costs decide:

- **Stack on a dynamic array** (top = the last element): `push` and `pop` are append and removeLast, amortised O(1), with the L02 caveat that one `push` can copy n elements. **Stack on a singly linked list** (top = head): `push` and `pop` are `addFirst` and `removeFirst`, **worst-case** O(1) each (no resize ever), at the price of one node allocation per push.
- **Queue on a singly linked list** (enqueue at the tail, dequeue at the head): worst-case O(1) each, as the third column of the table in Section 1 counted. **Queue on a plain array that shifts:** Θ(n) per dequeue, the 800-million-move column. **Queue on a circular buffer:** amortised O(1), no node per element, and it needs the one idea of the next section.
- **Deque:** the doubly linked list does all four end operations in worst-case O(1); the **circular buffer** does the same in amortised O(1) and keeps elements contiguous, so `get(i)` is O(1) too, which no linked structure can offer. That combination is why the JDK's `ArrayDeque` (a resizable array used as a circular buffer, according to the JDK source) is the usual choice for both stack and queue use; both the implementation detail and the speed claim are stated from the JDK documentation and source and are **not run or measured here**.

## 4. The circular buffer: wrap-around arithmetic

The shift queue is slow because removing the front **moves everything**. The remedy is not to move anything: instead of keeping the front at index 0, remember where it is. The queue is a window `[head, head + size)` that slides along the array; when the window would run off the end, it **wraps around** to index 0, as if the array were a ring. Three facts define the structure:

- `head`: the slot of the first element (the front);
- `size`: how many elements it holds;
- the element with **logical** index i (0 = front) lives in **physical slot (head + i) mod capacity**.

From that follows every operation:

```text
addLast(x):     slot = (head + size) mod cap;   data[slot] = x;   size++        (the "next free slot")
removeFirst():  x = data[head];   head = (head + 1) mod cap;   size--
addFirst(x):    head = (head - 1 + cap) mod cap;   data[head] = x;   size++
removeLast():   x = data[(head + size - 1) mod cap];   size--
get(i):         data[(head + i) mod cap]
```

Notice the `+ cap` in `addFirst`: in Java the remainder takes the sign of the dividend, so `(head - 1) % cap` is **−1**, not cap − 1, when head is 0, and indexing with it throws. The script prints the three ways to write it:

```text
Java remainder of a negative number: -1 % 8 = -1,  (-1 + 8) % 8 = 7,  -1 & 7 = 7
```

Now a trace. [`RingTrace.java`](../labs/lab1/RingTrace.java) prints the physical array (`_` = empty slot), the head, the size and the next free slot after every operation, for capacity 8:

```text
start          head=0 size=0 next free slot=0  [_ _ _ _ _ _ _ _]
addLast(A)     head=0 size=1 next free slot=1  [A _ _ _ _ _ _ _]
addLast(B)     head=0 size=2 next free slot=2  [A B _ _ _ _ _ _]
addLast(C)     head=0 size=3 next free slot=3  [A B C _ _ _ _ _]
removeFirst()  head=1 size=2 next free slot=3  [_ B C _ _ _ _ _]
removeFirst()  head=2 size=1 next free slot=3  [_ _ C _ _ _ _ _]
addLast(D)     head=2 size=2 next free slot=4  [_ _ C D _ _ _ _]
addLast(E)     head=2 size=3 next free slot=5  [_ _ C D E _ _ _]
addLast(F)     head=2 size=4 next free slot=6  [_ _ C D E F _ _]
addLast(G)     head=2 size=5 next free slot=7  [_ _ C D E F G _]
addLast(H)     head=2 size=6 next free slot=0  [_ _ C D E F G H]
-- logical order, front to back:
   C D E F G H   (element i is at slot (head + i) % capacity)
addLast(I)     head=2 size=7 next free slot=1  [I _ C D E F G H]
addLast(J)     head=2 size=8 next free slot=2  [I J C D E F G H]
-- full buffer: head == next free slot (2), and so it is when the buffer is EMPTY: size must decide
removeLast()   head=2 size=7 next free slot=1  [I _ C D E F G H]
addFirst(Z)    head=1 size=8 next free slot=1  [I Z C D E F G H]
removeLast()   head=1 size=7 next free slot=0  [_ Z C D E F G H]
addFirst(Y)    head=0 size=8 next free slot=0  [Y Z C D E F G H]
removeLast()   head=0 size=7 next free slot=7  [Y Z C D E F G _]
addFirst(X)    head=7 size=8 next free slot=7  [Y Z C D E F G X]
```

Read three moments. After `addLast(H)` the next free slot is **0**: the tail has wrapped around to the left end of the array, while the head is still at 2. After `addLast(J)` the buffer is **full** and the next free slot (2) equals the head. That is the **ambiguity** of the representation: when the buffer is *empty* the next free slot also equals the head (see the first line, where both are 0), so `head == next free slot` cannot tell empty from full. There are three standard repairs: keep a separate `size` (used here and by the Lab 1 reference: `size == 0` is empty, `size == capacity` is full), waste one slot so that "full" means size = capacity − 1, or keep a full flag. The `size` field is the simplest and wastes nothing. The repository chapter lists the same hazard under [Break 5 — circular buffer head == tail ambiguity](../../../../02_Data_Structures/01d_Stack_Queue/05_proof_corner_three_derivations_from_first.md#break-5--circular-buffer-head--tail-ambiguity). Last, `addFirst(X)` takes the head from 0 to **7**: the leftward wrap, which is the `+ cap` above.

```mermaid
flowchart LR
    subgraph ring["physical array, capacity 8, head = 7, size = 8"]
        direction LR
        s0["slot 0: Y"] --- s1["slot 1: Z"] --- s2["slot 2: C"] --- s3["slot 3: D"] --- s4["slot 4: E"] --- s5["slot 5: F"] --- s6["slot 6: G"] --- s7["slot 7: X"]
    end
    L["logical order, front to back: X (slot 7), Y (0), Z (1), C (2), D (3), E (4), F (5), G (6)"]
    ring --> L
```

**How to read this diagram.** The top row is the physical array exactly as the last line of the trace printed it. The bottom box is the order a reader of the deque sees: it starts at the **head slot (7)**, continues to slot 0 (the wrap), and goes on through slot 6, visiting each slot once. The thing to notice is that the two orders differ only by a rotation, and the mapping between them is the single formula (head + i) mod capacity; every bug in a circular buffer is a mistake in that rotation (a missing `+ cap`, a head that is not reset after copying, an empty-versus-full test that compares indices).

**Resizing a wrapped buffer.** When the buffer is full, the growth rule of L02 applies: allocate a buffer of twice the capacity and copy. You **cannot** copy the physical array straight across: in the last line above the front element X is in slot 7, and a straight copy would leave it there while the new array has room after it. Copy in **logical order**: the run from `head` to the end of the old array first, then the wrapped run from slot 0, into slots 0 … size − 1 of the new array, and set `head = 0`. This is the classic bug of the lab (Lab 1 has a test for exactly it). The amortised analysis is that of L02, unchanged: the copies happen at the same moments and cost the same, so a circular buffer with the doubling and quarter-shrink rules costs at most 2 copies per operation; the lab grader enforces the bound.

The compare-with-measure step: the "ring" column of the table in Section 1 counts the copies of the growth rule only. For n = 40,000 enqueues followed by 40,000 dequeues the ring made **65,532 moves** (4 + 8 + … + 32,768 = 65,532) against **800,045,532** for the shifting array, a factor of more than 12,000, and no dequeue moved anything.

---

🔬 **Section Challenge — The circular buffer**

**Challenge 3 (Debug):** A student writes `head = (head - 1) % cap;` in `addFirst`. For which states does it fail, and what exactly goes wrong?

<details><summary>Answer</summary>

It fails exactly when `head == 0`. Then `(0 - 1) % cap` is `-1` in Java (the remainder has the sign of the dividend, see the first line of the trace output), so the next statement `data[head] = x` throws `ArrayIndexOutOfBoundsException: -1`. The bug hides from every test that never calls `addFirst` on a buffer whose head is at slot 0: tests that only use `addLast` and `removeFirst` never move the head to the left. Fix: `head = (head - 1 + cap) % cap`.

</details>

**Challenge 4 (Calculation):** A circular buffer has capacity 8, `head = 6` and `size = 5`. Which physical slots hold the elements, in order, and where does the next `addLast` write?

<details><summary>Answer</summary>

Logical index i is at slot (6 + i) mod 8: i = 0 → 6, 1 → 7, 2 → 0, 3 → 1, 4 → 2. The elements are in slots **6, 7, 0, 1, 2**, so the buffer is wrapped. The next free slot is (6 + 5) mod 8 = **3**.

</details>

**Challenge 5 (Reasoning):** Suppose a circular buffer keeps its capacity a power of two and computes slots with `(head + i) & (capacity - 1)` instead of `%` (the JDK 8 `ArrayDeque` is described as doing this; that is stated from its source and not run here). Why does this work, and why does it fail for capacity 12?

<details><summary>Answer</summary>

When the capacity is 2ᵏ, the mask capacity − 1 is k one-bits, and `x & (2ᵏ − 1)` keeps the low k bits of x, which is exactly x mod 2ᵏ, **including for negative x** in two's complement (the trace shows `-1 & 7 = 7`). It replaces a division by a single AND, and it removes the `+ cap` fix for the leftward wrap. It needs the capacity to be a power of two: for capacity 12 the mask would be 11 = 1011 in binary, and 14 & 11 = 1110 & 1011 = 1010 = 10, whereas 14 mod 12 = 2. The doubling rule of this lecture keeps the capacity a power of two when it starts as one; the minimum capacity of 4 in the lab is such a start.

</details>

---

## 5. A queue from two stacks: amortised O(1) again

Suppose the only structure available is a stack (for example a hardware or language feature with push and pop only). A stack reverses order: push 1, 2, 3 and the pops return 3, 2, 1. **Two reversals cancel.** Keep two stacks, `in` and `out`. `enqueue` pushes onto `in`. `dequeue` pops from `out`; if `out` is empty, first **pour** `in` into `out` by popping every element of `in` and pushing it onto `out`, which reverses the order once more, so that the oldest element is now on top. The invariant that makes it correct: **`out` holds the older elements, with the oldest on top, and `in` holds the newer ones, with the newest on top**, so the queue front is the top of `out` if it is non-empty, and otherwise the bottom of `in`.

```mermaid
flowchart LR
    E["enqueue(x)"] --> IN["in stack: newest on top"]
    IN -->|"only when out is empty: pour every element, reversing the order"| OUT["out stack: oldest on top"]
    OUT --> D["dequeue() pops here"]
```

**How to read this diagram.** Elements enter on the left, collect in the `in` stack, and are poured across **only when the `out` stack has run dry**, one pop and one push per element; the oldest element then sits on top of `out` and leaves first. The thing to notice is that each element crosses from `in` to `out` **at most once** in its life, which is the whole reason the pours are affordable.

**Cost.** One pour of k elements costs k transfers (count a pop plus a push as one move); a single `dequeue` can therefore cost the number of queued elements. The script counts it:

```text
B. queue from two stacks (one move = pop from one stack + push on the other)
  n=1000    total moves 1000 (1.00 per element), worst single dequeue 1000 moves
  n=100000  total moves 100000 (1.00 per element), worst single dequeue 100000 moves
  random mix of 1000000 operations: total moves 534785 (0.535 per operation)
```

The worst single `dequeue` moves **all** n elements, but the total over the whole sequence is exactly n: one move per element. **Accounting proof:** charge each `enqueue` 2 coins (1 pays for the push onto `in`, 1 stays on the element), and each `dequeue` 1 coin (the pop from `out`). When a pour moves an element it spends the coin that element carries. No element is moved twice (once it is in `out` it leaves only through `dequeue`), so the coins always cover the moves, and every operation has amortised cost O(1). The same holds for a mixed workload: in the random run of a million operations with a 55% enqueue chance the structure made 0.535 moves per operation, comfortably below one. The repository chapter [01d Stack and Queue, Derivation 1: two stacks make a queue](../../../../02_Data_Structures/01d_Stack_Queue/05_proof_corner_three_derivations_from_first.md#derivation-1-two-stacks-make-a-queue--why-two-reversals-cancel-out) gives the same construction with a potential-function version of the proof; its table counts a pour of k as k + 1 units (a transfer, a pop plus a push, counts as one unit, as above), so read its numbers with that cost model in mind. Its Java sketch matches the logic run above.

**The price is the worst case.** The structure is amortised O(1) but a single `dequeue` is Θ(n). For a system with a hard latency limit, use the circular buffer (amortised too, but you can pre-size it so that nothing is ever copied) or a linked queue (worst-case O(1) per operation).

## 6. Invariants, and how to test a sequence structure

A structure is correct when a short list of facts holds **after every operation**; write them down before the code, and check them mechanically. For the sentinel list they are:

1. every node `n` satisfies `n.next.prev == n` and `n.prev.next == n` (the pointers agree with each other);
2. walking `next` from the sentinel visits exactly `size` nodes and arrives back at the sentinel;
3. the list is empty exactly when `sentinel.next == sentinel`.

`SentinelDeque.consistent()` checks the first two by one walk. For the circular buffer the invariants are: `0 ≤ head < capacity`; `0 ≤ size ≤ capacity`; element i lives in slot `(head + i) mod capacity`; and, with the L02 rules, `capacity` is 4 or `size > capacity/4`. The slots outside the window `[head, head + size)` carry **no meaning**, and for an array of object references they should be set to null on removal, otherwise the buffer keeps dead objects reachable (a memory leak that no test of contents will find; the lab uses `int` so it does not arise).

How do you gain confidence that a hand-written structure obeys its invariants? **Differential testing**: run the same random sequence of operations on your structure and on a trusted one (`java.util.ArrayDeque`, `java.util.ArrayList`) and compare the results after every step. The sentinel deque was checked this way:

```text
100000 random operations against java.util.ArrayDeque, consistent() after each: true
```

Random testing has a blind spot that explains why the Lab 1 grader also contains **directed** tests. A random sequence in which an add and a remove are equally likely is a random walk, and a random walk of a million steps wanders only a few thousand places from where it started (the random walk of L02, Section 4, never reached a resize threshold: **0 copies**). The structure then stays in the part of its state space that is easy, and the resize code, the wrap-around of the head and the full-buffer case, which are exactly where the bugs live, are never executed. The grader therefore (1) runs random sequences in **waves** (long phases that mostly add, then phases that mostly remove) so that sizes cross many thresholds, and (2) adds directed tests: `addFirst` on an empty deque with `head == 0`, filling to *exactly* the capacity, resizing a full buffer that has wrapped, and alternating add and remove on the shrink boundary. Whenever you write a test suite for a structure, list the states where the code takes a different path (empty, one element, exactly full, just past full, wrapped, at a shrink threshold) and make sure a test visits each one.

## 7. Choosing a structure from counted costs

Everything so far can be summarised in one table of **worst-case or amortised cost per operation**, with the Lab 1 structures included:

| Operation | Dynamic array | Singly linked, head + tail | Doubly linked with sentinel | Circular buffer |
| --- | --- | --- | --- | --- |
| `get(i)` | O(1) | Θ(i) | Θ(min(i, n − i)) | O(1) |
| add / remove at the back | amortised O(1) | add O(1), **remove Θ(n)** | O(1) | amortised O(1) |
| add / remove at the front | **Θ(n)** | O(1) | O(1) | amortised O(1) |
| insert or remove next to a node you hold | Θ(n) (shift) | O(1) | O(1) | not applicable |
| insert or remove in the middle by index | Θ(n) | Θ(i) to find, O(1) to link | Θ(min(i, n − i)) to find, O(1) to link | Θ(n) (shift) |
| memory per element | one slot, contiguous | value plus pointer plus node overhead | value plus two pointers plus node overhead | one slot, contiguous, up to 3 unused per element used (the shrink rule) |
| a single operation can be slow? | yes (one resize) | no | no | yes (one resize) |

The memory row is a *qualitative* statement; the byte counts of nodes depend on the JVM and were not measured here.

```mermaid
flowchart TD
    Q1{"Do you need get(i) by index?"}
    Q1 -->|"yes"| Q2{"Do you add or remove at the front?"}
    Q1 -->|"no"| Q3{"Do you hold node references and insert or remove next to them?"}
    Q2 -->|"no"| DA["Dynamic array"]
    Q2 -->|"yes"| CB["Circular buffer"]
    Q3 -->|"yes"| DL["Doubly linked list with a sentinel"]
    Q3 -->|"no"| Q4{"Is a latency spike from a resize unacceptable?"}
    Q4 -->|"yes"| LQ["Linked list, or a circular buffer pre-sized to the maximum"]
    Q4 -->|"no"| CB2["Circular buffer: stack, queue or deque"]
```

**How to read this diagram.** Start at the top with the constraint that eliminates the most: random access by index rules out every linked structure. Then ask about the **front**, because that is the one row where a plain array is Θ(n). The third question is the linked list's real strength, operations next to a node you already hold (cache entries that must move to the front on every hit, the nodes of a graph's edge list, the free list of an allocator). The last question separates the two O(1)-at-both-ends structures by what a single slow operation would cost. The thing to notice is that **the question is never "array or list?" in general**: it is which operations at which positions, in what order of frequency, with what latency budget.

Two practical rules follow. For a stack or a queue where you do not need pointer-level operations, use the **circular buffer** (in Java, `ArrayDeque`): it has fewer allocations and contiguous memory, and the counts above are linear for it. Use a **linked list** when the algorithm *keeps node references*: an LRU cache moves a node to the front of a list on every hit and needs O(1) unlinking from the middle, which calls for a doubly linked list.

---

🔬 **Section Challenge — Choosing**

**Challenge 6 (Calculation):** A queue receives the operations enqueue 1, 2, 3, 4; dequeue; enqueue 5; dequeue, dequeue, dequeue, dequeue. Using the two-stack queue, count the total number of moves (pop-and-push transfers) and say which dequeues trigger a pour.

<details><summary>Answer</summary>

The first `dequeue` finds `out` empty and pours the four elements 1, 2, 3, 4 from `in` into `out` (**4 moves**) and returns 1. `enqueue 5` goes onto `in`. The next three `dequeue`s return 2, 3, 4 from `out` (0 moves). The fourth `dequeue` finds `out` empty and pours the single element 5 (**1 move**) and returns it. The total is **5 moves for 5 enqueues**: each element moved exactly once, and the pours happened at the first and fifth `dequeue`.

</details>

**Challenge 7 (Design):** An editor keeps the last 1,000 undo actions: new actions are added at the end and, when there are 1,000, the oldest is silently dropped from the front; "undo" removes the newest. Choose a structure and justify it with the table.

<details><summary>Answer</summary>

The operations are: add at the back, remove from the back (undo), remove from the **front** (drop the oldest), with a hard cap of 1,000. That is a deque with a fixed bound, and the **circular buffer** fits exactly: all three operations are O(1), no copying happens once the capacity of 1,000 is allocated (so no latency spike), memory is bounded and contiguous, and no node is allocated per action. A dynamic array would pay Θ(n) = 1,000 moves on every drop; a doubly linked list works (worst-case O(1) each) but allocates a node per action. A fixed capacity also removes the empty-versus-full subtlety only if you keep the `size` field: the "full" state is normal here.

</details>

**Challenge 8 (Scenario):** A team implements a job queue with `java.util.LinkedList`, and a profiler shows high allocation and garbage-collection time although the throughput of enqueue and dequeue is O(1). What does the count of the lecture predict, and what would you try?

<details><summary>Answer</summary>

A linked queue performs **one node allocation per enqueue** and leaves one dead node per dequeue, so with 40,000 elements the table counted 40,000 allocations against 14 resizes for the ring (4 → 65,536 is 14 doublings), and the dead nodes are garbage the collector has to trace and free. Every operation is O(1), yet the constant includes an allocation, which the RAM model's "one step" hides. The next experiment is to replace it with an array-based `ArrayDeque`, whose allocations are one per resize, and to compare allocation counts and the collector's time. Whether the end-to-end speed changes is **not verified here**; the allocation count is the prediction the count supports.

</details>

---

## 8. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Queue throughput collapses as the queue grows | Dequeue shifts an array (`ArrayList.remove(0)`) | Count element moves per dequeue; it grows with n | Circular buffer or linked queue |
| `ArrayIndexOutOfBoundsException: -1` in a deque | `(head - 1) % cap` without `+ cap` | A test that calls `addFirst` on a buffer with `head == 0` | `(head - 1 + cap) % cap`, or a power-of-two mask |
| Elements come out in the wrong order only after growth | Resize copied the physical array and kept `head` | A test that resizes a *wrapped* full buffer | Copy in logical order, reset `head` to 0 |
| A full buffer behaves as empty (or the reverse) | `head == tail` used to test both states | A test that fills to exactly the capacity | Keep `size`, or leave one slot unused |
| `removeFirst` on an empty sentinel list "works" and corrupts `size` | The sentinel removed the null check, and with it the empty check | Negative `size`, or `size` wrong after later operations | Explicit `size == 0` guard in every remove and peek |
| A singly linked list's `removeLast` is slow | The predecessor of the tail needs a walk | Count hops; they grow with n | A doubly linked list, or a different end |
| High garbage-collection time with a linked queue | One node allocated per element | Allocation profile | Array-based deque |
| One dequeue takes very long in a two-stack queue | The pour moved the whole `in` stack | Maximum latency per call, not the mean | Accept it, or use a circular buffer or a linked queue |

## 9. Summary

- Choose a sequence structure from **which operations at which positions** you need. A dynamic array has O(1) `get` and amortised O(1) at the **back**, but Θ(n) at the front: the shifting queue made 800 million moves for 40,000 elements.
- A **linked list** pays a pointer per element and gives up random access; it is O(1) only for operations **next to a node you hold**, since finding the node is Θ(i) hops. A **singly** linked list cannot remove at the tail in O(1); a **doubly** linked list can.
- A **sentinel** (a circular list with one dummy node) removes every empty-list and end-of-list special case, at the cost of one explicit emptiness check.
- A **circular buffer** keeps `head` and `size`, and finds element i at slot (head + i) mod capacity. Moving the head left needs `+ capacity` in Java; growth must copy in **logical order**; empty versus full needs a `size` field. With the doubling and quarter-shrink rules of L02, it is amortised O(1) at both ends. Lab 1 builds it.
- A queue from **two stacks** is amortised O(1): each element is poured at most once.
- All of these bounds are counts of moves, hops, allocations and pointer writes, not timings; measure the real machine only to find the constant.

**Next:** L04 starts the dictionary problem: finding an element by *key* rather than by position, and the hash table, which gets expected O(1). It reuses the doubling-and-copying argument you proved here for the rehash step.

## Reading

- algs4 §1.3 *Stacks and Queues* (read before Lab 1).
- ODS Ch 3 *Linked Lists* (read before Exercise 7 of Sheet 1).

Section numbers and chapter titles were checked against each book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the books'.
