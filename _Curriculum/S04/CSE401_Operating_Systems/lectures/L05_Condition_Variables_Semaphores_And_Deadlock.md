> **Navigation**: [← B3-OS syllabus](../README.md) · Week 5 · Previous: [L04 Mutual exclusion and locks](L04_Mutual_Exclusion_And_Locks.md) · Lab: [Lab 3](../labs/LAB3_Producer_Consumer_And_Deadlock.md) · Exercises: [Sheet 3](../exercises/SHEET3_Synchronisation_And_Scheduling.md)

# L05 — Condition Variables, Semaphores and Deadlock

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) explain why waiting for a condition needs more than a lock and why spinning is the wrong answer; (2) write a bounded buffer with a condition variable and prove, by exhaustive enumeration, why `wait` must sit inside a `while` loop; (3) choose between `signal` and `broadcast`; (4) build the same buffer from semaphores and spot the ordering mistake that deadlocks it; (5) state the four necessary conditions for deadlock, and show that a global lock order removes the circular-wait condition; (6) build a wait-for graph and find a deadlock cycle in it; (7) write code that detects a deadlock with timeouts instead of hanging. |
| **Prerequisites** | L03 (threads share memory), L04 (races, locks, spin versus block, the interleaving enumerator) |
| **Reading** | OSTEP Ch 30 *Condition Variables*, Ch 31 *Semaphores*, Ch 32 *Concurrency Bugs* |
| **Why this matters** | Thread pools, work queues and database locks all wait for a condition, and all can wait in a circle. Section 1 shows a spinning waiter burning a full CPU through a one-second wait, section 4 shows 20 of 20 real runs failing when `wait` sits in an `if`, and section 6 shows two swapped lines leaving a buffer with 0 of 2,000 items consumed. This lecture shows how to wait without burning CPU, how to prove a wait is safe, and how to prevent or detect a circle of waits. |
| **Time and route** | 2 hours lecture, 3 hours reading. Core path: sections 1 to 4, 6 and 7. Deep dives: section 5 (signal or broadcast) and the cycle-finding code in section 7. Practice: four challenges, the self-test, then [Lab 3](../labs/LAB3_Producer_Consumer_And_Deadlock.md). |
| **Verified on** | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3, 12 logical CPUs. The scripts are in [`../labs/lab3/`](../labs/lab3/). The model checkers (`cv_model.py`, `lock_model.py`) give the same answers on every machine; timings and the thread demonstrations vary in detail, not in kind (reruns gave a spinner 1.01 to 1.10 s of CPU and a 70 ms poller a latency of 51 to 58 ms). |

---

## Before you start

Two things from L04 are used all the time.

- **Spinning and sleeping.** A spinning thread keeps a CPU busy while it waits. A sleeping thread uses none but costs a context switch to wake.
- **Enumerating every ordering.** Listing every state a program can reach settles what can happen; a short program can do the listing. Sections 4 and 7 use it.

## The big picture

```mermaid
flowchart LR
    W["A thread must wait for a condition"] --> CV["Condition variable: wait releases the lock and sleeps"]
    CV --> B["Bounded buffer: test in a while loop"]
    CV --> S["Semaphore: a counter that remembers"]
    S --> D["Swapped lines: deadlock"]
    D --> C["Four necessary conditions"]
    C --> P["Prevent: global lock order"]
    C --> T["Detect: wait-for graph"]
```

**How to read this diagram.** Start at the left box. Sections 1 to 5 cover the condition variable and the buffer, section 6 the semaphore. Section 6 ends with the swapped lines, the first deadlock; section 7 covers the other three boxes: what deadlock needs, and the two ways to deal with it.

**Three questions lead through the lecture.** What should a thread do while the condition it needs is false? Why must it test again after waking? When do waits form a circle, and how do we stop or spot one?

**The whole lecture in a few sentences.** A lock cannot make a thread wait for a condition. A condition variable can, because `wait` releases the lock and sleeps in one step, and the waiter must test again on waking because another thread may have run first. A semaphore keeps a count, so an early release is not lost. Waits can form a circle; deadlock needs four conditions, a global lock order removes one, and a cycle in the wait-for graph shows one.

---

## 1. The problem a lock cannot solve

L04 gave threads **mutual exclusion**: only one at a time inside a critical section. Many programs need something different: a thread must **wait until something is true**, and that something is made true by *another* thread.

- A consumer must wait until a producer has put an item in the buffer.
- A producer must wait until a consumer has made room.
- A worker pool must wait for work; a main thread must wait for all workers to finish.

A lock alone cannot express this. A lock answers "may I enter?", not "has the world reached the state I need?". The obvious attempt combines a lock with a loop:

```python
def get():                       # first attempt
    while True:
        with lock:
            if items:
                return items.popleft()
        # buffer empty: release the lock (so a producer can run) and try again
```

This is correct (the check and the removal happen under the lock) and wasteful. L04 measured what spinning costs, and [`poll_vs_wait.py`](../labs/lab3/poll_vs_wait.py) repeats it for a condition that becomes true after one second, with three kinds of waiter: one that spins on a flag, one that sleeps 70 ms between checks, and one that uses the mechanism of this lecture.

**Predict before you read on.** About how much CPU time does the spinner use during the one-second wait, and how late does the 70 ms poller notice the event?

```text
waiter                            CPU used in 1 s      latency
spin on the flag                         1.1016 s     0.063 ms
sleep 70 ms, check again                 0.0006 s    51.202 ms
Condition.wait()                         0.0001 s     0.099 ms
```

The spinner reacts instantly and burns a whole CPU for the wait. The poller uses almost no CPU but notices the event up to 70 ms late. Here it is about 50 ms late each time, and that is not chance: its checks fall at 70, 140, ... 980 and 1,050 ms, so the first check after the 1,000 ms event is the one at 1,050 ms (three reruns gave 52 to 56 ms, the extra few ms being the sleeps running slightly long). The spinner's roughly 1 s of CPU is one core kept busy for the whole wait. Neither suits a system with thousands of events per second. We want a waiter that **uses no CPU while waiting and wakes the moment the condition changes**: the kernel must put it to sleep and someone must wake it. The third row shows it. The mechanism is the **condition variable**.

## 2. Condition variables

A **condition variable** is a queue of sleeping threads attached to a lock. It has three operations:

| Operation | What it does |
| --- | --- |
| `wait(lock)` | **Atomically** release the lock and put the caller to sleep on the queue; when woken, **re-acquire the lock** before returning |
| `signal()` (`notify` in Python) | Wake one thread sleeping on the queue, if any |
| `broadcast()` (`notify_all`) | Wake every thread sleeping on the queue |

The condition itself is **not** stored in the condition variable. It is ordinary program state, such as "the buffer is non-empty", protected by the lock. The condition variable only provides the sleeping and the waking.

Why must `wait` release the lock **atomically** with going to sleep? Suppose it did the two steps separately: release, then sleep. In the gap between them a producer could acquire the lock, put an item, signal — and find nobody sleeping yet. The consumer then goes to sleep and waits for a signal that has already been sent: a **lost wakeup**, and the consumer sleeps forever although the buffer is full. Making release-and-sleep one indivisible step closes the gap, the same move L04 made when it merged "check the flag" and "set the flag" into one atomic test-and-set.

```mermaid
sequenceDiagram
    participant C as Consumer
    participant L as Lock plus condition variable
    participant P as Producer
    C->>L: acquire lock
    C->>C: test: buffer is empty
    C->>L: wait (release lock and sleep, one atomic step)
    Note over C: asleep, uses no CPU
    P->>L: acquire lock
    P->>P: put item, buffer is now non-empty
    P->>L: signal (consumer becomes runnable)
    P->>L: release lock
    L-->>C: wake, re-acquire lock
    C->>C: test the condition again
    C->>L: release lock
```

**How to read this diagram.** Time runs downward. The consumer finds the buffer empty and calls `wait`, which hands back the lock and sleeps in one step, so the producer can get in. The producer changes the state, signals and releases. The consumer wakes, but only *after* the producer's release does it hold the lock again, and then it tests the condition a second time. The thing to notice is the last test: **being woken is a hint that the condition may be true, not a promise that it still is**. Section 4 proves why.

## 3. The bounded buffer

The standard exercise is the **bounded buffer** (producer–consumer queue): a queue of fixed capacity N. A producer calls `put(x)`, which must wait while the buffer is full; a consumer calls `get()`, which must wait while it is empty. The buffer sits between two stages of a pipeline (a network reader and a parser, a log writer and a disk) and the bound keeps a fast producer from consuming all memory.

Two conditions, one lock:

```python
import threading, collections

class BoundedBuffer:
    def __init__(self, capacity):
        self.items = collections.deque()
        self.capacity = capacity
        self.lock = threading.Lock()
        self.not_empty = threading.Condition(self.lock)    # consumers wait here
        self.not_full  = threading.Condition(self.lock)    # producers wait here

    def put(self, x):
        with self.lock:
            while len(self.items) == self.capacity:        # WHILE, not if (Section 4)
                self.not_full.wait()
            self.items.append(x)
            self.not_empty.notify()                         # one more item: wake one consumer

    def get(self):
        with self.lock:
            while not self.items:
                self.not_empty.wait()
            x = self.items.popleft()
            self.not_full.notify()                          # one more free slot: wake one producer
            return x
```

Three design points. The two condition variables share **one lock**, because the state they describe (`items`) is one thing. Each operation tests its condition, waits if it is false, changes the state, and signals the *opposite* condition, because the change it made may be what the other side was waiting for. And `wait` is called **inside** the `with lock:` block, because `wait` needs to release a lock the caller holds.

## 4. Why `while`, not `if`: a proof

The code above tests the condition in a `while` loop. Many textbook sketches use `if`. Both look right, and the difference is exactly the "hint, not promise" of the diagram. Do not take it on authority; **enumerate**, as L04 did.

The script [`cv_model.py`](../labs/lab3/cv_model.py) models one producer and two consumers as a state machine: the buffer count, who owns the lock, which threads sleep in `wait`, and every thread's position in its program. The producer puts two items (locking, putting, signalling, unlocking each time); each consumer takes one. A breadth-first search visits **every reachable state**. The consumer is written twice: with `if count == 0: wait()` and with `while count == 0: wait()`. Run it:

```text
wait() inside `if`: 111 reachable states; consume-from-empty reachable: True; thread stuck forever reachable: False
  shortest trace to the bug:
     C1: lock
     C1: sees empty, wait() (unlocks, sleeps)
     P: lock
     P: put (count 0->1)
     P: signal wakes C1
     P: unlock
     C2: lock
     C2: sees count=1, goes on
     C2: take (count 1->0)
     C2: unlock
     C1: wakes, re-acquires lock
     C1: TAKES FROM EMPTY BUFFER
wait() inside `while`: 109 reachable states; consume-from-empty reachable: False; thread stuck forever reachable: False
```

The first trace is the bug in twelve steps. Consumer C1 finds the buffer empty and sleeps. The producer puts an item and signals, which makes C1 runnable, but C1 must still win the lock; the producer unlocks and **C2, which was not waiting at all, arrives, takes the lock first and takes the item**. When C1 finally re-acquires the lock it believes its condition is true — it was signalled — but the item is gone, and it removes from an empty buffer. With `while`, C1 tests again, sees the count is 0, and goes back to sleep: in all 109 reachable states of the `while` version no consumer ever takes from an empty buffer and no thread is left stuck.

The proof reads: **between the signal and the moment the waiter holds the lock again, any other thread may run and invalidate the condition.** Therefore the condition must be re-tested after every return from `wait`, which is what `while` does. A second reason, independent of this trace: some systems (POSIX `pthread_cond_wait` is specified to allow it) may wake a waiter **spuriously**, with no signal at all. Both reasons lead to the same rule:

> **Always wait in a loop that re-tests the condition.** `while not condition: cv.wait()`.

The model is an abstraction, so check it against real threads. [`cv_threads.py`](../labs/lab3/cv_threads.py) runs one producer and eight consumers on a Python `Condition`, once with `if` and once with `while`, 20 runs each, with the interpreter asked to switch threads often:

```text
if   : 20 of 20 runs raised an error,  0 of 20 hung
while:  0 of 20 runs raised an error,  0 of 20 hung
```

(The same result appeared under `taskset -c 0,1`.) The error is `IndexError`, the real version of "takes from an empty buffer". The bug is not rare: in this setting it appears in every run, which is why the Lab 3 checker can catch it reliably.

```mermaid
flowchart TD
    A["Thread holds the lock and tests the condition"] -->|"condition true"| Do["Use the shared state, signal others, release the lock"]
    A -->|"condition false"| W["wait(): release the lock and sleep"]
    W --> Woken["Woken (signal, broadcast or spuriously)"]
    Woken --> Re["Re-acquire the lock: other threads may have run meanwhile"]
    Re --> A
```

**How to read this diagram.** Start at the top box: every use of the shared state begins with a test under the lock. If the condition is false, the thread waits; when it is woken it first gets the lock back and then goes **back to the top and tests again**. The thing to notice is the arrow from "Re-acquire the lock" to the test: it is the loop, and with `if` that arrow does not exist.

---

🔬 **Section Challenge — Condition variables**

**Challenge 1 (Reasoning):** In `put`, a developer moves `self.not_empty.notify()` to *before* `self.items.append(x)` (still inside the lock). Is the buffer still correct? Why or why not?

<details><summary>Answer</summary>

Yes, still correct. The signalling thread **holds the lock** until the end of `put`, so a woken consumer cannot run its test until the append is done: it has to re-acquire the lock first, and the lock is released only when the `with` block ends. The `while` loop would also protect against any case where the order mattered. What matters is not the order of two lines but that the shared state is read and written only under the lock.

</details>

**Challenge 2 (Prediction):** Remove the `not_full.notify()` from `get` but keep everything else. With capacity 2, one producer and one consumer, what happens, and why does it not show up if the buffer is rarely full?

<details><summary>Answer</summary>

When the buffer fills, the producer sleeps in `not_full.wait()` and the consumer never signals it, so the producer **sleeps forever**. It stays hidden whenever the buffer is never full (a slow producer, a large capacity), because the bug is on the full-buffer path only. This is a **missing wake-up**, the sibling of the lost wake-up of Section 2; a test that forces the full condition, with a timeout, finds it.

</details>

---

## 5. Signal or broadcast?

`signal` wakes one waiter, `broadcast` all of them. With `while` loops both are *correct* in the bounded buffer; they differ in cost and in one failure.

- **`signal` is cheaper** and enough when every waiter waits for the *same* condition and one state change satisfies exactly one of them. It is **unsafe when waiters wait for different conditions on the same condition variable**: the signal may wake a thread that cannot use it, which sleeps again, while the thread that could proceed is never woken (Sheet 3, Exercise 5). That is why the buffer above uses **two** condition variables.
- **`broadcast` is safe for correctness** with loops, at the price of a **thundering herd**: with 1,000 waiters and one item, 999 wake for nothing. It is needed when one change can satisfy *many* waiters (the last worker finishing releases everyone waiting for it).

Rule of thumb: one condition per condition variable; `signal` when one waiter can proceed, `broadcast` when many can or when unsure. A spurious wake-up costs microseconds, a missed one costs a hang.

## 6. Semaphores

Dijkstra's **semaphore** (1965) packs a lock, a counter and a waiting queue into one object. It holds a non-negative integer, and has two operations:

| Operation | Also called | Meaning |
| --- | --- | --- |
| `acquire()` | `P`, `wait`, `down` | If the value is greater than 0, decrement it and continue; otherwise sleep until it is |
| `release()` | `V`, `post`, `signal`, `up` | Increment the value and wake one sleeper if any |

The initial value decides the role: **1** gives a binary semaphore, which acts as a lock (it has no owner: any thread may release it, unlike a POSIX mutex, which only its owner may unlock); **N** gives a counting semaphore for N units of a resource (free slots, pool connections); **0** gives an ordering tool, "wait until another thread has released once", a signal that is remembered as a count, with no shared data.

The bounded buffer from semaphores uses one of each kind: a binary semaphore `mutex` protecting the deque, a counting semaphore `empty` initialised to the capacity (free slots) and a counting semaphore `full` initialised to 0 (filled slots). `put` takes a free slot, then the mutex, appends, releases the mutex, then announces a filled slot. `get` is the mirror. The code is in [`sem_buffer.py`](../labs/lab3/sem_buffer.py):

```python
def put(self, x):
    self.empty.acquire()        # wait for a free slot  (sleeps if the buffer is full)
    self.mutex.acquire()        # then take the lock
    self.items.append(x)
    self.mutex.release()
    self.full.release()         # announce one more filled slot

def get(self):
    self.full.acquire()         # wait for a filled slot (sleeps if the buffer is empty)
    self.mutex.acquire()
    x = self.items.popleft()
    self.mutex.release()
    self.empty.release()        # announce one more free slot
    return x
```

Note the division of labour: the **counting** semaphores do the waiting that the condition variables did, and the counts replace the test `len(items) == capacity`, so the semaphore buffer needs no `while` re-test and does not lose a wake-up (the count remembers a `release` that came before the `acquire`). The binary semaphore does the mutual exclusion. A condition variable is stateless — a signal with nobody waiting is forgotten — and a semaphore is stateful, which is why it needs no `while`.

### The two-line swap

Swap the first two lines of `put` and `get` so that the buffer takes the **mutex first** and then waits for a slot. The code looks like a harmless reordering.

**Predict before you read on.** The buffer holds 4 items and a producer and a consumer each handle 2,000. How many does the swapped version consume, and which thread sleeps while holding the mutex?

Run [`sem_buffer.py`](../labs/lab3/sem_buffer.py), which executes both versions with a one-second timeout on every `acquire` so that a hang is reported instead of suffered:

```text
correct order: consumed 2000 of 2000 items, in order: True, stuck: []
swapped order: consumed 0 of 2000 items, timed out in: ['consumer', 'producer']
```

The swapped version consumes **nothing**. A probe copy of the same code with shorter timeouts, run 20 times, gave the same result every time: the producer completed exactly 4 puts (the capacity), the consumer took 0, and both timed out. So the producer is the one holding the mutex: its fifth `put` takes the mutex, finds no free slot and sleeps **holding the mutex**, and the consumer needs that mutex to take the item that would free a slot. Each waits for something only the other can do. (The reverse start also deadlocks: a consumer that takes the mutex first sleeps on an empty buffer while holding it.) This is **deadlock**, and it is the subject of the second half of the lecture. The lesson for semaphores: *never sleep on a semaphore (or any blocking call) while holding a lock that the thread you are waiting for needs.*

### A short note: readers and writers

A **readers–writers lock** allows any number of readers at once, or one writer alone. If readers are always let in while any reader is inside, a steady stream of readers **starves** a waiting writer; if a waiting writer blocks new readers, readers can wait long instead. Which policy to pick is a measurable design decision. The lock adds bookkeeping to every acquire, so it pays off only when critical sections are long and reads dominate.

---

🔬 **Section Challenge — Semaphores**

**Challenge 3 (Calculation):** A pool of 3 database connections is guarded by `Semaphore(3)`. Five threads each do `acquire()`, hold a connection for 2 s, then `release()`. When does the last thread finish?

<details><summary>Answer</summary>

The first three threads acquire at time 0 (the value goes 3 → 0) and finish at 2 s. The other two block on `acquire`; each is woken as a connection is released at 2 s (value 0 → 1 → 0), runs for 2 s and finishes at **4 s**. In general the finish time is ceil(5/3) × 2 s = 4 s. A binary semaphore (`Semaphore(1)`) would serialise all five: 10 s.

</details>

---

## 7. Deadlock

Section 6's swapped buffer stopped forever. In general, a set of threads is **deadlocked** when each waits for something that only another thread in the set can provide, so none can ever proceed. The system is not slow, it is *finished* without having finished the work, and — as with races — it may happen once in a thousand runs.

The simplest picture is two locks and two threads taking them in opposite orders. [`deadlock_demo.py`](../labs/lab3/deadlock_demo.py) arranges the unlucky schedule exactly (a barrier makes both threads hold their first lock before either asks for the second) and uses `acquire(timeout=1.0)` for the second lock, so that the deadlock is **detected** rather than hanging the machine:

```text
T1 takes A then B; T2 takes B then A  (1.00 s)
    T1: holds A, gave up waiting for B after 1.0 s -> DEADLOCK suspected
    T2: holds B, gave up waiting for A after 1.0 s -> DEADLOCK suspected
T1 takes A then B; T2 takes A then B  (0.00 s)
    T1: got both locks
    T2: got both locks
```

With opposite orders neither thread gets its second lock; with the same order both finish at once. Before fixing deadlocks, say precisely what they need.

### The four necessary conditions

A deadlock can occur only if **all four** hold at the same time (Coffman, Elphick and Shoshani, 1971):

| Condition | Meaning | In the two-lock example |
| --- | --- | --- |
| **Mutual exclusion** | A resource is held by at most one thread | A lock can have one owner |
| **Hold and wait** | A thread holds one resource while waiting for another | T1 holds A, waits for B |
| **No preemption** | A resource cannot be taken from its holder; only the holder releases it | Nobody can force T1 to drop A |
| **Circular wait** | There is a cycle of threads, each waiting for a resource held by the next | T1 waits for T2 who waits for T1 |

These are *necessary*: **break any one and deadlock is impossible.** That turns deadlock handling into a menu.

| Condition removed | Technique | Cost |
| --- | --- | --- |
| Mutual exclusion | Lock-free structures; make the resource shareable (read-only data) | Hard to design; not possible for every resource |
| Hold and wait | Acquire **all** locks at once (one big lock, or try-lock all and back off) | Less parallelism; risk of livelock when backing off |
| No preemption | Use `acquire(timeout)`, give up and release what you hold, then retry | Needs retry logic and idempotent work |
| Circular wait | **Impose a global order** on all locks and always acquire in that order | Needs discipline; the order must be known |

### Prevention by lock ordering: a proof

The practical champion is the global order, because it needs no runtime support. **Claim:** if every thread acquires locks in strictly increasing order of a fixed numbering, no cycle of waiting threads can exist.

*Proof.* Suppose a cycle exists: threads T₁, …, T_k where each T_i waits for a lock w_i that is held by T_{i+1} (indices taken modulo k, so T_k waits for a lock held by T₁). Thread T_{i+1} holds w_i and is itself waiting for w_{i+1}. Because T_{i+1} acquires locks in increasing order, the lock it requests next must be numbered higher than every lock it already holds, in particular higher than w_i: number(w_i) < number(w_{i+1}). Chaining this around the cycle gives number(w₁) < number(w₂) < … < number(w_k) < number(w₁), a number smaller than itself. That is a contradiction, so no cycle, and hence no deadlock, can exist. ∎

The model check agrees. [`lock_model.py`](../labs/lab3/lock_model.py) enumerates **every** reachable state of two threads that each lock two locks, work and unlock, and counts the states where nothing can move but someone is unfinished:

```text
A: L1 then L2    B: L2 then L1   (opposite orders): 19 reachable states, 1 deadlocked
   shortest path into it: A: lock L1 ; B: lock L2
A: L1 then L2    B: L1 then L2   (same order)     : 16 reachable states, 0 deadlocked
```

(The script also checks three threads in a ring: 87 states, 1 deadlock; and after the global-order fix 72 states, 0 deadlocks; see Sheet 3, Exercise 6.)

```mermaid
flowchart LR
    T1["Thread 1"] -->|"holds"| A["Lock A"]
    T2["Thread 2"] -->|"holds"| B["Lock B"]
    T1 -->|"waits for"| B
    T2 -->|"waits for"| A
```

**How to read this diagram.** Each lock points to nothing; each thread has a "holds" arrow to the lock it owns and a "waits for" arrow to the lock it wants. Follow the arrows: Thread 1 holds A and waits for B; B is held by Thread 2, which waits for A, which Thread 1 holds. The path returns to where it started. The thing to notice is that **the cycle is the deadlock**: remove any single arrow, for example by making Thread 2 take A first, and the loop opens.

### Dining philosophers: the cycle in disguise

Five philosophers sit at a round table with one fork between each pair of neighbours. To eat, a philosopher needs both adjacent forks. The "obvious" program — pick up the left fork, then the right — is exactly the circular wait: if all five pick up their left fork at once, each waits for the right fork, which is the left fork of the next philosopher, and the five waits form a ring. [`philosophers.py`](../labs/lab3/philosophers.py) forces that schedule with a barrier and gives each philosopher a one-second patience; the second row repairs it with **lock ordering** (every philosopher takes the lower-numbered fork first, so philosopher 4 reverses its order and the ring is broken):

```text
left-first           meals eaten [0, 0, 0, 0, 0]  gave up: [0, 1, 2, 3, 4]  (1.00 s)
lowest-number-first  meals eaten [3, 3, 3, 3, 3]  gave up: nobody  (0.00 s)
```

Left-first: nobody eats, all five give up. Lowest-number-first: every philosopher eats all three meals, immediately. The one philosopher whose behaviour changes is number 4, whose left fork is 4 and right fork is 0: it now reaches for fork 0 first, which opens the ring.

### Avoidance, briefly

**Prevention** removes a necessary condition by construction. **Avoidance** keeps all four possible but refuses a request that could lead into a deadlock: in Dijkstra's **banker's algorithm** each thread declares its maximum need in advance and a request is granted only if some order still lets every thread finish. It is rarely used in general-purpose systems, because threads cannot state their maximum needs and the safety check is expensive.

### Detection: the wait-for graph

When prevention is too restrictive, **detect and recover**. Build the **wait-for graph**: one node per thread, an edge T → U meaning "T is waiting for a lock U holds". **A deadlock exists exactly when the graph has a cycle** (for locks with one holder each). Databases do this routinely and recover by aborting one transaction of the cycle (the "victim"), whose release lets the others continue.

Because a thread waits for at most one lock and a lock has at most one holder, each node here has at most **one** outgoing edge, so finding a cycle is just walking the pointers and noticing when the walk revisits a node. [`waitfor_live.py`](../labs/lab3/waitfor_live.py) wraps locks so that it records who holds and who waits, forms a ring of three threads (T1 holds A, wants B; T2 holds B, wants C; T3 holds C, wants A), adds a fourth thread that waits for A but is not in the ring, and then takes a snapshot:

```text
wait-for graph (thread -> thread it waits for): {'T1': 'T2', 'T2': 'T3', 'T3': 'T1', 'T4': 'T1'}
cycle found: ['T3', 'T1', 'T2']
after the timeouts: {}
```

The core of the detector is a few lines:

```python
def find_cycle_one_edge(graph):          # graph: node -> the one node it waits for
    for start in graph:
        path, node = [], start
        while node in graph and node not in path:
            path.append(node); node = graph[node]
        if node in path: return path[path.index(node):]    # the part of the walk that loops
    return None
```

Notice what the output says. The cycle contains T1, T2 and T3. **T4 is blocked too** but is *not on* the cycle: it is a victim of the deadlock, not a cause, and aborting T4 would not help. The walk from T4 enters the ring and the code returns only the looping part, `path[path.index(node):]`. When a thread can wait for several things (several units of a resource), a node has many outgoing edges and the detector must search the whole graph with depth-first search and a "currently on the path" mark; that general version is the graded Task B of Lab 3. Some systems run detection periodically, some after a wait has lasted a while, some on every wait; the cost grows with the graph.

```mermaid
flowchart LR
    T1["T1"] -->|"waits for"| T2["T2"]
    T2 -->|"waits for"| T3["T3"]
    T3 -->|"waits for"| T1
    T4["T4"] -->|"waits for"| T1
```

**How to read this diagram.** This is the graph the program printed. Follow T1 → T2 → T3 → T1: that is the cycle. T4 enters the ring from outside and never leaves it. The thing to notice is that **a blocked thread is not necessarily deadlocked-in-a-cycle**; the cycle is the part to break, and aborting one thread of the cycle breaks it: aborting T3 releases C, which lets T2 finish, then T1, and finally T4.

---

🔬 **Section Challenge — Deadlock**

**Challenge 4 (Classification):** For each, say which of the four conditions it removes: (a) a single global lock for all data; (b) `lock.acquire(timeout=0.1)` and, on failure, release everything and start over; (c) acquiring locks in order of memory address; (d) a persistent read-only configuration shared by all threads without locks.

<details><summary>Answer</summary>

(a) **Hold and wait**: a thread never holds one resource while waiting for another, since there is only one. (b) **No preemption**: the thread voluntarily gives up what it holds when it cannot proceed — the effect of taking it away. (c) **Circular wait**: a total order forbids cycles, by the proof above. (d) **Mutual exclusion**: nothing is exclusive, because no lock is taken at all. Each prevents deadlock; each has a cost — (a) serialises all work, (b) can livelock (two threads backing off in step forever, cured by random delays), (c) needs every path to know its locks up front, (d) works only for data that never changes.

</details>

---

## 8. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Occasional `IndexError` or "pop from empty" in a queue shared by consumers | `if` around `wait()`: another consumer got in between wake-up and re-lock | Model or stress test as in Section 4 | `while cond: wait()` |
| Program hangs, CPU at 0%, some threads waiting | Missed wake-up (no `notify` after a state change) or lost wake-up (release and sleep not atomic) | Thread dump: threads blocked in `wait` while the condition is already true | Signal after every change that can make a waiter's condition true; use the library `wait` |
| Producer blocked forever once the buffer fills | `put` signals `not_empty` but `get` never signals `not_full` | Test with capacity 1 and more items than capacity | Signal the *opposite* condition on every state change |
| Hang with CPU at 0% and two locks involved | Deadlock: opposite lock orders | Thread dump, wait-for graph, cycle | Global lock order; `acquire(timeout)` plus logging |
| Semaphore value drifts above its capacity | An extra `release` on an error path | Log the value; assert it never exceeds the initial value | `try/finally` around paired acquire/release; prefer a bounded semaphore (`BoundedSemaphore`) |
| Deadlock appears only after adding a feature | A new code path takes the old locks in another order | Review every path that takes more than one lock | Document the order; assert it in debug builds |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "Each condition variable needs its own lock." | The two buffer conditions share the one lock that guards the state (section 3). |
| "A binary semaphore is just a mutex." | It has no owner, so any thread may release it: good for ordering, risky for exclusion (section 6). |
| "A timeout on `acquire` fixes a deadlock." | It only reports one; recovery means releasing what you hold and retrying (section 7). |
| "The lock order must follow the order the work happens in." | Any fixed numbering works; the proof uses only "smaller than" (section 7). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Condition variable** | a queue of sleeping threads attached to a lock |
| **Lost wakeup** | a signal sent before the waiter is asleep, so nobody wakes it |
| **Spurious wakeup** | a wake-up with no signal, which POSIX allows |
| **Semaphore** | a counter whose `acquire` sleeps while the count is 0 |
| **Deadlock** | threads that each wait for something only another of them can give |
| **Wait-for graph** | an edge T to U when T waits for a lock U holds |

## 9. The lecture on one page

- Spinning through a 1 s wait used about 1.0 to 1.1 s of CPU; `Condition.wait()` used 0.0001 s.
- The `if` buffer reached "take from empty" in 12 steps and failed in 20 of 20 real runs; the `while` buffer never did in 109 states.
- The semaphore buffer moved 2,000 of 2,000 items; with two lines swapped it moved none.
- Opposite lock orders left 1 of 19 states deadlocked, the same order 0 of 16.
- The wait-for graph showed the ring T1, T2, T3 and T4 blocked behind it.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in parentheses.

1. A semaphore buffer has capacity 3 (`empty` = 3, `full` = 0, `mutex` = 1). A producer makes five `put` calls and no consumer runs. Where does it sleep, and what are `empty` and `full`? One `get` then runs: what are they once the producer has finished its next put? (6)
2. T1 holds A and wants B; T2 holds B and wants C; T3 holds C and is running; T4 holds D and wants A; T5 holds E and wants D. Is there a deadlock? Then T3 asks for A: who is on the cycle, and who is blocked but off it? (7)
3. Five philosophers pick up the left fork first, but a semaphore lets only four sit down. Which of the four conditions fails, and why can one seated philosopher always eat? (7)

<details><summary>Answers with reasons</summary>

1. Puts 1 to 3 succeed (`empty` 3 to 0, `full` 0 to 3). The fourth sleeps at `empty.acquire()`, before it takes the mutex, so the mutex is free. After one `get` (`empty` 1, `full` 2) the producer wakes and finishes put 4: `empty` 0, `full` 3. Put 5 then sleeps.
2. No deadlock yet. The waits form a chain T5, T4, T1, T2, T3 that ends at T3, which waits for nothing; when T3 finishes and releases C, the others go in turn. Once T3 wants A it waits for T1, and T1, T2, T3 form a cycle. T4 and T5 are blocked behind it but are not on it, so aborting them would not help.
3. Circular wait fails. With four seated, a stuck state would need every seated philosopher to hold exactly their left fork, so only four forks are held and a fifth is free: the left fork of the empty seat. The seated philosopher just before that seat has it as their right fork, so even if all four hold their left forks, that philosopher takes it, eats and then releases both forks. Enumerating every reachable state for each choice of empty seat (with the moves lock left, lock right, then release both forks in one step; the separate unlocks of `lock_model.py` give larger counts, 436 and 1,743) found 178 states and no deadlock; five seated found 573 states with one deadlock. The counts depend on how the steps are modelled; the deadlock result does not.

</details>

If all three are right, do [Lab 3](../labs/LAB3_Producer_Consumer_And_Deadlock.md).

**Next:** L06 moves from "who waits for whom" to "who runs next": CPU scheduling, and the metrics each policy optimises. Lab 3 asks you to build the bounded buffer and a deadlock detector yourself, with a checker that catches the `if`-instead-of-`while` bug.

## Reading

- OSTEP Ch 30 *Condition Variables* (before this lecture).
- OSTEP Ch 31 *Semaphores* (before Lab 3).
- OSTEP Ch 32 *Concurrency Bugs* (after Section 7).

Chapter numbers and titles were checked against the OSTEP page (version 1.10); the contents summaries in this lecture are this course's own, not the book's. The four-conditions list is from E. G. Coffman, M. J. Elphick and A. Shoshani, "System Deadlocks", ACM Computing Surveys, 1971; the banker's algorithm and the semaphore are due to E. W. Dijkstra; the citation details were written from memory and not re-checked here.
