> **Navigation**: [← B3-OS syllabus](../README.md) · Week 4 · Lab: [Lab 2](../labs/LAB2_Races_And_Locks.md) · Exercises: [Sheet 2](../exercises/SHEET2_Threads_And_Locks.md)

# L04 — Mutual Exclusion and Locks

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) show, by enumerating interleavings, why `x += 1` is not safe when two threads run it; (2) state the three requirements a lock must meet and show that a plain flag fails the first one; (3) explain what an atomic instruction adds and why it makes a correct lock possible; (4) choose between spinning and blocking from the length of the wait; (5) cut lock cost by holding locks less often, and explain what you trade. |
| **Prerequisites** | L03 (threads share an address space); B1-ARCH (loads, stores, registers) |
| **Reading** | OSTEP Ch 28 *Locks* and Ch 29 *Locked Data Structures* |
| **Why this matters** | Shared counters, caches and queues in a threaded program are updated by steps like those of `x += 1`. Section 2 shows four processes losing about two thirds of 800,000 updates, section 4 shows a plain flag failing for the same reason, and section 8 shows one correct lock costing 2.08 s taken 800,000 times and 0.03 s taken 800 times. This lecture shows how to enumerate what can happen, build a lock that holds, and pay less for it. |
| **Time and route** | 2 hours lecture, 3 hours reading. Core path: sections 1 to 6 and 8. Deep dive: section 7 (memory ordering). Practice: seven challenges, the self-test, then [Lab 2](../labs/LAB2_Races_And_Locks.md). |
| **Verified on** | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3, 12 logical CPUs. Timings vary between runs (reruns gave lock costs up to three times lower); the counts do not. The scripts are in [`../labs/lab2/`](../labs/lab2/). |

---

## Before you start

Two things from earlier are used all the time.

- **Load and store (B1-ARCH).** `x += 1` reads memory into a register, adds there and writes back: with x = 5 the register becomes 5, then 6, then memory holds 6.
- **Counting orderings.** C(n, k) counts the ways to choose k places out of n. Two steps of A and two of B fit in C(4, 2) = 6 ways: AABB, ABAB, ABBA, BAAB, BABA, BBAA.

## The big picture

```mermaid
flowchart LR
    R["x += 1 is three steps"] --> E["Enumerate the orderings: updates can be lost"]
    E --> L["A lock must give mutual exclusion, progress, bounded waiting"]
    L --> F["A plain flag fails: check and set are two steps"]
    F --> A["Atomic instruction: check and claim in one step"]
    A --> S["Spin or block, with a futex"]
    A --> G["Granularity: take the lock less often"]
```

**How to read this diagram.** Start at the left box and follow the chain: sections 1 to 5 build the lock. The right-hand boxes are sections 6 and 8.

**Three questions lead through the lecture.** What can happen when two threads run the same three steps? What must a lock promise, and why can a flag not keep it? How is a lock's cost cut?

**The whole lecture in a few sentences.** One line of code is three machine steps, so threads can lose updates, and a passing test proves little. A lock must give mutual exclusion, progress and bounded waiting. A plain flag cannot, because checking and claiming are two steps; an atomic instruction makes them one. Waiting is spinning or sleeping, and the cheapest lock is the one taken less often.

---

## 1. The problem: one line of code is three machine steps

Two threads share a counter and each adds one to it. You expect the result to go up by two. Write the line as a typical load/add/store machine model (and CPython's bytecode) executes it:

```text
x += 1     becomes     load  x  -> register      (read the current value)
                       add   1  -> register      (compute the new value)
                       store register -> x        (write it back)
```

Each thread runs these three steps in order, but the scheduler may switch threads **between any two of them** — a timer interrupt can arrive at any instruction, and on a multi-core machine the two threads run truly at the same time. So the real question is: *over every possible ordering of the six steps, what values can `x` end with?*

Instead of guessing, enumerate. Two threads of three steps each can be interleaved in C(6,3) = 20 ways. The script [`interleavings.py`](../labs/lab2/interleavings.py) runs every one and records the final value:

```text
1. two threads each do x += 1 (load/add/store), 20 interleavings:
   final x = 1   e.g. A0 A1 B0 A2 B1 B2
   final x = 2   e.g. A0 A1 A2 B0 B1 B2
```

Read the first trace: thread A loads `x` (0) and adds 1 in its register; thread B loads `x` — still 0, because A has not stored yet; A stores 1; B adds 1 to *its* 0 and stores 1. One update is lost. This is a **race condition**: the result depends on the timing of the threads. The code that touches shared data and must not be interleaved is the **critical section**.

```mermaid
sequenceDiagram
    participant A as Thread A
    participant X as Shared x (memory)
    participant B as Thread B
    Note over X: x = 0
    A->>X: load x (reads 0)
    A->>A: add 1 in register (1)
    B->>X: load x (reads 0, A has not stored yet)
    A->>X: store 1
    B->>B: add 1 in register (1)
    B->>X: store 1
    Note over X: x = 1, one update lost
```

**How to read this diagram.** Time runs downward, and each arrow into the middle column is a read or write of the shared memory location. Both threads read before either writes, so both compute 1 from the same stale 0, and the second store overwrites the first. The thing to notice is that **no single step is wrong** — each thread does exactly what its code says. The bug is in the *ordering* between threads, which is why reading the code of one thread at a time never finds it.

## 2. Measured: the race is real — and sometimes hidden

Four workers each add 1 to a shared counter 200,000 times, so the correct total is 800,000. Run [`race_real.py`](../labs/lab2/race_real.py):

```text
threads, no lock, run 1:   800,000 of 800,000
threads, no lock, run 2:   800,000 of 800,000
threads, no lock, run 3:   800,000 of 800,000
processes, no lock, run 1:   274,741 of 800,000  lost 525,259 (66%)  0.07s
processes, no lock, run 2:   286,710 of 800,000  lost 513,290 (64%)  0.07s
processes, no lock, run 3:   290,615 of 800,000  lost 509,385 (64%)  0.07s
processes, with lock:   800,000 of 800,000  lost 0  1.88s
```

Two lessons, and the first is the dangerous one.

**The threaded version printed the right answer three times — and it is still wrong.** CPython 3.12 has a global interpreter lock (GIL): only one thread runs Python bytecode at a time, and the interpreter switches threads only at certain points, which in this loop happen not to fall between the load and the store. The race is still in the code; the interpreter merely made it unlikely. Prove it by adding one place where a switch can happen between the read and the write ([`race_threads_yield.py`](../labs/lab2/race_threads_yield.py); `time.sleep(0)` stands for any blocking call, I/O or log line):

```text
threads with a switch point: 2,005 of 8,000  lost 5,995
threads with a switch point: 2,000 of 8,000  lost 6,000
threads with a switch point: 2,000 of 8,000  lost 6,000
```

Three quarters of the updates vanish. The same code without a GIL — in Java, C, Go, or in the free-threaded CPython build that has been available as an option since Python 3.13 — races without any help. **A concurrency test that passes proves only that this run happened to be lucky.** Correctness has to come from reasoning (Section 1) or from a primitive that makes the bad orderings impossible.

**The processes version shows the race at full strength.** Four processes on four cores update one shared memory location truly in parallel and lose about two thirds of the updates. With a lock the answer is exact, but the run took **1.88 s instead of 0.07 s** — about 27 times slower. Correctness has a price, and Section 6 is about paying less of it.

---

🔬 **Section Challenge — The race itself**

**Challenge 1 (Calculation):** Three threads each run `x += 1` once, starting from `x = 0`. How many interleavings are there, and what final values are possible?

<details><summary>Answer</summary>

Each thread has three steps, so an interleaving is an arrangement of 9 steps with each thread's steps kept in order: 9! / (3! · 3! · 3!) = **1,680**. The possible final values are **1, 2 and 3** (enumerated by the extended script in Lab 2). The final value is what the last storing thread loaded, plus 1. It is 3 only when the threads run one after another, which is 6 of the 1,680 orderings; it is 1 when that thread loaded before any store happened, which is 1,404 of them (not only the orderings where all three load first); and it is 2 in the remaining 270. Nothing below 1 or above 3 is possible, because every store writes some thread's "loaded value + 1" and every load sees a value between 0 and 2.

</details>

**Challenge 2 (Reasoning):** A colleague runs the threaded counter 1,000 times, always gets 800,000, and concludes the code is thread-safe in Python. What do you say?

<details><summary>Answer</summary>

The result depends on where the interpreter chooses to switch threads, not on the code. In CPython 3.12 the switch points in that loop happen not to fall between the load and the store, but any change that adds a switch point (a function call that blocks, I/O, logging, a different Python version, the free-threaded build, or porting the code to another language) exposes the race: adding one `time.sleep(0)` lost 75% of the updates. Passing tests are evidence about one interpreter and one timing, not a proof. The fix is the same as anywhere: protect the read-modify-write with a lock, or avoid sharing the counter.

</details>

---

## 3. What a lock must guarantee

A **lock** (mutex) is an object with two operations, `acquire` and `release`, placed around a critical section. Before trying to build one, write down what "correct" means. The classical requirements:

| Requirement | Meaning | What breaks without it |
| --- | --- | --- |
| **Mutual exclusion** | At most one thread is inside the critical section at any time | Lost updates, corrupted structures |
| **Progress** | If no thread is inside and some want to enter, one of them gets in; the decision is not postponed forever | The system stops although nobody holds the lock |
| **Bounded waiting** (fairness) | A thread that asks will get in after a bounded number of other entries | One thread can starve forever |

And one engineering requirement that the classical list leaves out: **performance** — the cost of acquire and release when there is no contention, when there is a little, and when there are many threads on many cores. Judge every lock design below on all four.

## 4. Two attempts that fail

**Attempt 1: turn off interrupts.** On a single-CPU machine, a thread is only ever switched out by an interrupt (the timer, a device). Disable interrupts before the critical section and re-enable them after, and nobody else can run. Early kernels did this. It fails as a general lock for three reasons: the instruction is **privileged**, so ordinary programs cannot use it (and if they could, a program could hold the whole machine forever); it does **nothing on a multiprocessor**, where the other thread is running on another core regardless of this core's interrupts; and interrupts disabled for long mean lost device events. Kernels still disable interrupts briefly on one core for very short sections, combined with the next technique.

**Attempt 2: a flag.** Use a shared variable: 0 means free, 1 means taken. To acquire, wait until the flag is 0, then set it to 1. The enumeration answers whether this works. Model "check" and "set" as the two separate steps they are and count how many threads are ever inside at once:

```text
2. naive flag lock (check, then set), 70 interleavings: max threads inside the critical section:
   1 inside at once   e.g. A0 A1 A2 A3 B0 B1 B2 B3
   2 inside at once   e.g. A0 B0 A1 A2 B1 B2 A3 B3
```

The second trace is the failure: A checks (free), B checks (still free, because A has not set the flag yet), both set it, both enter. The flag lock has **the same bug as the counter** — a read followed by a write, with a gap between them. You cannot build mutual exclusion out of ordinary loads and stores this naively, because the act of claiming the lock is itself a race.

## 5. What the hardware adds: atomic read-modify-write

The way out is an instruction that reads and writes a memory location **as one indivisible step**, so no other core can act in between. The common families:

| Primitive | What it does atomically | Used to build |
| --- | --- | --- |
| **Test-and-set** (atomic exchange) | Write 1, return the old value | Simple spin locks |
| **Compare-and-swap** (CAS) | If the location holds the expected value, replace it with the new value; report whether it did | Locks, lock-free counters and queues |
| **Fetch-and-add** | Add to the location and return the old value | Counters, ticket locks (which give fairness) |
| **Load-linked / store-conditional** | Load, then store only if nobody wrote the location in between | The same as CAS on architectures that provide this pair |

On x86 these appear as instructions such as `XCHG` and `LOCK CMPXCHG`; ARM provides load-exclusive/store-exclusive pairs and, in newer versions, single atomic instructions. The details differ; the guarantee is the same. Model test-and-set as one step and run the enumeration again:

```text
3. test-and-set lock, 20 interleavings: max inside = [1]  (1 means mutual exclusion holds)
```

In every one of the 20 orderings at most one thread is inside. That is the entire difference between the failing flag and a working lock: **the check and the claim became one step.**

```python
# A spin lock, in pseudocode over an atomic test-and-set (TAS) instruction
def acquire(lock):
    while test_and_set(lock.flag) == 1:   # old value 1: someone holds it, try again
        pass                              # "spin"
def release(lock):
    lock.flag = 0                         # (with a memory barrier: see Section 7)
```

This lock gives mutual exclusion and progress, but not bounded waiting: a thread can lose the race every time. A **ticket lock** fixes that with two counters that start at 0, next ticket and now serving: each arrival takes the next ticket with fetch-and-add and waits until now serving equals it, and each release adds 1 to now serving, like a bakery queue. An atomic instruction updates one word; a change that spans several words still needs a lock built from it.

---

🔬 **Section Challenge — Building a lock**

**Challenge 3 (Debug):** A developer writes `while lock.flag == 1: pass` followed by `lock.flag = 1` and says "the while loop makes sure the lock is free before I take it". Give an interleaving that breaks it and name the property it violates.

<details><summary>Answer</summary>

A reads `flag == 0` and leaves the loop; before A executes `flag = 1`, B also reads `flag == 0` and leaves the loop; both set the flag and both enter the critical section. That is trace `A0 B0 A1 ...` from the enumeration, which reached "2 inside at once". It violates **mutual exclusion**. The loop only checks; it does not *claim* atomically. The fix is an atomic test-and-set or compare-and-swap so that checking and claiming are one indivisible step.

</details>

**Challenge 4 (Reasoning):** Why can't an ordinary user program implement a lock by disabling interrupts, and why would it not help on a 12-core machine even if it could?

<details><summary>Answer</summary>

Disabling interrupts is a **privileged** instruction: allowing it in user mode would let any program stop the scheduler and monopolise the machine, so the processor traps if user code tries. Even inside the kernel it only prevents *this core* from switching away; on a multiprocessor the other thread is already running on another core and can enter the critical section at the same moment. Mutual exclusion across cores needs a shared-memory primitive that all cores respect, which is what atomic instructions provide.

</details>

---

## 6. Spin or sleep?

The spin lock above keeps the waiting thread running in a tight loop. That is ideal when the lock will be free in a few nanoseconds — the waiter is ready the instant it is released — and terrible when the holder is slow, because the waiter burns a whole CPU doing nothing useful (and on a single core, it is burning the very CPU the holder needs). The alternative is to **block**: ask the operating system to put the waiting thread to sleep and wake it on release. Measure the difference ([`spin_vs_block.py`](../labs/lab2/spin_vs_block.py)): two threads each wait one second for a signal, one spinning, one blocking on an event.

```text
spinning waiter used 1.114 s of CPU while waiting 1 s
blocking waiter used 0.000193 s of CPU while waiting 1 s
```

The spinner consumed a full CPU-second to wait one second; the blocking waiter used about 0.2 milliseconds. Blocking is not free either: going to sleep and being woken costs two trips into the kernel and a context switch, typically microseconds. So the rule of thumb follows from the two costs:

| Expected wait | Better choice | Why |
| --- | --- | --- |
| Shorter than a context switch (tens of nanoseconds to a few microseconds), holder is running on another core | **Spin** | Sleeping would cost more than waiting |
| Longer, or unknown, or the holder may be descheduled | **Block** | Spinning wastes a CPU the system could use |
| Usually short but sometimes long | **Spin briefly, then block** (a "two-phase" lock) | Pays the sleep cost only when the wait turns out long |

Linux makes the common case fast with the **futex** ("fast user-space mutex"), added to the kernel in the early 2000s and used by the C library's `pthread_mutex`. Acquiring an *uncontended* lock is a single atomic instruction in user space — no system call at all. Only when the lock is already taken does the thread call into the kernel to sleep on that memory address, and release wakes a sleeper only if one exists.

```mermaid
flowchart TD
    Acq["acquire(): atomic compare-and-swap 0 to 1 in user space"]
    Acq -->|"succeeded: lock was free"| In["Enter critical section (no system call made)"]
    Acq -->|"failed: lock is held"| Spin["Optionally spin a few times"]
    Spin -->|"became free"| In
    Spin -->|"still held"| Sleep["futex wait: kernel puts the thread to sleep on this address"]
    Sleep -->|"woken by release"| Acq
    In --> Rel["release(): atomic exchange to 0; if the old value showed waiters, futex wake one"]
```

**How to read this diagram.** Start at the top: every acquire first tries one atomic instruction in user space. The left branch is the common, uncontended case — it never enters the kernel, which is why a lock that nobody fights over costs only a few nanoseconds. The right branch is contention: spin briefly in case the holder is about to release, then ask the kernel to sleep. The thing to notice is the last box: release also stays in user space unless someone is actually waiting, so **the kernel is involved only when threads really collide.**

The Python `multiprocessing.Lock` used in the measurements is built on a semaphore provided by the operating system, which is part of why taking it 800,000 times cost almost two seconds.

## 7. Memory ordering: why your clever lock is still wrong

Section 4 implied that with careful ordinary loads and stores you might still build a lock. A classic software-only algorithm (Peterson's, 1981) does achieve mutual exclusion for two threads using only loads and stores — **if** every core sees memory operations in program order. Modern processors do not promise that. To run fast they keep stores in a per-core *store buffer* and let later loads go ahead of earlier stores; x86 allows exactly this store-then-load reordering, and ARM allows more. Peterson's algorithm depends on "I set my flag, then I read yours", and the reordering lets both threads read the other's flag before their own write is visible: both enter.

The repair is a **memory barrier** (fence) instruction that forbids the reordering, and compilers may reorder too unless told not to. This is the reason the rule for ordinary programmers is simple: **use the lock primitives your language and OS provide**; they contain the atomic instruction *and* the barriers, and they are tested on the hardware you run. (Demonstrating the reordering requires running C or assembly on real hardware with tight timing; it is **not verified here**.)

## 8. Paying less for correctness: lock granularity

The lock made the counter correct and 27 times slower. Where did the time go? Into acquiring and releasing the lock 800,000 times, with four processes fighting for it. The cure is not a faster lock but **fewer acquisitions**. Each worker can count privately and add its subtotal under the lock less often ([`lock_cost.py`](../labs/lab2/lock_cost.py)):

```text
  lock taken every  lock acquisitions    result  seconds
              1 adds            800,000   800,000     2.08
             10 adds             80,000   800,000     0.24
          1,000 adds                800   800,000     0.03
        200,000 adds                  4   800,000     0.04
```

Every row is exact. Taking the lock once per 1,000 additions instead of once per addition cut the time from 2.08 s to 0.03 s — about 70 times faster — and taking it once per worker was the same speed as the unlocked, *wrong* version. The pattern generalises into three design rules:

1. **Share less.** Keep data private to a thread or process and combine at the end (this is how parallel sums, map-reduce and per-CPU counters in kernels work).
2. **Hold locks briefly and rarely.** Do the work outside the critical section; inside it, only update the shared state.
3. **Lock finer when sharing is unavoidable.** One lock for a whole hash table makes every operation wait for every other; one lock *per bucket* lets operations on different buckets proceed in parallel. The reading for this section is OSTEP Ch 29, *Locked Data Structures*.

The trade-off is real: the batched counter is **not up to date** in the middle of the run (the shared value lags behind by up to a batch minus one per worker), and finer locks mean more locks to get right — and more ways to deadlock, which is the subject of L05. Choosing the granularity is choosing how stale, how fast and how complex you are willing to be.

```mermaid
flowchart TD
    Q1{"Must several threads update the same data?"}
    Q1 -->|"no"| Private["Give each thread its own copy; combine at the end (no lock)"]
    Q1 -->|"yes"| Q2{"Is the update a single word (a counter, a flag)?"}
    Q2 -->|"yes"| Atomic["Use an atomic operation from the language library (fetch-and-add, compare-and-swap)"]
    Q2 -->|"no"| Q3{"Is the critical section very short and the holder on another core?"}
    Q3 -->|"yes"| SpinL["Spin lock, or an adaptive mutex that spins briefly first"]
    Q3 -->|"no"| Block["Blocking mutex; keep the critical section small; split the lock by data if contention is high"]
```

**How to read this diagram.** Work down the questions for one piece of shared state. The first exit is the best one — if the data need not be shared, no lock is cheaper than any lock. If it must be shared but is one word, an atomic operation is enough. Only multi-word updates need a lock, and the last question picks spinning or blocking from the expected wait. The thing to notice is that **"which lock?" is the third question, not the first**: most lock problems are solved by removing the sharing.

---

🔬 **Section Challenge — Cost and design**

**Challenge 5 (Calculation):** Using the measured table, estimate the cost of one lock acquisition-and-release under four-way contention in the `multiprocessing` version, and say what that implies for a design that takes a lock per network request at 20,000 requests per second.

<details><summary>Answer</summary>

Taking the lock every add cost 2.08 s for 800,000 acquisitions; the work itself (the unlocked run) took about 0.07 s, so roughly (2.08 − 0.07) / 800,000 ≈ **2.5 microseconds per acquisition** under contention, much of it the OS-backed semaphore. At 20,000 requests per second one lock per request costs about 20,000 × 2.5 µs = 50 ms of lock overhead per second — about 5% of one core — which is acceptable; but if every request takes the *same* lock while doing slow work inside it, throughput is capped by the critical section, not by the lock cost. The real check is how long the lock is *held*, not only how long it takes to get.

</details>

**Challenge 6 (Design):** A web service counts page views per URL in one dictionary protected by one lock. Under load, latency rises and CPU stays at 30%. Propose two changes and the trade-off of each.

<details><summary>Answer</summary>

Low CPU with rising latency means threads are **waiting on the lock**, not computing. (1) **Lock striping**: split the dictionary into, say, 64 shards by a hash of the URL, each with its own lock; unrelated URLs no longer wait for each other. Trade-off: more locks and code, and reading the total needs all shards. (2) **Per-thread counts merged periodically**: each worker increments a private dictionary and a background task merges every second into the shared one. Trade-off: counts are up to a second stale and memory grows with workers. If only totals matter, an atomic counter per URL would also work, at the cost of creating one per key.

</details>

**Challenge 7 (Scenario):** In 1997 the Mars Pathfinder lander kept resetting itself. A low-priority task held a lock on a shared bus; a high-priority task waited for it; a medium-priority task, needing no lock, kept running and starved the low-priority holder. Explain the failure and the standard fix.

<details><summary>Answer</summary>

This is **priority inversion**: the high-priority task is blocked on a lock held by a low-priority task, and the scheduler, following priorities, runs the medium-priority task instead of the holder — so the holder never finishes and never releases. The high-priority task effectively runs at the lowest priority. The fix is **priority inheritance**: while a task holds a lock that a higher-priority task wants, it temporarily runs at that higher priority, finishes its critical section and releases. On Pathfinder the operating system's mutex supported priority inheritance; enabling it remotely fixed the resets. The general lesson: locks interact with scheduling (L06), and real-time systems must choose locks with that in mind.

</details>

---

## 9. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Totals slightly off, only under load | A read-modify-write without a lock | Enumerate interleavings of the suspect code; stress test with more threads than cores | Lock or atomic, or stop sharing |
| Passes all tests, fails after an unrelated change | Race hidden by timing (as the GIL hid it) | Add switch points (`sleep(0)`) in tests; use race detectors where your language has them | Reason about orderings, not test results |
| Program hangs after an error | Lock acquired, exception thrown before release | Stack traces of the waiting threads | Always release in `finally` or use `with lock:` |
| High latency, low CPU | Contention on one coarse lock | Profile time spent waiting for the lock | Shorten critical sections, stripe the lock, share less |
| One CPU at 100% doing nothing | Spinning on a lock held by a slow or descheduled thread | `top` shows the spinner busy while nothing progresses | Block instead of spin, or spin briefly then block |
| High-priority work stalls behind low-priority work | Priority inversion | Scheduler trace shows the holder never running | Priority inheritance, or avoid sharing locks across priorities |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A race needs two cores." | On one core a timer interrupt can still arrive between the load and the store (section 1). |
| "An atomic instruction is a lock." | It protects one word; a change of several words needs a lock (section 5). |
| "Blocking is free, so always block." | Sleeping and waking cost two kernel trips and a switch (section 6). |
| "A mutex is a system call every time." | The uncontended case is one user-space instruction (section 6). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Race condition** | a result that depends on thread timing |
| **Critical section** | shared-data code that must not be interleaved |
| **Atomic instruction** | a read and write of one location as one step |
| **Compare-and-swap** | write only if the location still holds the expected value |
| **Futex** | Linux's way to sleep on a lock only when contended |
| **Lock granularity** | how much data one lock covers |
| **Priority inversion** | a high-priority task waits on a low-priority lock holder |

## 10. The lecture on one page

- Enumeration settles what can happen: two `x += 1` gave 1 or 2 in 20 orderings; the plain flag put two threads inside in some of 70.
- A passing test proves little: four threads gave 800,000 of 800,000 under the GIL, and 2,000 of 8,000 once one switch point was added.
- The test-and-set model kept at most one thread inside in all 20 orderings.
- Waiting 1 s cost a spinner 1.114 s of CPU and a blocker 0.000193 s.
- Taking the lock 800 times instead of 800,000 cut the run from 2.08 s to 0.03 s.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in parentheses.

1. A counter holds 5. Threads A and B both load it. B runs `compare-and-swap(x, 5, 6)`, then A runs the same call. What does each do, what must A do next, and what is x at the end? (5)
2. A "turn" lock: thread i waits until `turn == i`, enters, and on leaving sets `turn = 1 - i`. Does it give mutual exclusion? What fails if thread 1 is busy elsewhere and thread 0 wants the lock twice in a row? (3)
3. Threads C, A, B call `acquire` on a ticket lock in that order. In what order do they enter, and what are the next ticket and the now-serving number after A releases? (5)
4. A context switch round trip costs 5 µs. Spin or block when the holder keeps the lock 200 ns? 5 ms? A two-phase lock spins up to 5 µs, then blocks: what CPU does a 1 ms wait cost, against pure spinning? (6)

<details><summary>Answers with reasons</summary>

1. B's call finds 5 and writes 6. A's call finds 6, not 5, so it fails and changes nothing. A must reload 6 and retry with `compare-and-swap(x, 6, 7)`. x ends at 7: no update is lost.
2. Yes: only thread i can enter while `turn == i`, and `turn` changes only when i leaves (a check of every ordering of one entry each found at most one inside). Progress fails: after thread 0 leaves, `turn` is 1, so thread 0 waits for thread 1 although nobody is inside.
3. Tickets go out in arrival order: C gets 0, A gets 1, B gets 2, so they enter as C, A, B. After A releases, now-serving is 2 and the next ticket is 3.
4. For 200 ns, spin: sleeping would cost more than waiting. For 5 ms, block: spinning would burn 5 ms. The two-phase lock spends 5 µs spinning plus a 5 µs switch: 10 µs, against 1,000 µs for pure spinning, which is 100 times less.

</details>

If all four are right, do [Lab 2](../labs/LAB2_Races_And_Locks.md).

**Next:** L05 adds the other half of coordination — waiting for a *condition* rather than for a lock — and the bug that finer locking invites: deadlock.

## Reading

- OSTEP Ch 28 *Locks* (read before Lab 2).
- OSTEP Ch 29 *Locked Data Structures* (read before Exercise 8 of Sheet 2).

Chapter numbers and titles were checked against the OSTEP page (version 1.10); the contents summaries in this lecture are this course's own, not the book's.
