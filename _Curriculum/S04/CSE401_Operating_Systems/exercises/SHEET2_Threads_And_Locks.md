> **Navigation**: [← B3-OS syllabus](../README.md) · Week 4 · Lecture: [L04](../lectures/L04_Mutual_Exclusion_And_Locks.md) · Lab: [Lab 2](../labs/LAB2_Races_And_Locks.md)

# Exercise Sheet 2 — Threads, Races and Locks

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md)) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Answers that depend on enumeration were checked by running the enumerator from [Lab 2](../labs/LAB2_Races_And_Locks.md).

---

## Exercise 1 ★ — What do threads share? (outcome 3)

A process runs two threads. For each item, say whether it is **shared** by both threads or **private** to each: (a) global variables, (b) local variables of the function a thread is running, (c) objects allocated on the heap, (d) the CPU registers, including the program counter, (e) open file descriptors, (f) the stack.

<details><summary>Solution</summary>

Shared: (a) globals, (c) heap objects, (e) open file descriptors (the descriptor table belongs to the process). Private: (b) local variables and (f) the stack (each thread has its own stack, which is where locals live), and (d) registers and program counter (saved and restored per thread at every switch).

A subtlety worth a sentence: a local variable is private *unless* its address or a reference to it is handed to another thread — then two threads can reach the same memory, and it is shared in every sense that matters for races.

**Grading.** Full: all six correct. Partial: five correct, or six with "stack shared". None: fewer than four.

</details>

## Exercise 2 ★ — Counting orderings (outcome 3)

Thread A executes 2 atomic steps and thread B executes 4. Each thread's steps stay in their own order. How many interleavings are there? Give the general formula for threads of *m* and *n* steps.

<details><summary>Solution</summary>

An interleaving is a choice of which 2 of the 6 positions belong to A: C(6, 2) = **15**. In general (m + n)! / (m! · n!) = C(m + n, m). The number grows very fast — two threads of 20 steps already have C(40, 20) ≈ 1.4 × 10¹¹ interleavings — which is why testing cannot cover them and reasoning (or a lock) must.

**Grading.** Full: 15 and the formula. Partial: correct formula with an arithmetic slip. None: 6! or 2 × 4.

</details>

## Exercise 3 ★★ — Possible results (outcome 3)

`x` starts at 1. Thread A runs `x = x * 2` and thread B runs `x = x + 1`. Each statement compiles to load, compute, store. List **every** possible final value of `x` and give one interleaving for each.

<details><summary>Solution</summary>

Possible final values: **2, 3 and 4** (exhaustive enumeration of all 20 interleavings gives exactly these).

- **3**: A completes, then B: 1 × 2 = 2, then 2 + 1 = 3.
- **4**: B completes, then A: 1 + 1 = 2, then 2 × 2 = 4.
- **2**: both load 1 before either stores; A computes 2, B computes 2; whichever stores last, `x` is 2. One update is lost.

**Grading.** Full: all three values with a valid interleaving each. Partial: 3 and 4 only (missed the lost update), or all three without interleavings. None: only one value.

</details>

## Exercise 4 ★★ — A lock that takes turns (outcome 3)

Two threads (0 and 1) share `turn`, initially 0. Each thread `i` does:

```text
while turn != i: pass      # wait for my turn
critical_section()
turn = 1 - i               # give the turn to the other thread
```

Does this satisfy mutual exclusion? Progress? Bounded waiting? Justify each.

<details><summary>Solution</summary>

- **Mutual exclusion: yes.** A thread enters only when `turn` equals its own number, and `turn` holds one value at a time, so both cannot be inside.
- **Progress: no.** The threads must strictly alternate. If thread 0 leaves the critical section (setting `turn = 1`) and thread 1 never wants to enter again, thread 0 can never enter again even though the critical section is empty. A free critical section with a waiting thread and nobody inside violates progress.
- **Bounded waiting: yes**, in the narrow sense: while both keep wanting to enter, each waits for at most one entry by the other.

This exercise shows why the three requirements are listed separately: an algorithm can be safe and still unusable.

**Grading.** Full: all three with correct reasons, and the progress counterexample. Partial: correct verdicts with weak reasons. None: "it works because only one can be inside" with no discussion of progress.

</details>

## Exercise 5 ★★ — A lock from compare-and-swap (outcome 3)

`cas(addr, expected, new)` atomically does: if `*addr == expected`, set `*addr = new` and return `True`; otherwise return `False`. Write `acquire` and `release` for a spin lock whose state is 0 (free) or 1 (held). Then explain in one sentence why your `acquire` cannot let two threads in.

<details><summary>Solution</summary>

```text
acquire(lock):
    while not cas(&lock.state, 0, 1):
        pass            # someone holds it; retry
release(lock):
    lock.state = 0      # in real code: an atomic store with release ordering
```

Two threads cannot both succeed because `cas` checks for 0 and writes 1 **in one indivisible step**: whichever thread's `cas` runs first changes the state to 1, so the other's `cas` sees 1 ≠ 0 and fails. That is exactly the step the naive flag lock was missing.

**Grading.** Full: correct loop and a reason that names atomicity of check-and-set. Partial: correct code, reason missing or vague. None: checks and sets in separate statements.

</details>

## Exercise 6 ★★ — Ticket lock and fairness (outcome 3)

A ticket lock has two counters, `next_ticket` and `now_serving`, both 0. To acquire: `my = fetch_and_add(next_ticket, 1)`, then wait until `now_serving == my`. To release: `now_serving += 1`. Threads A, B and C call acquire in that order while A holds the lock. (a) Which ticket does each get? (b) In what order do they enter? (c) Which requirement does this lock meet that the test-and-set spin lock does not?

<details><summary>Solution</summary>

(a) A gets 0, B gets 1, C gets 2 (`fetch_and_add` returns the old value, atomically, so no two threads get the same ticket). (b) A, then B, then C — strictly in arrival order, because `now_serving` increments by one per release. (c) **Bounded waiting**: with test-and-set, whichever thread happens to win the race after a release gets in, and an unlucky thread can lose forever; with tickets, a thread waits for at most the number of threads ahead of it.

**Grading.** Full: all three parts. Partial: (a) and (b) correct, (c) wrong or missing. None: tickets assigned by a non-atomic read and increment.

</details>

## Exercise 7 ★★ — Spin or block? (outcome 4)

Assume going to sleep and being woken costs about 5 microseconds. For each case, choose spin, block or "spin briefly, then block", and justify with numbers: (a) a critical section that updates two pointers, held about 40 ns, on a 12-core machine; (b) a critical section that writes a log line to disk, held up to 2 ms; (c) a cache lookup usually held 100 ns but occasionally 5 ms when the cache refills.

<details><summary>Solution</summary>

(a) **Spin.** The expected wait (≈ 40 ns) is about 1% of the 5 µs cost of sleeping; spinning wastes almost nothing and the waiter proceeds immediately. (b) **Block.** A 2 ms wait spun would burn 2 ms of CPU, 400 times the sleep cost; the lab measured a spinning waiter using a full CPU-second per second of waiting. (Better still: do not write to disk while holding a lock.) (c) **Spin briefly, then block.** Most waits are short and cheaper to spin, but the occasional 5 ms wait must not burn a CPU; a two-phase lock (which is what library mutexes on Linux do) spins for a short bound and then sleeps.

**Grading.** Full: three correct choices with numeric justification. Partial: correct choices without numbers. None: "always block" or "always spin".

</details>

## Exercise 8 ★★★ — Locking a bank (outcome 4; previews L05)

A bank keeps balances in an array and a lock per account. `transfer(a, b, amount)` locks account `a`, then account `b`, moves the money, and releases both. (a) Why is one global lock correct but slow? (b) Give an execution with two concurrent transfers that makes the per-account version stop forever. (c) Change `transfer` so that cannot happen, and argue why your change works.

<details><summary>Solution</summary>

(a) One global lock is correct because every transfer is serialised, so balances never interleave; it is slow because transfers between *unrelated* accounts also wait for each other, so throughput is one transfer at a time regardless of cores.

(b) T1 runs `transfer(1, 2)` and locks account 1; T2 runs `transfer(2, 1)` and locks account 2; T1 now waits for account 2 and T2 waits for account 1. Each holds what the other needs: **deadlock**. Nothing else will ever release either lock.

(c) Always acquire the two locks **in a fixed global order**, for example lower account number first: `first, second = min(a, b), max(a, b)`; lock `first`, then `second`. A deadlock needs a cycle of threads each waiting for a lock held by the next; if every thread acquires locks in increasing order, a thread holding lock *k* only ever waits for a lock greater than *k*, so following the waits strictly increases the lock number and can never return to the start — no cycle, no deadlock. (Handle `a == b` separately so the same lock is not taken twice.)

**Grading.** Full: (a) both halves, a concrete deadlocking schedule, the ordering fix with the no-cycle argument. Partial: the fix without a reason, or a vague schedule. None: "use a bigger lock" for (c).

</details>

## Exercise 9 ★★★ — Why a correct algorithm fails on real hardware (outcome 3)

Peterson's algorithm gives two threads mutual exclusion using only ordinary loads and stores. It is proved correct assuming every core sees memory operations in program order. Explain, in terms of a store buffer, how two threads on an x86 machine can both enter the critical section, and what must be added to the code to prevent it.

<details><summary>Solution</summary>

Each thread first **stores** its own "I want to enter" flag, then **loads** the other thread's flag (and the turn variable) to decide whether to wait. On x86 a store goes first into the core's private store buffer and becomes visible to other cores only later, while a subsequent load may be satisfied straight from memory. So thread A's store sits in A's buffer while A loads B's flag (still false in memory), and symmetrically for B: each sees the other as not interested, and **both enter**. The proof's assumption — "my store happens before my later load, as seen by everyone" — is exactly the store-to-load ordering x86 does not guarantee. The fix is a **full memory barrier** (fence) between the store of the flag and the load of the other flag, which forces the store to become visible first; compilers must also be prevented from reordering (in C, use atomic operations with sequentially consistent ordering). In practice: use the platform's mutex, which already includes the needed barriers.

**Grading.** Full: store buffer named, the specific store-then-load reordering, both threads entering, and a fence as the fix. Partial: "the CPU reorders instructions" with a correct fix but no mechanism. None: blames the compiler only, or claims the algorithm is wrong in principle.

</details>

---

**Self-check before the exam.** You should be able to do Exercises 3, 5, 7 and 8 in under 10 minutes each without looking at the solutions.
