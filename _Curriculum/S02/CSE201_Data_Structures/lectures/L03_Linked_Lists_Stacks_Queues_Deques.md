> **Navigation**: [← B2-ADS syllabus](../README.md) · Week 3 · Previous: [L02 Dynamic arrays](L02_Dynamic_Arrays_And_Amortised_Analysis.md) · Lab: [Lab 1](../labs/LAB1_Dynamic_Arrays_And_Deques.md) · Exercises: [Sheet 1](../exercises/SHEET1_Analysis_And_Sequences.md) · Next: [L04](L04_Hashing_Chaining_And_Universal_Hashing.md)

# L03 — Linked Lists, Stacks, Queues and Deques

| | |
| --- | --- |
| **Why this matters** | Every program that buffers work keeps a stack or a queue: the undo history of an editor, a print spooler, the event loop of a browser, breadth-first search. In section 1 a queue on a plain array makes 800 million element moves for 40,000 elements, and the same queue on a circular buffer makes 65,532. This lecture shows the two structures that make the front cheap, and the pointer and index bugs that come with them. |
| **What you can do afterwards** | (1) state which operations of an array, a singly linked list and a doubly linked list are constant time and which are linear, and count them; (2) draw a linked list as boxes and arrows after every single pointer assignment, and show what is lost when two assignments are done in the wrong order; (3) remove every special case from a linked list with a sentinel node; (4) draw a circular buffer with head, tail and contents after each operation, and derive its index arithmetic, including the wrap-around to the left and the empty-versus-full confusion; (5) show that a queue built from two stacks has amortised O(1) operations; (6) choose a structure for a stated workload from counted costs |
| **You need** | L01 (counting, Θ); L02 (dynamic arrays, amortised cost) |
| **Reading** | algs4 §1.3 *Bags, Queues, and Stacks*; ODS Ch 3 *Linked Lists* |
| **Time and route** | About 4.5 hours in three sittings of 90 minutes: Part 1 is sections 1–7 (linked lists), Part 2 is sections 8–12 (stacks, queues and the circular buffer), Part 3 is sections 13–17 (two stacks, testing, choosing). Core path: sections 1 to 5, 7 to 13 and 15. Deep dives: sections 6 and 14. Practice: eight challenges, the self-test, then [Lab 1](../labs/LAB1_Dynamic_Arrays_And_Deques.md), the deque part. |
| **Verified on** | Windows 11, JDK 1.8.0_211, Python 3.13.14. Every table that a program prints, and every count quoted from one, comes from [`ListTrace.java`](../labs/lab1/ListTrace.java), [`RingSteps.java`](../labs/lab1/RingSteps.java), [`RingTrace.java`](../labs/lab1/RingTrace.java), [`SentinelDeque.java`](../labs/lab1/SentinelDeque.java) or [`DequeMeasure.java`](../labs/lab1/DequeMeasure.java) in [`../labs/lab1/`](../labs/lab1/). The other tables, and the numbers derived in the text (the factor 12,000, the 14 doublings, the bound 2m + 2, the coin counts), are worked out by hand. Compile once with `javac -d out *.java` from that folder and run, for example, `java -cp out ListTrace insert`; the command is named in each section. `python check_tables.py L03` in [`../labs/`](../labs/) compares the tables on this page with a fresh run. The statements about the JDK's own classes `LinkedList` and `ArrayDeque` were checked in the JDK 8 source (`src.zip`). Nothing checks the proofs but a reader. |

## Before you start

Three things from earlier are used all the time. Check that you can do the small example in each line.

- **A Java variable of a class type holds a reference.** After `Node b = a;` both names lead to the *same* node, and `b.value = 7` changes what `a.value` reads. Assigning to `b` later (`b = c;`) changes only where `b` leads, not the node.
- **Remainder.** 11 % 4 = 3, and 4 % 4 = 0. In Java −1 % 4 is −1, not 3 (section 11 needs this).
- **Amortised cost (L02).** A sequence of m operations costs at most a · m + b in total, although a single operation can be expensive: an array that starts with 4 slots and doubles copies 4 + 8 + 16 = 28 elements in its first 20 appends, all of them in 3 of the 20.

## The big picture

```mermaid
flowchart LR
    A["Dynamic array: the front is slow"] --> B{"Keep one block of memory?"}
    B -->|"no: one node per element"| C["Linked list: the order of pointer assignments matters"]
    C --> D["Sentinel: no special cases"]
    B -->|"yes: move a marker, not the elements"| E["Circular buffer: index arithmetic"]
    E --> F["Wrap-around, full or empty, growth"]
    D --> G["Stack, queue, deque: promises that both can keep"]
    F --> G
    G --> H["Choose by counted costs"]
```

**How to read this diagram.** Start on the left with the problem of L02's array. The question in the middle splits the lecture: the upper branch gives up the single block (Part 1), the lower branch keeps it and moves only the index of the front (Part 2). Both branches meet in the three promises (stack, queue, deque), and the last box is the choice of section 15. Part 3 also builds a queue from two stacks and shows how to test these structures.

**Three questions lead through the lecture.** How can the front become as cheap as the back without moving elements? What exactly goes wrong in pointer assignments and index arithmetic, and how do you see it? Which structure fits a given workload?

**The whole lecture in a few sentences.** A dynamic array is bad at the front: every element must move. There are two ways out. A linked list gives every element its own box with an arrow to the next, so that changing the ends moves nothing, but each change is a few pointer assignments whose order matters, and finding a box in the middle costs a walk. A circular buffer keeps the array and moves only a marker (`head`) along it, wrapping around at the ends; its traps are the arithmetic at the wrap, and the question of whether a full buffer is empty. Stacks, queues and deques are the *promises* (last in first out, first in first out, both ends), and either structure can keep them.

---

# Part 1 — Linked lists

## 1. Work at both ends

**The situation.** The dynamic array of L02 is excellent at three things: reading `a[i]` in one step, appending at the end in amortised O(1), and removing from the end in amortised O(1). Many programs need something else:

| Program | What it does |
| --- | --- |
| a browser's undo history | pushes and pops at one end |
| a print spooler, a network buffer | adds at one end, takes from the **other** |
| a sliding window over a stream | adds at the back, drops from the front |
| a work-stealing scheduler | takes from both ends |

The three shapes have names. A **stack** is last in, first out. A **queue** is first in, first out. A **deque** (double-ended queue) allows adding and removing at both ends.

**Before.** What does a dynamic array charge for each position, for n elements?

| Operation | Dynamic array | Why |
| --- | --- | --- |
| `get(i)`, `set(i, x)` | 1 step | the address is base + i |
| append / remove at the **end** | amortised O(1) | L02 |
| insert / remove at the **front** | **Θ(n)** | every element shifts one slot |
| insert / remove in the middle at position i | Θ(n − i) | the elements after i shift |

The expensive row is the front. Picture a queue stored as an array, where `dequeue` removes slot 0 and shifts the rest one place to the left: with 4 elements the removal moves 3, with 1,000 elements it moves 999.

**Do it.** `java -cp out DequeMeasure` runs n enqueues followed by n dequeues on three queue implementations (an array that shifts, the circular buffer of section 9, called *ring* in the table, and a linked list) and counts element **moves** (an array element copied to another slot) and, for the linked version, node allocations and pointer writes:

| n | shift: moves | ring: moves | linked: allocations / pointer writes |
| --- | --- | --- | --- |
| 1000 | 500520 | 1020 | 1000 / 3001 |
| 10000 | 50011380 | 16380 | 10000 / 30001 |
| 40000 | 800045532 | 65532 | 40000 / 120001 |

**What happened?** The "shift" column is quadratic: multiply n by 10 and the moves grow about 100-fold (500,520 → 50,011,380). The sum is the familiar (n − 1) + (n − 2) + … = n(n − 1)/2 from L01 (for n = 1,000 it is 499,500; the other 1,020 moves come from growing the array, 4 + 8 + … + 512). The other two columns are linear. The **ring** needs only the copies of the growth rule of L02 (1,020 for n = 1,000), and the **linked** queue needs one allocation and three pointer writes per element (two to enqueue, one to dequeue, and one more to clear `tail` at the very end: 3n + 1).

The rest of the lecture explains these two linear solutions and when to prefer each.

## 2. A linked list: one box per element

**The situation.** The array keeps its elements side by side in one block, and that is why inserting at the front moves them all. So give the idea up: let every element live in a box of its own, anywhere in memory, and let each box say where the next one is.

**The name.** Such a box is a **node**. It holds a value and a reference (a **pointer**) to the next node. The list is reached through a reference to its first node, the **head**. A doubly linked list has a second pointer in each node, to the **previous** node.

```mermaid
flowchart LR
    H(("head")) --> A["3"] --> B["8"] --> C["5"] --> N(("null"))
```

**How to read this diagram.** The round box on the left is the variable `head`. Each square is a node with its value; each arrow is the node's `next` pointer. The last node points to null, which means "no next node". Reading the list means following the arrows from the head.

**What does it cost?** A **hop** is one step along a pointer, from a node to its `next` (or `prev`). Let n be the length, and assume we hold references to the **head** (and optionally the **tail**, the last node):

| Operation | Singly, head only | Singly, head + tail | Doubly, head + tail |
| --- | --- | --- | --- |
| `addFirst` | O(1) | O(1) | O(1) |
| `removeFirst` | O(1) | O(1) | O(1) |
| `addLast` | Θ(n) hops to find the end | O(1) | O(1) |
| `removeLast` | Θ(n) | **Θ(n)**: the new tail is the *predecessor* of the old tail, which only a walk from the head can find | O(1) |
| `get(i)` | Θ(i) hops | Θ(i) | Θ(min(i, n − i)) hops, from the nearer end |
| remove the node you hold itself | Θ(i): a walk to its predecessor | Θ(i) | O(1) |
| insert after a node you hold, or remove the node after it | O(1) | O(1) | O(1) |

The next four sections show where the O(1) entries come from, one pointer assignment at a time, and where the Θ(n) entries come from.

## 3. Insert after a node you hold: two assignments, and their order

**The situation.** The list is A → C. We hold a reference `p` to node A, and we want to put a new node B between A and C.

**Before.**

```mermaid
flowchart LR
    H(("head")) --> A["A"]
    A -->|"next"| C["C"]
    C -->|"next"| N(("null"))
    B["B (new, not linked yet)"]
```

**How to read this diagram.** The list is A then C. Node B exists but nothing points to it and it points to nothing.

**Do it in the right order.** `java -cp out ListTrace insertsingly` prints the chain from the head after each assignment, and the nodes that the chain no longer reaches:

| after this statement | chain from the head A | nodes the chain misses | B.next |
| --- | --- | --- | --- |
| before: B is not linked in | A -> C -> null | B | null |
| `B.next = A.next` | A -> C -> null | B | C |
| `A.next = B` | A -> B -> C -> null | none | C |

**Step 1, `B.next = A.next`.** The new node learns where its successor is: B points at C. Nothing in the list has changed yet, so a reader walking the list sees nothing odd.

```mermaid
flowchart LR
    H(("head")) --> A["A"]
    A -->|"next"| C["C"]
    C -->|"next"| N(("null"))
    B["B"] -->|"next (new)"| C
```

**How to read this diagram.** B now has an arrow to C. The arrow from A to C is still there, so the list as seen from the head is still A, C.

**Step 2, `A.next = B`.** Now A points at B instead of at C.

```mermaid
flowchart LR
    H(("head")) --> A["A"]
    A -->|"next (changed)"| B["B"]
    B -->|"next"| C["C"]
    C -->|"next"| N(("null"))
```

**How to read this diagram.** A's arrow was moved from C to B. The list is A, B, C, and nothing is lost.

**What happened?** Two assignments, no element moved. That is why "insert next to a node you hold" is O(1).

**Now the same two assignments in the wrong order.** First `A.next = B`, then `B.next = A.next`. `java -cp out ListTrace insertsinglywrong`:

| after this statement | chain from the head A | nodes the chain misses | B.next |
| --- | --- | --- | --- |
| before: B is not linked in | A -> C -> null | B | null |
| `A.next = B` | A -> B -> null | C | null |
| `B.next = A.next`  (A.next is B by now) | A -> B -> B -> ... (goes round in a loop) | C | B |

```mermaid
flowchart LR
    H(("head")) --> A["A"]
    A -->|"next (changed)"| B["B"]
    C["C (lost)"] -->|"next"| N(("null"))
```

**How to read this diagram.** This is the state after the first wrong statement. A points at B, and B has no next. C still points to null, but **nothing points to C any more**: the only arrow that led to C was A's old `next`, and we overwrote it.

```mermaid
flowchart LR
    H(("head")) --> A["A"]
    A -->|"next"| B["B"]
    B -->|"next (new, wrong)"| B
    C["C (lost)"] -->|"next"| N(("null"))
```

**How to read this diagram.** The second wrong statement copied "A.next" into B.next, but A.next was B by then, so B points at itself. A walk from the head goes A, B, B, B, … for ever, and C cannot be reached at all.

**The name.** A node that no pointer leads to is **lost** (in Java the garbage collector may then reclaim it; in C nothing frees it for you, and it becomes a memory leak). The actual problem is not that a pointer is wrong. It is that the old value of `A.next` was the *only* place that remembered where C was, and we overwrote it before copying it.

**The rule.** First give the new node all the pointers it needs (copying them from the existing nodes), and only then change the existing nodes. Always write the pointers of the *new* node first, or save the old pointer in a local variable first, as `q = p.next` does in section 7.

**What people mix up.** The right and the wrong order both consist of the same two statements, and both compile and run. The wrong order does not crash at the insert: the damage appears later, in some other part of the program, when a loop never ends or an element is missing.

## 4. Remove a node

**The situation.** The list is A → B → C, and we want to remove B. We hold A.

**Do it in the right order.** `java -cp out ListTrace removeright`:

| after this statement | chain from the head A | nodes the chain misses |
| --- | --- | --- |
| before: remove B | A -> B -> C -> null | none |
| `A.next = B.next`  (one statement) | A -> C -> null | B |
| `B.next = null`  (afterwards, so that B no longer holds on to C) | A -> C -> null | B |

One statement does the removal: A takes over B's `next`. B can no longer be reached from the head (it is the "lost" node, but this time on purpose). Clearing `B.next` afterwards is optional housekeeping.

**The same statements in the wrong order.** `java -cp out ListTrace removewrong`:

| after this statement | chain from the head A | nodes the chain misses |
| --- | --- | --- |
| before: remove B | A -> B -> C -> null | none |
| `B.next = null`  (cleaning up B first) | A -> B -> null | C |
| `A.next = B.next`  (B.next is null by now) | A -> null | B, C |

```mermaid
flowchart LR
    H(("head")) --> A["A"]
    A -->|"next"| B["B"]
    B -->|"next (cleared first)"| N(("null"))
    C["C (lost)"] --> N
```

**How to read this diagram.** Clearing B's pointer first throws away the only arrow that led to C. The statement that follows, `A.next = B.next`, then copies null into A, so the list is only A, and both B and C are gone.

**In short:** with pointers, the order of assignments is part of the algorithm; before you overwrite a pointer, make sure its old value has been copied somewhere.

## 5. The one-way street, and the second pointer

**The situation.** A singly linked list has head and tail pointers, and 1,000 nodes. `removeLast` must remove the last node. The new tail is the node *before* the old tail. How does the list find it?

**Do it.** A singly linked node knows only its successor, so the only way to find the predecessor of the tail is to walk from the head. `java -cp out ListTrace singlytail`:

| Operation | Hops | Pointer writes |
| --- | --- | --- |
| singly linked, `removeLast`, 1000 nodes | 998 (from n1 to n999) | 1 to make n999 the tail, 1 to clear its `next` |
| singly linked, `addLast` | 0 | 2 (`tail.next = new; tail = new`) |
| doubly linked, `removeLast` | 0 (`tail.prev` is the node before) | 2 |

**What happened?** The singly linked list has a one-way street: it cannot go backwards, so `removeLast` pays a full traversal, even with a tail pointer. The doubly linked list buys O(1) there with a second pointer per node. The asymmetry is the argument for the second pointer.

## 6. Insert in the middle: finding the place costs the walk

**The situation.** The last row of the cost table in section 2 said that inserting next to a node you hold is O(1). The qualification is the whole story: *finding* the node costs Θ(i) hops.

**Do it.** `DequeMeasure` part C inserts 5,000 values at random positions into a sequence that starts with 5,000 elements, once with an array and once with a doubly linked list that walks from the nearer end:

| Structure | Cost of 5,000 inserts |
| --- | --- |
| array | 18,422,177 element moves |
| doubly linked list | 9,416,781 hops to find the places, plus 20,000 pointer writes to link |

**What happened?** The O(1) link step shrinks to a rounding error (20,000 pointer writes), but the walk to the right place costs 9.4 million hops, about half the array's 18.4 million moves. Both are Θ(n) per insertion. The linked list is not asymptotically better for "insert at a position", only for "insert at a position you are already holding".

Part D of the same program (20,000 insertions at the front, then 20,000 `removeLast`) shows the other side: a plain array needs 199,990,000 moves for the insertions at index 0, a doubly linked list 120,000 pointer writes.

**What the RAM model hides.** Each hop is a pointer dereference to a node that may be anywhere in memory, whereas each array move touches the next cell of a block. The RAM model counts them as equal, real caches do not (L01, section 2). **Not verified here:** the wall-clock ratio.

## 7. Sentinels: removing the special cases

**The situation.** Write `addFirst` and `removeFirst` for a plain doubly linked list with `head` and `tail` fields. How many cases are there?

| State of the list | What `addFirst` must do | What `removeFirst` must do |
| --- | --- | --- |
| empty (`head` is null) | the new node becomes both head and tail | not possible |
| one node (`head == tail`) | link before the head | clear both head and tail |
| several nodes | link before the head | move the head one step |

Every operation tests for these states, and every test is a place to forget a pointer.

**The idea.** Add **one extra node that holds no element and is always present**, the **sentinel**, and link everything in a *circle* with it. An empty list is a sentinel whose `prev` and `next` both point to itself. The first element is `sentinel.next`, the last is `sentinel.prev`.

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

**How to read this diagram.** The circle is a list of three elements (3, 8, 5) with the sentinel closing the ring. Follow the `next` arrows clockwise from the sentinel to visit the elements front to back, and the `prev` arrows the other way for back to front. Every node, including the sentinel, has both a predecessor and a successor, so no pointer is null.

**Insert, one assignment at a time.** The list is S, A, C (the sentinel and two elements); we link B between A and C. `p` is A, `n` is B, `q` is C. `java -cp out ListTrace insert`:

| after this statement | the new node B | its neighbours | forward chain from S (next) | backward chain from S (prev) | nodes the forward chain misses |
| --- | --- | --- | --- | --- | --- |
| before: B is not linked in | B.prev = null, B.next = null | A.next = C, C.prev = A | S -> A -> C -> S | S -> C -> A -> S | B |
| `q = p.next`  (q is C; nothing changes in the list) | B.prev = null, B.next = null | A.next = C, C.prev = A | S -> A -> C -> S | S -> C -> A -> S | B |
| `n.prev = p` | B.prev = A, B.next = null | A.next = C, C.prev = A | S -> A -> C -> S | S -> C -> A -> S | B |
| `n.next = q` | B.prev = A, B.next = C | A.next = C, C.prev = A | S -> A -> C -> S | S -> C -> A -> S | B |
| `p.next = n` | B.prev = A, B.next = C | A.next = B, C.prev = A | S -> A -> B -> C -> S | S -> C -> A -> S | none |
| `q.prev = n` | B.prev = A, B.next = C | A.next = B, C.prev = B | S -> A -> B -> C -> S | S -> C -> B -> A -> S | none |

**What happened?** The first three statements prepare the new node and change nothing the list can see. `p.next = n` makes B visible in the forward direction, and `q.prev = n` makes it visible in the backward direction. Between those two statements the list is inconsistent for a moment (forward chain has B, backward chain does not), which is why a program with several threads needs a lock here (outside this course). The four writes are the same for any position, including the ends: at the end of the list q is just the sentinel.

**The same insertion written carelessly:** link first (`p.next = n`) and never save `q` (`java -cp out ListTrace insertwrong`):

| after this statement | the new node B | its neighbours | forward chain from S (next) | backward chain from S (prev) | nodes the forward chain misses |
| --- | --- | --- | --- | --- | --- |
| before: B is not linked in | B.prev = null, B.next = null | A.next = C, C.prev = A | S -> A -> C -> S | S -> C -> A -> S | B |
| `p.next = n` | B.prev = null, B.next = null | A.next = B, C.prev = A | S -> A -> B -> null | S -> C -> A -> S | C |
| `n.next = p.next`  (p.next is B by now) | B.prev = null, B.next = B | A.next = B, C.prev = A | S -> A -> B -> B -> ... (goes round in a loop) | S -> C -> A -> S | C |
| `n.prev = p` | B.prev = A, B.next = B | A.next = B, C.prev = A | S -> A -> B -> B -> ... (goes round in a loop) | S -> C -> A -> S | C |
| `n.next.prev = n`  (n.next is B itself) | B.prev = B, B.next = B | A.next = B, C.prev = A | S -> A -> B -> B -> ... (goes round in a loop) | S -> C -> A -> S | C |

The forward chain loops at B and loses C, while the backward chain still shows C: the two directions now disagree. This is the same mistake as in section 3, with more pointers to ruin.

**The code.** The whole deque is a compile-checked class ([`SentinelDeque.java`](../labs/lab1/SentinelDeque.java)); read the two private methods, which contain all the pointer logic:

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

All four end operations are the same two private methods applied to different nodes. That is the entire benefit of the sentinel. `java -cp out SentinelDeque` runs the class (its method `consistent()` walks the list once and checks that the `next` and `prev` pointers agree; section 14 says exactly what it checks):

| Step | Result |
| --- | --- |
| new empty deque | `[]`, size 0 |
| `addLast(1)`, `addLast(2)`, `addFirst(0)`, `addLast(3)` | `[0, 1, 2, 3]`, size 4, pointer writes 16 |
| `removeFirst()` returns 0, `removeLast()` returns 3 | `[1, 2]`, pointer writes 20 |
| two more `removeFirst()` | `[]`, size 0 |
| `removeFirst()` on the empty deque | `NoSuchElementException(empty)` |
| `addFirst(9)` | `[9]`, `consistent()` is true |
| 100000 random operations against `java.util.ArrayDeque`, `consistent()` after each | true |

**Check the counts against the code:** four insertions at 4 writes each give 16, two removals at 2 writes each give 4 more, total 20.

**The one place where the sentinel does not help.** On an empty list `sentinel.next` is the sentinel itself, and unlinking it corrupts the structure instead of failing. We removed the guard `if (size == 0) throw …` in a copy of the class and ran it (`java -cp out ListTrace noguard`; the copy returns the sentinel's name, `SentinelDeque` would return its unused value 0):

| step | list | size | consistent() |
| --- | --- | --- | --- |
| new empty deque | [] | 0 | true |
| `removeFirst()` without the guard returns "S" (the sentinel's own name) | [] | -1 | false |
| `addLast(X)` | [X] | 0 | false |

**What happened?** Nothing crashed, but `size` is now −1, the structure lies about its length, and after the next `addLast` the list holds one element while `size` says 0. A plain linked list would have thrown a `NullPointerException` at the cause. The sentinel removes the null checks, so **the emptiness check must be explicit**.

The repository chapter [01c Linked List, Derivation 3: the sentinel node trick](../../../../02_Data_Structures/01c_LinkedList/04_proof_corner_three_derivations_from_first.md#derivation-3-the-sentinel-node-trick--why-it-eliminates-edge-cases) makes the same argument for the singly linked case (its code blocks are fragments and were not compiled). The JDK's own `java.util.LinkedList` does *not* use a sentinel: it keeps the fields `first` and `last` and tests them for null (checked in `java/util/LinkedList.java` of the JDK 8 source).

**In short:** a linked list is O(1) only next to a node you hold; a singly linked list cannot go back; and a sentinel makes the four pointer writes the same everywhere.

---

🔬 **Section Challenge — Linked lists**

**Challenge 1 (Calculation):** A singly linked list has head and tail pointers and 1,000 nodes. How many hops does `removeLast` need, and how many does `addLast` need? What does a doubly linked list need for each?

<details><summary>Answer</summary>

`removeLast` must reach the **second-to-last** node (the tail's predecessor) to set its `next` to null and make it the new tail; starting from the head that takes **998 hops** (node 1 is the head, node 999 is the one before the tail; `java -cp out ListTrace singlytail` prints 998). `addLast` needs 0 hops: the tail pointer gives the end directly (two pointer writes). The doubly linked list needs 0 hops for both, because `tail.prev` is the predecessor (two pointer writes for the removal).

</details>

**Challenge 2 (Debug):** In `SentinelDeque`, a developer deletes the `if (size == 0) throw ...` line from `removeFirst`. What happens when the list is empty, and why is it worse than a `NullPointerException`?

<details><summary>Answer</summary>

On an empty list `sentinel.next` is the sentinel, so `unlink(sentinel)` runs: `sentinel.prev.next = sentinel.next` sets the sentinel's `next` to itself (no change) and the same for `prev`, so the **pointers survive unchanged**, but `size--` makes the size **−1**, and the call returns the sentinel's unused `value` (0) as if it were an element. The last table of section 7 shows the result: `consistent()` is false, and after a later `addLast` the list holds one element while `size` says 0. Nothing crashes; the structure silently lies, and the error shows up later, far from its cause. The sentinel removes the null checks, so the emptiness check must be explicit.

</details>

---

# Part 2 — Stacks, queues, deques, and the circular buffer

## 8. The promise and the layout are two different things

**The situation.** "Stack", "queue" and "deque" say what comes out in which order. They do not say how the elements are stored. They are **interfaces** (abstract data types): they promise behaviour, not layout.

| Type | Operations | Order | Typical use |
| --- | --- | --- | --- |
| Stack | `push`, `pop`, `peek` | last in, first out | undo, expression evaluation, the call stack, depth-first search |
| Queue | `enqueue`, `dequeue`, `peek` | first in, first out | job scheduling, buffering, breadth-first search |
| Deque | `addFirst`, `addLast`, `removeFirst`, `removeLast`, peeks | both ends | sliding windows, work stealing, a stack and a queue in one |

Each can be built on either layout, and the counted costs decide:

- **Stack on a dynamic array** (top = the last element): `push` and `pop` are append and removeLast, amortised O(1), with the L02 caveat that one `push` can copy n elements. **Stack on a singly linked list** (top = head): `push` and `pop` are `addFirst` and `removeFirst`, **worst-case** O(1) each (no resize ever), at the price of one node allocation per push.
- **Queue on a singly linked list** (enqueue at the tail, dequeue at the head): worst-case O(1) each (the third column of the table in section 1). **Queue on a plain array that shifts:** Θ(n) per dequeue, the 800-million-move column. **Queue on a circular buffer:** amortised O(1), no node per element, and it needs the idea of the next section.
- **Deque:** the doubly linked list does all four end operations in worst-case O(1). The **circular buffer** does the same in amortised O(1) and keeps the elements contiguous, so `get(i)` is O(1) too, which no linked structure can offer. That is why the JDK's `ArrayDeque` is the usual choice for both stack and queue use. Its documentation calls it a resizable-array implementation, and in the JDK 8 source its `head` moves around the array with the index arithmetic of section 9, using a mask instead of `%`. It differs in three details: it keeps `head` and `tail` instead of `size`; it grows as soon as it becomes full, so one slot is always free (the second repair of section 10); and it never shrinks, with a smallest capacity of 8. The documentation also says that it is likely to be faster than `LinkedList` used as a queue; that speed claim was **not measured here**.

## 9. The circular buffer: move a marker, not the elements

**The situation.** The shift queue is slow because removing the front **moves everything**. So do not move anything: instead of keeping the front at slot 0, remember where it is. The queue is a window that slides along the array, and when the window would run off the end it **wraps around** to slot 0, as if the array were a ring.

**Three facts define the structure.**

| Name | Meaning |
| --- | --- |
| `head` | the slot of the first element (the front) |
| `size` | how many elements it holds |
| the slot of the element with **logical** index i (0 = front) | **(head + i) mod capacity** |

The **tail** (the next free slot, where `addLast` writes) is the slot of logical index `size`: (head + size) mod capacity.

**From these facts every operation follows:**

| Operation | Code | What it does |
| --- | --- | --- |
| `addLast(x)` | `data[(head + size) % cap] = x; size++` | write into the next free slot |
| `removeFirst()` | `x = data[head]; head = (head + 1) % cap; size--` | move the marker right |
| `addFirst(x)` | `head = (head - 1 + cap) % cap; data[head] = x; size++` | move the marker left, then write |
| `removeLast()` | `x = data[(head + size - 1) % cap]; size--` | forget the last slot |
| `get(i)` | `data[(head + i) % cap]` | the formula above |

**Do it, with capacity 4.** The table shows head, tail (the next free slot), size and the physical cells after each operation. `java -cp out RingSteps wrap`. The last two columns are explained in section 10; ignore them for now:

| operation | head | tail = (head + size) % 4 | size | cells (physical slots 0 to 3) | contents front to back | the test head == tail | what size says |
| --- | --- | --- | --- | --- | --- | --- | --- |
| start | 0 | 0 | 0 | [_ _ _ _] | (empty) | head == tail is true (is it empty or full?) | empty |
| addLast(A) | 0 | 1 | 1 | [A _ _ _] | A | head == tail is false | neither |
| addLast(B) | 0 | 2 | 2 | [A B _ _] | A B | head == tail is false | neither |
| addLast(C) | 0 | 3 | 3 | [A B C _] | A B C | head == tail is false | neither |
| removeFirst() | 1 | 3 | 2 | [_ B C _] | B C | head == tail is false | neither |
| removeFirst() | 2 | 3 | 1 | [_ _ C _] | C | head == tail is false | neither |
| addLast(D) | 2 | 0 | 2 | [_ _ C D] | C D | head == tail is false | neither |
| addLast(E) | 2 | 1 | 3 | [E _ C D] | C D E | head == tail is false | neither |
| addLast(F) | 2 | 2 | 4 | [E F C D] | C D E F | head == tail is true (is it empty or full?) | FULL |
| removeFirst() | 3 | 2 | 3 | [E F _ D] | D E F | head == tail is false | neither |
| removeFirst() | 0 | 2 | 2 | [E F _ _] | E F | head == tail is false | neither |
| removeFirst() | 1 | 2 | 1 | [_ F _ _] | F | head == tail is false | neither |
| removeFirst() | 2 | 2 | 0 | [_ _ _ _] | (empty) | head == tail is true (is it empty or full?) | empty |

**What happened, step by step.**

- After `addLast(C)` the tail is at slot 3 (the last slot).
- `removeFirst()` twice moved only `head`, from 0 to 2, and moved no element.
- `addLast(D)` wrote into slot 3, and the tail became (2 + 2) % 4 = **0**: the tail has **wrapped around** to the left end of the array while the head is still at 2.
- `addLast(E)` went into slot 0, `addLast(F)` into slot 1. Look at the column "contents front to back": C D E F. The physical order [E F C D] is the logical order rotated by `head`.
- Later removals moved the head to 3, then to (3 + 1) % 4 = **0**: the head wrapped as well.

**The name.** This is a **circular buffer** (also *ring buffer*).

**The longer trace, capacity 8.** [`RingTrace.java`](../labs/lab1/RingTrace.java) runs 18 operations (19 rows with the start) on a buffer of capacity 8, including the moments at which the tail wraps (after `addLast(H)`, next free slot 0) and the head wraps to the left (the last row). `java -cp out RingTrace`:

| operation | head | size | next free slot | cells |
| --- | --- | --- | --- | --- |
| `start` | 0 | 0 | 0 | [_ _ _ _ _ _ _ _] |
| `addLast(A)` | 0 | 1 | 1 | [A _ _ _ _ _ _ _] |
| `addLast(B)` | 0 | 2 | 2 | [A B _ _ _ _ _ _] |
| `addLast(C)` | 0 | 3 | 3 | [A B C _ _ _ _ _] |
| `removeFirst()` | 1 | 2 | 3 | [_ B C _ _ _ _ _] |
| `removeFirst()` | 2 | 1 | 3 | [_ _ C _ _ _ _ _] |
| `addLast(D)` | 2 | 2 | 4 | [_ _ C D _ _ _ _] |
| `addLast(E)` | 2 | 3 | 5 | [_ _ C D E _ _ _] |
| `addLast(F)` | 2 | 4 | 6 | [_ _ C D E F _ _] |
| `addLast(G)` | 2 | 5 | 7 | [_ _ C D E F G _] |
| `addLast(H)` | 2 | 6 | 0 | [_ _ C D E F G H] |
| `addLast(I)` | 2 | 7 | 1 | [I _ C D E F G H] |
| `addLast(J)` | 2 | 8 | 2 | [I J C D E F G H] |
| `removeLast()` | 2 | 7 | 1 | [I _ C D E F G H] |
| `addFirst(Z)` | 1 | 8 | 1 | [I Z C D E F G H] |
| `removeLast()` | 1 | 7 | 0 | [_ Z C D E F G H] |
| `addFirst(Y)` | 0 | 8 | 0 | [Y Z C D E F G H] |
| `removeLast()` | 0 | 7 | 7 | [Y Z C D E F G _] |
| `addFirst(X)` | 7 | 8 | 7 | [Y Z C D E F G X] |

After `addLast(H)` the logical order, front to back, is C D E F G H (element i is at slot (head + i) % capacity).

```mermaid
flowchart LR
    subgraph ring["physical array, capacity 8, head = 7, size = 8"]
        direction LR
        s0["slot 0: Y"] --- s1["slot 1: Z"] --- s2["slot 2: C"] --- s3["slot 3: D"] --- s4["slot 4: E"] --- s5["slot 5: F"] --- s6["slot 6: G"] --- s7["slot 7: X"]
    end
    L["logical order, front to back: X (slot 7), Y (0), Z (1), C (2), D (3), E (4), F (5), G (6)"]
    ring --> L
```

**How to read this diagram.** The top row is the physical array exactly as the last row of the trace printed it. The bottom box is the order a reader of the deque sees: it starts at the **head slot (7)**, continues to slot 0 (the wrap), and goes on through slot 6, visiting each slot once. The two orders differ only by a rotation, and the mapping between them is the single formula (head + i) mod capacity.

**In short:** the contents of the buffer are a window of `size` slots starting at `head`; the window may wrap around the end of the array.

## 10. Full or empty? The confusion in `head == tail`

**The situation.** A common first version of a ring buffer keeps `head` and `tail` and no `size`. Then "empty" is `head == tail`. Look at the second-to-last column of the table of section 9.

**Before.** In the first row (start, empty) head = tail = 0, so `head == tail` is true. In the row after `addLast(F)` the buffer holds C D E F, **four elements in four slots**, and again head = tail = 2: `head == tail` is true as well. The same test says "empty" for an empty buffer and for a full one.

**Do it again with the simplest case.** `java -cp out RingSteps fullempty`:

| operation | head | tail = (head + size) % 4 | size | cells (physical slots 0 to 3) | contents front to back | the test head == tail | what size says |
| --- | --- | --- | --- | --- | --- | --- | --- |
| start | 0 | 0 | 0 | [_ _ _ _] | (empty) | head == tail is true (is it empty or full?) | empty |
| addLast(A) | 0 | 1 | 1 | [A _ _ _] | A | head == tail is false | neither |
| addLast(B) | 0 | 2 | 2 | [A B _ _] | A B | head == tail is false | neither |
| addLast(C) | 0 | 3 | 3 | [A B C _] | A B C | head == tail is false | neither |
| addLast(D) | 0 | 0 | 4 | [A B C D] | A B C D | head == tail is true (is it empty or full?) | FULL |
| removeFirst() | 1 | 0 | 3 | [_ B C D] | B C D | head == tail is false | neither |
| removeFirst() | 2 | 0 | 2 | [_ _ C D] | C D | head == tail is false | neither |
| removeFirst() | 3 | 0 | 1 | [_ _ _ D] | D | head == tail is false | neither |
| removeFirst() | 0 | 0 | 0 | [_ _ _ _] | (empty) | head == tail is true (is it empty or full?) | empty |

**What happened?** Fill the buffer with four elements: head = 0 and tail = (0 + 4) % 4 = 0. Remove all four: head = 0 and tail = 0. The two completely different states look the same to the test. The **fourth** `addLast` of the fill is what causes it: the tail catches up with the head.

**Three standard repairs.**

| Repair | How | Price |
| --- | --- | --- |
| keep a separate `size` | `size == 0` is empty, `size == capacity` is full | one more field (used here and by the Lab 1 reference) |
| waste one slot | never let the buffer hold `capacity` elements; "full" means `size == capacity − 1`, so `head == tail` can only mean empty | one slot unused |
| keep a full flag | a boolean set when the buffer becomes full, cleared on removal | one more field, more code |

The `size` field is the simplest and wastes nothing. The repository chapter lists the same hazard under [Break 5 — circular buffer head == tail ambiguity](../../../../02_Data_Structures/01d_Stack_Queue/05_proof_corner_three_derivations_from_first.md#break-5--circular-buffer-head--tail-ambiguity).

## 11. Moving left: the remainder of a negative number

**The situation.** `addFirst` moves `head` one slot to the left. If `head` is 0, the new head should be the last slot, capacity − 1. What does the obvious formula `(head - 1) % cap` give?

**Do it.** `java -cp out RingSteps leftwrap` prints first what Java computes:

```text
Java: -1 % 4 = -1;  (-1 + 4) % 4 = 3;  -1 & 3 = 3
```

In Java the remainder takes the sign of the dividend, so `(0 - 1) % 4` is **−1**, not 3, and `data[-1] = x` throws `ArrayIndexOutOfBoundsException: -1`. Adding `cap` first gives a number that is not negative, and the remainder is then right. Then the program traces a buffer in which the head moves left across slot 0:

| operation | head | tail = (head + size) % 4 | size | cells (physical slots 0 to 3) | contents front to back | the test head == tail | what size says |
| --- | --- | --- | --- | --- | --- | --- | --- |
| start | 0 | 0 | 0 | [_ _ _ _] | (empty) | head == tail is true (is it empty or full?) | empty |
| addLast(A) | 0 | 1 | 1 | [A _ _ _] | A | head == tail is false | neither |
| addLast(B) | 0 | 2 | 2 | [A B _ _] | A B | head == tail is false | neither |
| addFirst(Z) | 3 | 2 | 3 | [A B _ Z] | Z A B | head == tail is false | neither |
| addFirst(Y) | 2 | 2 | 4 | [A B Y Z] | Y Z A B | head == tail is true (is it empty or full?) | FULL |
| removeLast() | 2 | 1 | 3 | [A _ Y Z] | Y Z A | head == tail is false | neither |
| addFirst(X) | 1 | 1 | 4 | [A X Y Z] | X Y Z A | head == tail is true (is it empty or full?) | FULL |

**What happened?** `addFirst(Z)` took the head from 0 to 3: the leftward wrap, computed as (0 − 1 + 4) % 4. Z sits in the last physical slot, and in the logical order it is first. Again the full buffer (rows `addFirst(Y)` and `addFirst(X)`) shows `head == tail` true.

**Three ways to write it:** `(head - 1 + cap) % cap`; or a power-of-two capacity with the mask `(head - 1) & (cap - 1)`, which gives the non-negative remainder (the floor modulo) for negative numbers too (the output shows `-1 & 3 = 3`); or an `if (head == 0) head = cap - 1; else head--`.

**What people mix up.** The bug hides from every test that never calls `addFirst` while the head is at slot 0: tests that use only `addLast` and `removeFirst` never move the head left.

## 12. Growing a buffer that has wrapped

**The situation.** The buffer is full and an `addLast` arrives. L02's rule: allocate a buffer of twice the capacity and copy. But the buffer has wrapped.

**Before.** Capacity 4, after A B C D were added, two removals, and E F added: head = 2, size = 4, cells `[E F C D]`, contents front to back C D E F.

**Two ways to copy.** `java -cp out RingSteps resize`:

| way of resizing to capacity 8 | new cells | head | contents front to back, read with (head + i) % 8 |
| --- | --- | --- | --- |
| copy the physical array, keep head | [E F C D _ _ _ _] | 2 | C D _ _ |
| copy in logical order, set head = 0 | [C D E F _ _ _ _] | 0 | C D E F |

**What happened?** A straight copy of the physical array keeps E and F *before* C and D, and the new buffer has free slots after D. Read with the old `head`, the new buffer shows C, D and then two unused slots: E and F are lost from view. The correct way is to copy the elements in **logical order** (the run from `head` to the end of the old array first, then the wrapped run from slot 0) into slots 0 … size − 1 of the new array, and to set `head = 0`. This is the classic bug of the lab; Lab 1 has a test for exactly it.

**The cost.** Growing copies the same number of elements at the same moments as the array of L02. The ring measured in section 1 only grows and never shrinks, so none of its dequeues moved anything: for n = 40,000 enqueues followed by 40,000 dequeues it made **65,532 moves** (4 + 8 + … + 32,768 = 65,532) against **800,045,532** for the shifting array, a factor of more than 12,000. A ring that also shrinks at a quarter (the rule of L02 and of Lab 1) copies again while it empties. The potential proof of L02 (section 14) covers it unchanged: m operations from the empty buffer copy at most 2m + 2 elements, and the Lab 1 grader checks a limit of 2 copies per operation on 300,000 random operations.

---

🔬 **Section Challenge — The circular buffer**

**Challenge 3 (Debug):** A student writes `head = (head - 1) % cap;` in `addFirst`. For which states does it fail, and what exactly goes wrong?

<details><summary>Answer</summary>

It fails exactly when `head == 0`. Then `(0 - 1) % cap` is `-1` in Java (the remainder has the sign of the dividend; the first line of the output of section 11), so the next statement `data[head] = x` throws `ArrayIndexOutOfBoundsException: -1`. The bug hides from every test that never calls `addFirst` on a buffer whose head is at slot 0. Fix: `head = (head - 1 + cap) % cap`.

</details>

**Challenge 4 (Calculation):** A circular buffer has capacity 8, `head = 6` and `size = 5`. Which physical slots hold the elements, in order, and where does the next `addLast` write?

<details><summary>Answer</summary>

Logical index i is at slot (6 + i) mod 8: i = 0 → 6, 1 → 7, 2 → 0, 3 → 1, 4 → 2. The elements are in slots **6, 7, 0, 1, 2**, so the buffer is wrapped. The next free slot is (6 + 5) mod 8 = **3**.

</details>

**Challenge 5 (Reasoning):** Suppose a circular buffer keeps its capacity a power of two and computes slots with `(head + i) & (capacity - 1)` instead of `%` (the JDK 8 `ArrayDeque` does exactly this: its `addFirst` contains `head = (head - 1) & (elements.length - 1)`). Why does this work, and why does it fail for capacity 12?

<details><summary>Answer</summary>

When the capacity is 2ᵏ, the mask capacity − 1 is k one-bits, and `x & (2ᵏ − 1)` keeps the low k bits of x, which is exactly x mod 2ᵏ, **including for negative x** in two's complement (section 11 printed `-1 & 3 = 3`). It replaces a division by a single AND, and it removes the `+ cap` fix for the leftward wrap. It needs the capacity to be a power of two: for capacity 12 the mask would be 11 = 1011 in binary, and 14 & 11 = 1110 & 1011 = 1010 = 10, whereas 14 mod 12 = 2. The doubling rule keeps the capacity a power of two when it starts as one; the minimum capacity of 4 in the lab is such a start.

</details>

---

# Part 3 — Two stacks, testing, and choosing

## 13. A queue from two stacks: two reversals cancel

**The situation.** Suppose the only structure available is a stack (a language feature or a piece of hardware with push and pop only). Can you still make a queue? A stack **reverses** order: push 1, 2, 3 and the pops return 3, 2, 1. If you reverse a second time, the order is the original again.

**The idea.** Keep two stacks, `in` and `out`.

- `enqueue(x)` pushes x onto `in`.
- `dequeue()` pops from `out`. If `out` is empty, first **pour** `in` into `out`: pop every element of `in` and push it onto `out`. This reverses the order once more, so the oldest element is now on top.

The rule that makes it correct: **`out` holds the older elements, with the oldest on top; `in` holds the newer ones, with the newest on top.** The front of the queue is the top of `out` if `out` is not empty, and otherwise the bottom of `in`.

**Do it.** The operations enqueue 1, 2, 3, 4; dequeue; enqueue 5; then four dequeues. One **move** is a pop from one stack plus a push onto the other. `java -cp out ListTrace twostacks`:

| operation | stack in (bottom -> top) | stack out (bottom -> top) | returned | moves in this operation | moves so far |
| --- | --- | --- | --- | --- | --- |
| start | [] | [] |  | 0 | 0 |
| enq 1 | [1] | [] |  | 0 | 0 |
| enq 2 | [1, 2] | [] |  | 0 | 0 |
| enq 3 | [1, 2, 3] | [] |  | 0 | 0 |
| enq 4 | [1, 2, 3, 4] | [] |  | 0 | 0 |
| deq | [] | [4, 3, 2] | 1 | 4 | 4 |
| enq 5 | [5] | [4, 3, 2] |  | 0 | 4 |
| deq | [5] | [4, 3] | 2 | 0 | 4 |
| deq | [5] | [4] | 3 | 0 | 4 |
| deq | [5] | [] | 4 | 0 | 4 |
| deq | [] | [] | 5 | 1 | 5 |

**What happened?**

- The first `deq` found `out` empty. It poured 1, 2, 3, 4 from `in` into `out` (4 moves): `out` became [4, 3, 2, 1] with 1 on top, and the pop returned 1.
- `enq 5` went onto `in`, which does not disturb `out`.
- The next three `deq`s popped 2, 3, 4 from `out` and moved nothing.
- The last `deq` found `out` empty, poured the single element 5 (1 move), and returned it.
- The return values 1, 2, 3, 4, 5 are the enqueue order: FIFO.

```mermaid
flowchart LR
    E["enqueue(x)"] --> IN["in stack: newest on top"]
    IN -->|"only when out is empty: pour every element, reversing the order"| OUT["out stack: oldest on top"]
    OUT --> D["dequeue() pops here"]
```

**How to read this diagram.** Elements enter on the left, collect in the `in` stack, and are poured across **only when the `out` stack has run dry**, one pop and one push per element. The oldest element then sits on top of `out` and leaves first. Each element crosses from `in` to `out` **at most once** in its life, which is why the pours are affordable.

**Cost.** One pour of k elements costs k moves, so a single `dequeue` can cost the number of queued elements. `java -cp out DequeMeasure` (part B):

| Workload | Total moves | Per element or operation | Worst single `dequeue` |
| --- | --- | --- | --- |
| n = 1,000 enqueues, then n dequeues | 1,000 | 1.00 per element | 1,000 moves |
| n = 100,000 enqueues, then n dequeues | 100,000 | 1.00 per element | 100,000 moves |
| random mix of 1,000,000 operations (55% enqueue) | 534,785 | 0.535 per operation | not printed |

**Accounting proof.** Charge each `enqueue` 2 coins: 1 pays for the push onto `in`, and 1 stays on the element. Charge each `dequeue` 1 coin, which pays for the pop from `out`. When a pour moves an element, it spends the coin that element carries. No element is moved twice (once it is in `out` it leaves only through `dequeue`), so the coins always cover the moves, and every operation has amortised cost O(1). Check with the table (a move counts as one unit): the run has 5 enqueues and 5 dequeues, so the coins paid in are 5 × 2 + 5 × 1 = 15. The actual cost is 5 pushes onto `in`, 5 moves and 5 pops from `out`, which is 5 + 5 + 5 = 15 units: the coins just suffice.

The repository chapter [01d Stack and Queue, Derivation 1: two stacks make a queue](../../../../02_Data_Structures/01d_Stack_Queue/05_proof_corner_three_derivations_from_first.md#derivation-1-two-stacks-make-a-queue--why-two-reversals-cancel-out) gives the same construction with a potential-function version of the proof. Its table counts a pour of k as k + 1 units, so read its numbers with that cost model in mind.

**The price is the worst case.** The structure is amortised O(1), but a single `dequeue` is Θ(n). For a system with a hard latency limit use the circular buffer (amortised too, but you can pre-size it so that nothing is ever copied) or a linked queue (worst-case O(1) per operation).

---

🔬 **Section Challenge — Two stacks**

**Challenge 6 (Calculation):** A queue receives the operations enqueue 1, 2, 3, 4; dequeue; enqueue 5; dequeue, dequeue, dequeue, dequeue. Using the two-stack queue, count the total number of moves (pop-and-push transfers) and say which dequeues trigger a pour.

<details><summary>Answer</summary>

There are five `dequeue` calls in all. The **first** `dequeue` finds `out` empty and pours the four elements 1, 2, 3, 4 from `in` into `out` (**4 moves**) and returns 1. `enqueue 5` goes onto `in`. The **second, third and fourth** `dequeue` return 2, 3, 4 from `out` (0 moves). The **fifth** `dequeue` finds `out` empty and pours the single element 5 (**1 move**) and returns it. The total is **5 moves for 5 enqueues**: each element moved exactly once, and the pours happened at the first and the fifth `dequeue`. The table above is this run.

</details>

---

## 14. Invariants, and how to test a sequence structure

**The situation.** You have written a linked list or a ring buffer, and it seems to work. How do you know? A structure is correct when a short list of facts holds **after every operation**. Write them down before the code, and check them mechanically.

**For the sentinel list:**

1. every node `n` satisfies `n.next.prev == n` and `n.prev.next == n` (the pointers agree with each other);
2. walking `next` from the sentinel visits exactly `size` nodes and arrives back at the sentinel;
3. the list is empty exactly when `sentinel.next == sentinel`.

`SentinelDeque.consistent()` checks the first two by one walk. The wrong-order table of section 7 breaks both: the forward chain and the backward chain disagree (invariant 1), and the forward walk loops at B instead of returning to the sentinel (invariant 2).

**For the circular buffer:** `0 ≤ head < capacity`; `0 ≤ size ≤ capacity`; element i lives in slot `(head + i) mod capacity`; and, with the L02 rules, `capacity` is 4 or `size > capacity/4`. The slots outside the window `[head, head + size)` carry **no meaning**. For an array of object references they should be set to null on removal, otherwise the buffer keeps dead objects reachable (a memory leak that no test of contents will find; the lab uses `int`, so it does not arise).

**Differential testing.** Run the same random sequence of operations on your structure and on a trusted one (`java.util.ArrayDeque`, `java.util.ArrayList`) and compare the results after every step. The sentinel deque was checked this way (last row of the table in section 7): 100,000 random operations, `consistent()` true after every one.

**The blind spot of random tests.** A random sequence in which an add and a remove are equally likely is a random walk, and a random walk of a million steps typically wanders only about a thousand places (√m) from where it started, rarely more than a few thousand (the random walk of L02, section 12, made **0 copies** with the quarter rule). The structure then stays in the part of its state space that is easy, and the resize code, the wrap-around of the head and the full-buffer case, which are exactly where the bugs live, are never executed. The Lab 1 grader therefore (1) runs random sequences in **waves** (long phases that mostly add, then phases that mostly remove) so that sizes cross many thresholds, and (2) adds directed tests: `addFirst` on an empty deque with `head == 0`, filling to *exactly* the capacity, resizing a full buffer that has wrapped, and alternating add and remove on the shrink boundary.

**A checklist for your own tests.** List the states where the code takes a different path (empty, one element, exactly full, just past full, wrapped, at a shrink threshold) and make sure a test visits each one.

## 15. Choosing a structure from counted costs

**The situation.** Everything so far in one table of **worst-case or amortised cost per operation**:

| Operation | Dynamic array | Singly linked, head + tail | Doubly linked with sentinel | Circular buffer |
| --- | --- | --- | --- | --- |
| `get(i)` | O(1) | Θ(i) | Θ(min(i, n − i)) | O(1) |
| add / remove at the back | amortised O(1) | add O(1), **remove Θ(n)** | O(1) | amortised O(1) |
| add / remove at the front | **Θ(n)** | O(1) | O(1) | amortised O(1) |
| remove the node you hold itself | Θ(n) (shift) | Θ(i): a walk to its predecessor | O(1) | not applicable |
| insert after a node you hold, or remove the node after it | Θ(n) (shift) | O(1) | O(1) | not applicable |
| insert or remove in the middle by index | Θ(n) | Θ(i) to find, O(1) to link | Θ(min(i, n − i)) to find, O(1) to link | Θ(n) (shift) |
| memory per element | one slot, contiguous | value plus pointer plus node overhead | value plus two pointers plus node overhead | one slot, contiguous, up to 3 unused per element used (the shrink rule) |
| a single operation can be slow? | yes (one resize) | no | no | yes (one resize) |

The memory row is a *qualitative* statement; the byte counts of nodes depend on the JVM and were **not measured here**.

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

**How to read this diagram.** Start at the top with the constraint that eliminates the most: random access by index rules out every linked structure. Then ask about the **front**, because that is the one row where a plain array is Θ(n). The third question is the linked list's real strength, operations next to a node you already hold (cache entries that must move to the front on every hit, the free list of an allocator). The last question separates the two O(1)-at-both-ends structures by what a single slow operation would cost. The question is never "array or list?" in general: it is which operations at which positions, in what order of frequency, with what latency budget.

**Two practical rules.** For a stack or a queue where you do not need pointer-level operations, use the **circular buffer** (in Java, `ArrayDeque`): fewer allocations, contiguous memory, and the counts above are linear for it. Use a **linked list** when the algorithm *keeps node references*: an LRU cache moves a node to the front of a list on every hit and needs O(1) unlinking from the middle, which calls for a doubly linked list.

---

🔬 **Section Challenge — Choosing**

**Challenge 7 (Design):** An editor keeps the last 1,000 undo actions: new actions are added at the end and, when there are 1,000, the oldest is silently dropped from the front; "undo" removes the newest. Choose a structure and justify it with the table.

<details><summary>Answer</summary>

The operations are: add at the back, remove from the back (undo), remove from the **front** (drop the oldest), with a hard cap of 1,000. That is a deque with a fixed bound, and the **circular buffer** fits exactly: all three operations are O(1), no copying happens once the capacity of 1,000 is allocated (so no latency spike), memory is bounded and contiguous, and no node is allocated per action. A dynamic array would pay Θ(n) = 1,000 moves on every drop; a doubly linked list works (worst-case O(1) each) but allocates a node per action. With a fixed capacity, "full" is a normal state, so keep the `size` field (section 10).

</details>

**Challenge 8 (Scenario):** A team implements a job queue with `java.util.LinkedList`, and a profiler shows high allocation and garbage-collection time although the throughput of enqueue and dequeue is O(1). What does the count of the lecture predict, and what would you try?

<details><summary>Answer</summary>

A linked queue performs **one node allocation per enqueue** and leaves one dead node per dequeue, so with 40,000 elements the table of section 1 counted 40,000 allocations against 14 resizes for the ring (4 → 65,536 is 14 doublings), and the dead nodes are garbage the collector has to trace and free. Every operation is O(1), yet the constant includes an allocation, which the RAM model's "one step" hides. The next experiment is to replace it with an array-based `ArrayDeque`, whose allocations are one per resize, and to compare allocation counts and the collector's time. Whether the end-to-end speed changes is **not verified here**; the allocation count is the prediction the count supports.

</details>

---

## 16. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Queue throughput collapses as the queue grows | Dequeue shifts an array (`ArrayList.remove(0)`) | Count element moves per dequeue; it grows with n | Circular buffer or linked queue |
| `ArrayIndexOutOfBoundsException: -1` in a deque | `(head - 1) % cap` without `+ cap` | A test that calls `addFirst` on a buffer with `head == 0` | `(head - 1 + cap) % cap`, or a power-of-two mask |
| Elements come out in the wrong order only after growth | Resize copied the physical array and kept `head` | A test that resizes a *wrapped* full buffer | Copy in logical order, reset `head` to 0 |
| A full buffer behaves as empty (or the reverse) | `head == tail` used to test both states | A test that fills to exactly the capacity | Keep `size`, or leave one slot unused |
| A list loses elements, or a loop over it never ends | Two pointer assignments in the wrong order (sections 3, 4 and 7) | Check `n.next.prev == n` after every operation | Write the new node's pointers first; copy before you overwrite |
| `removeFirst` on an empty sentinel list "works" and corrupts `size` | The sentinel removed the null check, and with it the empty check | Negative `size`, or `size` wrong after later operations | Explicit `size == 0` guard in every remove and peek |
| A singly linked list's `removeLast` is slow | The predecessor of the tail needs a walk | Count hops; they grow with n | A doubly linked list, or a different end |
| High garbage-collection time with a linked queue | One node allocated per element | Allocation profile | Array-based deque |
| One dequeue takes very long in a two-stack queue | The pour moved the whole `in` stack | Maximum latency per call, not the mean | Accept it, or use a circular buffer or a linked queue |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A linked list is faster than an array for inserting in the middle." | Only next to a node you already hold. Finding position i costs Θ(i) hops: 9.4 million hops for 5,000 inserts in section 6, half the array's moves, and both are Θ(n) per insert. |
| "With a tail pointer every operation at the end is O(1)." | Only `addLast`. On a singly linked list `removeLast` still walks to the node before the tail: 998 hops for 1,000 nodes (section 5). |
| "Two pointer assignments in the wrong order give a compile error or a crash." | Both orders compile and run. The damage, a lost node or a loop, shows up later (sections 3 and 4). |
| "With a sentinel no operation needs a check." | A removal from the empty list must still be refused, or `size` becomes −1 (section 7). |
| "`head == tail` means that the buffer is empty." | It also holds when the buffer is full (section 10). |
| "`(head - 1) % cap` moves the head one slot to the left." | In Java it gives −1 when `head` is 0 (section 11). |
| "Growing a circular buffer is the same as growing an array." | The copy must follow the logical order, or the wrapped elements are lost (section 12). |
| "A queue from two stacks is O(1) per operation." | Amortised O(1). A single dequeue can move every element (section 13). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Node, pointer** | a box with a value and a reference to another node; the reference is the pointer |
| **Head, tail** | the first and the last node (in a buffer: the slot of the first element, and the next free slot) |
| **Singly, doubly linked** | each node points to its successor; each node also points to its predecessor |
| **Sentinel** | an extra node that holds no element and closes the list into a circle |
| **Lost node** | a node of the list that no pointer leads to any more |
| **Stack, queue, deque** | last in first out; first in first out; add and remove at both ends |
| **Abstract data type** | a promise about behaviour (which element comes out), not about the layout in memory |
| **Circular buffer** | an array whose contents start at `head` and may wrap around its end |
| **Logical index, physical slot** | the position in the order of the contents; the cell of the array, (head + i) mod capacity |
| **Invariant** | a fact about the structure that holds after every operation |
| **Differential testing** | run the same operations on your structure and a trusted one, and compare after every step |

## 17. The lecture on one page

- **The problem.** A dynamic array is Θ(n) at the front: the shifting queue made 800 million moves for 40,000 elements. Choose by *which operations at which positions* you need.
- **Linked lists.** A node holds a value and a pointer. Insert or remove next to a node you hold costs a few pointer assignments, and **their order matters**: copy the old pointer into the new node before you overwrite it. Finding the node costs Θ(i). A singly linked list cannot remove at the tail in O(1); a doubly linked one can.
- **The sentinel.** One dummy node in a circle removes every empty-list and end-of-list case: insertion is four writes, removal two. The emptiness check must still be explicit.
- **The circular buffer.** Keep `head` and `size`; element i is at slot (head + i) mod capacity. The test head == tail cannot tell empty from full, so keep `size`. Moving left needs `+ capacity` in Java. Growth must copy in logical order. With the rules of L02 it is amortised O(1) at both ends.
- **Two stacks** make a queue: each element is poured at most once, so the cost is amortised O(1), but one dequeue can cost n.
- All bounds are counts of moves, hops, allocations and pointer writes, not timings.

## Self-test

Close the lecture. Do each task on paper or explain it aloud, then open the answers. If one goes wrong, go back to the section in brackets.

1. The list is A → C, and you hold A. Insert B after A, one pointer assignment at a time. Then do the same two assignments in the other order and say which node is lost. (3)
2. A singly linked list has head and tail pointers and 1,000 nodes. How many hops does `removeLast` need, and why does a doubly linked list need none? (5)
3. A doubly linked list with a sentinel is empty. How many pointer writes do `addFirst(1)`, `addLast(2)` and `removeFirst()` make together? (7)
4. A circular buffer has capacity 4 and starts empty with `head = 0`. Run `addLast` A, B, C, then `removeFirst`, then `addLast` D and E. Give the cells, `head`, `size` and the next free slot. (9)
5. In the final state of task 4, `head` equals the next free slot. Why can that test not decide whether the buffer is empty, and what are two repairs? (10)
6. A buffer of capacity 8 has `head = 0`. Into which slot must `addFirst(X)` write, and what does `head = (head - 1) % cap` do instead? (11)
7. The full buffer of task 4 grows to capacity 8. Give the new cells and `head` for the correct copy. What does a reader see if the physical array is copied and `head` is kept? (12)
8. A queue built from two stacks gets: enqueue 1, 2, 3; dequeue; enqueue 4; dequeue three times. How many moves are made in total, and which dequeues pour? (13)
9. A cache moves an entry to the front of a list on every hit and drops the entry at the back when it is full. Which structure, and why? (15)

<details><summary>Answers with reasons</summary>

1. First `B.next = A.next` (B points to C), then `A.next = B`: the list is A, B, C. In the other order, `A.next = B` overwrites the only pointer to C, and `B.next = A.next` then makes B point to itself. C is lost and the walk from A loops at B.
2. 998 hops: the new tail is node 999, and the walk starts at node 1. A doubly linked node knows its predecessor, so `tail.prev` gives it without a walk.
3. 4 + 4 + 2 = 10. Each insertion writes the two pointers of the new node and one pointer in each neighbour; each removal writes one pointer in each neighbour.
4. Cells `[E B C D]`, `head = 1`, `size = 4`, next free slot (1 + 4) mod 4 = 1. The removal moved only `head`; D went into slot (1 + 2) mod 4 = 3 and E wrapped into slot (1 + 3) mod 4 = 0.
5. The empty buffer at the start also had `head` equal to the next free slot (both 0). The test sees two different states as the same. Keep a `size` field, or never use the last slot so that equality can only mean empty.
6. Into slot 7, the last one: (0 − 1 + 8) mod 8 = 7. In Java, (0 − 1) % 8 is −1, and `data[-1]` throws `ArrayIndexOutOfBoundsException`.
7. The correct copy follows the logical order: `[B C D E _ _ _ _]` with `head = 0`. The straight copy gives `[E B C D _ _ _ _]` with `head = 1`, and a reader sees B, C, D and then an empty slot: E is lost from view.
8. 4 moves. The first dequeue finds `out` empty and pours 3, 2, 1 (3 moves) and returns 1. 4 goes onto `in`. The next two dequeues return 2 and 3. The fourth finds `out` empty, pours 4 (1 move) and returns it. The pours are at the first and the fourth dequeue.
9. A doubly linked list with a sentinel. Moving an entry to the front means unlinking a node in the middle that you already hold, which is O(1) only with a predecessor pointer. (Finding the node by its key needs a hash table: L04.)

</details>

If all nine are right, do [Lab 1](../labs/LAB1_Dynamic_Arrays_And_Deques.md), the deque part.

**Next:** [L04](L04_Hashing_Chaining_And_Universal_Hashing.md) starts the dictionary problem: finding an element by *key* rather than by position, and the hash table, which gets expected O(1). It reuses the doubling-and-copying argument you proved here for the rehash step.

## Reading

- algs4 §1.3 *Bags, Queues, and Stacks* (read before Lab 1).
- ODS Ch 3 *Linked Lists* (read before Exercise 7 of Sheet 1).

Section numbers and chapter titles were checked against each book's table of contents on 2026-11-30; the summaries in this lecture are this course's own, not the books'.
