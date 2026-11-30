> **Navigation**: [← B3-OS syllabus](../README.md) · Week 5 · Lecture: [L05 Condition variables, semaphores and deadlock](../lectures/L05_Condition_Variables_Semaphores_And_Deadlock.md) · Exercises: [Sheet 3](../exercises/SHEET3_Synchronisation_And_Scheduling.md)

# Lab 3 — Producer–Consumer and Deadlock

| | |
| --- | --- |
| **Goal** | Prove with a model checker why a condition variable needs a `while` loop, watch the bug in real threads, reproduce a deadlock safely with timeouts, then implement a bounded buffer and a deadlock detector that a checker tests. |
| **Outcomes tested** | B3-OS outcome 5 |
| **Time** | about 4 hours |
| **Environment** | Linux or WSL2 Ubuntu 24.04, Python 3.12, at least 2 CPU cores. Nothing to install or download. |
| **Files** | Everything is in [`lab3/`](lab3/): `cv_model.py`, `cv_threads.py`, `poll_vs_wait.py`, `sem_buffer.py`, `lock_model.py`, `deadlock_demo.py`, `waitfor_live.py`, `philosophers.py`, your starter `lab3_student.py`, and the checker `check_lab3.py`. (The lecture L03 scripts `shared_or_private.py`, `create_cost.py`, `cpu_bound.py` and `io_overlap.py` live in the same folder; they are not part of this lab.) |
| **Graded by** | `python3 check_lab3.py lab3_student.py` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | WSL2 Ubuntu 24.04, kernel 6.6.87, Python 3.12.3, 12 logical CPUs, and again restricted to two cores with `taskset -c 0,1`. Timings on your machine will differ; the correctness results must not. |

## Setup

From this course's `labs/` folder (in WSL the repository is under `/mnt/<drive>/...`):

```bash
cp -r lab3 ~/os-lab3 && cd ~/os-lab3
python3 --version        # expected: Python 3.12.x (3.10 or newer works)
nproc                    # expected: 2 or more
```

**Safety rule for this lab.** Every script that can deadlock uses `acquire(timeout=...)` or `join` with a timeout, so a deadlock is *reported*, not suffered. When you write your own deadlock experiments, do the same: a plain `with lock:` on a deadlocked lock waits forever and you can only stop it with Ctrl-C.

## Step 1 — Spinning, polling and waiting

```bash
python3 poll_vs_wait.py
```

**Expected output** (the latency of the middle row depends on where in its sleep the waiter is when the event happens):

```text
waiter                            CPU used in 1 s      latency
spin on the flag                         1.1016 s     0.063 ms
sleep 70 ms, check again                 0.0006 s    51.202 ms
Condition.wait()                         0.0001 s     0.099 ms
```

**Check:** the spinner's CPU must be close to 1 s; the `Condition` waiter's CPU must be below 0.01 s. **Do:** explain in one sentence why the poller's latency can be anything from 0 to 70 ms.

## Step 2 — Prove why `wait` needs `while` (predict, then run)

**Predict first.** One producer puts two items; two consumers take one each. Each consumer tests "buffer empty?" and calls `wait()` if so. Can a consumer ever remove from an empty buffer if it tests with `if`? With `while`? Write down yes or no for each, then run:

```bash
python3 cv_model.py
```

**Expected output:**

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

**Check:** your prediction for both versions must match. **Do:** in the trace, mark the line where the condition stopped being true, and the line where the consumer acted on the stale test.

## Step 3 — The same bug in real threads

```bash
python3 cv_threads.py
```

**Expected output:**

```text
if   : 20 of 20 runs raised an error,  0 of 20 hung
while:  0 of 20 runs raised an error,  0 of 20 hung
```

**Check:** the `if` row must show errors in most runs and the `while` row none. **Do:** edit `cv_threads.py` to call `notify_all()` instead of `notify()` and run again. Does the bug go away in the `if` row? (It does not: the run still printed `if   : 20 of 20 runs raised an error`, because waking more threads gives more threads the chance to act on a stale test.)

## Step 4 — Semaphores and a two-line swap (predict, then run)

```bash
python3 sem_buffer.py
```

**Predict:** the second run swaps the order of two `acquire` calls in `put` and `get`. How many items will be consumed? **Expected output:**

```text
correct order: consumed 2000 of 2000 items, in order: True, stuck: []
swapped order: consumed 0 of 2000 items, timed out in: ['consumer', 'producer']
```

**Check:** you can state which lock each thread holds while it sleeps. **Do:** draw the "holds / waits for" arrows for the swapped version (the diagram in L05 Section 7 is the template).

## Step 5 — Every schedule of two locks

```bash
python3 lock_model.py
```

**Expected output:**

```text
A: L1 then L2    B: L2 then L1   (opposite orders): 19 reachable states, 1 deadlocked
   shortest path into it: A: lock L1 ; B: lock L2
A: L1 then L2    B: L1 then L2   (same order)     : 16 reachable states, 0 deadlocked
A: L0,L1  B: L1,L2  C: L2,L0   (a ring of three)  : 87 reachable states, 1 deadlocked
   shortest path into it: A: lock L0 ; B: lock L1 ; C: lock L2
A: L0,L1  B: L1,L2  C: L0,L2   (global order)     : 72 reachable states, 0 deadlocked
```

**Check:** a deadlock needs only as many steps as there are threads (each takes its first lock). **Do:** Sheet 3, Exercise 6 asks why the ordered system has fewer states.

## Step 6 — A real deadlock, detected

```bash
python3 deadlock_demo.py
```

**Expected output:**

```text
T1 takes A then B; T2 takes B then A  (1.00 s)
    T1: holds A, gave up waiting for B after 1.0 s -> DEADLOCK suspected
    T2: holds B, gave up waiting for A after 1.0 s -> DEADLOCK suspected
T1 takes A then B; T2 takes A then B  (0.00 s)
    T1: got both locks
    T2: got both locks
```

**Check:** the first block takes about one second (the timeout), the second block finishes at once. **Do:** change the timeout to 3 seconds and confirm the first block now takes about 3 seconds.

## Step 7 — Read a deadlock from a wait-for graph

```bash
python3 waitfor_live.py
```

**Expected output** (the starting point of the cycle can differ):

```text
wait-for graph (thread -> thread it waits for): {'T1': 'T2', 'T2': 'T3', 'T3': 'T1', 'T4': 'T1'}
cycle found: ['T3', 'T1', 'T2']
after the timeouts: {}
```

**Check:** T4 is waiting but is not in the returned cycle. **Do:** explain why aborting T4 would not break the deadlock.

## Step 8 — Dining philosophers

```bash
python3 philosophers.py
```

**Expected output:**

```text
left-first           meals eaten [0, 0, 0, 0, 0]  gave up: [0, 1, 2, 3, 4]  (1.00 s)
lowest-number-first  meals eaten [3, 3, 3, 3, 3]  gave up: nobody  (0.00 s)
```

**Check:** in the second row all five philosophers eat three meals. **Do:** point at the one philosopher whose fork order differs between the two rows and say why that breaks the ring.

## Step 9 — Graded tasks

Open `lab3_student.py` and implement:

- **Task A** `BoundedBuffer(capacity)` with `put(x)` and `get()`. FIFO; many producers and many consumers may call it at once; `put` sleeps while the buffer is full and `get` sleeps while it is empty. Use `threading.Condition` and test every condition in a `while` loop; keep the items in `self.items`. No `time.sleep` polling.
- **Task B** `find_deadlock(wait_for)`: `wait_for` maps a thread name to the names it waits for. Return a cycle as a list of nodes `[n0, n1, ...]` where each node waits for the next and the last waits for the first, or `None` if there is no cycle. Threads that only wait *for* a cycle are not part of it. It must handle a chain of 5,000 nodes (no recursion).

The checker runs everything under timeouts, so a wrong implementation fails instead of hanging:

```bash
python3 check_lab3.py lab3_student.py ; echo "exit=$?"
```

**Expected when done:**

```text
[PASS] A single-thread FIFO order: got [1, 2, 3], expected [1, 2, 3]
[PASS] A uses a Condition, no sleep() polling: uses threading.Condition and never calls sleep()
[PASS] A get() sleeps on an empty buffer (no spinning): blocked using 0.000 s of CPU, then returned [7]
[PASS] A put() sleeps on a full buffer: first=1, rest=[2, 3], expected 1 and [2, 3]
[PASS] A no exceptions under load: none
[PASS] A no hang under load (4 producers, 4 consumers): all 8 threads finished
[PASS] A every item consumed exactly once: every one of the 2000 items consumed exactly once
[PASS] A buffer never exceeded capacity 3: largest length seen 3
[PASS] A 1 producer, 8 consumers (needs `while`): 3 rounds of 1 producer and 8 consumers all correct
[PASS] B empty graph has no cycle: returned None, expected None
[PASS] B chain a->b->c has no cycle: returned None, expected None
[PASS] B diamond a->{b,c}->d is not a cycle: returned None, expected None
[PASS] B two threads waiting for each other: returned ['T1', 'T2']
[PASS] B a thread waiting for itself: returned ['a']
[PASS] B cycle reached through a tail (a,b,c,d,b): returned ['b', 'c', 'd']
[PASS] B cycle in the second component: returned ['p', 'q', 'r']
[PASS] B cycle with extra edges: returned ['a', 'c', 'd']
[PASS] B chain of 5,000 nodes, no cycle (no RecursionError): returned None, expected None
[PASS] B chain of 5,000 nodes closing into a cycle: returned [2500, 2501, 2502, 2503, 2504, 2505, 2506, 2507, 2508, 2509, 2510, 251... (15006 characters)
[PASS] B tail node t is not part of the returned cycle: returned ['a', 'b']
RESULT: ALL PASS
exit=0
```

**How the checker tests you.** The checks are chosen to catch specific mistakes:

| Check | Catches |
| --- | --- |
| `uses a Condition, no sleep() polling` | Polling loops, which pass the other tests by luck |
| `get()` / `put()` sleep (0.5 s observation, CPU measured) | Spinning, missing capacity check, missing `notify` |
| 4 producers and 4 consumers, capacity 3 | Lost or duplicated items, hangs, a buffer larger than its capacity |
| 1 producer and 8 consumers, switch interval 10 µs | `if` instead of `while` (the Step 2 bug) |
| Task B graphs: diamond, self loop, tail into a cycle, 5,000-node chain | A "visited" set mistaken for a cycle test; recursion limits; returning the tail with the cycle |

**The checker was tested three ways before the lab counted.**

| Implementation tested | Result | The checks that failed |
| --- | --- | --- |
| **Empty starter** (`lab3_student.py` as given) | FAIL, exit 1, 0 of 20 checks passed | Every check (`NotImplementedError`; the static check reports "never creates a threading.Condition") |
| **Reference solution** (below) | ALL PASS, exit 0; passed in 10 of 10 repeat runs under `taskset -c 0,1`, also under `taskset -c 0` (one core) | none |
| **`if` instead of `while`** in `put` and `get` | FAIL in 10 of 10 runs under `taskset -c 0,1` | no exceptions under load (`IndexError: pop from an empty deque`), no hang, exactly once, 1 producer and 8 consumers |
| **`if` in `get` only** | FAIL in 10 of 10 runs (12 cores) | the same four checks |
| **No capacity check in `put`** | FAIL | `put()` sleeps on a full buffer; buffer never exceeded capacity (largest length seen 1,238 on 12 cores, 1,757 on two cores) |
| **Missing `notify` for `not_full` in `get`** | FAIL | `put()` sleeps on a full buffer (never woken), no hang under load, exactly once |
| **Spinning** (`release(); acquire()` in a loop instead of `wait`) | FAIL | `get()` sleeps on an empty buffer: used 0.55 s of CPU in 0.5 s |
| **Polling** (`sleep(0.001)` in a loop) | FAIL | uses a Condition, no `sleep()` polling |
| **Task B with a plain "visited" set** | FAIL | diamond reported as a cycle (returned `['d']`); 5,000-node chains hit the recursion limit |
| **Task B, recursive but correct on small graphs** | FAIL | the two 5,000-node chain checks (`RecursionError`) |

The wrong implementations were generated from the reference by changing one line each, run against the checker on the 12-core machine and again under `taskset -c 0,1`, with the same verdicts in both. None of the timing-related checks has a threshold that depends on speed: the `sleep`/CPU check uses 0.25 s of CPU against 0.5 s of observation (the spinner used 0.55 s, a correct buffer used 0.000 s), and every stress run has a 10 s limit against a correct run of well under a second.

<details><summary>Reference solution (open only after your checker passes or after a real attempt)</summary>

```python
import threading, collections

class BoundedBuffer:
    def __init__(self, capacity):
        self.capacity = capacity
        self.items = collections.deque()
        self.lock = threading.Lock()
        self.not_empty = threading.Condition(self.lock)
        self.not_full = threading.Condition(self.lock)

    def put(self, x):
        with self.lock:
            while len(self.items) >= self.capacity:
                self.not_full.wait()
            self.items.append(x)
            self.not_empty.notify()

    def get(self):
        with self.lock:
            while not self.items:
                self.not_empty.wait()
            x = self.items.popleft()
            self.not_full.notify()
            return x


def find_deadlock(wait_for):
    WHITE, GREY, BLACK = 0, 1, 2            # unvisited, on the current path, finished
    colour = {}
    for root in list(wait_for):
        if colour.get(root, WHITE) != WHITE:
            continue
        path = [root]                        # the current path from the root
        colour[root] = GREY
        stack = [iter(wait_for.get(root, ()))]
        while stack:
            for nxt in stack[-1]:
                c = colour.get(nxt, WHITE)
                if c == GREY:                # an edge back into the current path: a cycle
                    return path[path.index(nxt):]
                if c == WHITE:
                    colour[nxt] = GREY
                    path.append(nxt)
                    stack.append(iter(wait_for.get(nxt, ())))
                    break                    # descend; the iterator remembers where we were
            else:                            # all edges of this node explored
                colour[path.pop()] = BLACK
                stack.pop()
    return None
```

**Why Task A is correct.** One lock protects `items` and both conditions, so every test and every change happens under it. Each `wait` is in a `while`, so a thread that is woken after another thread changed the state tests again (the Step 2 proof). `put` signals `not_empty` and `get` signals `not_full` — the *opposite* condition — so a sleeping thread is woken whenever the change it waits for has happened. Because each `notify` wakes a thread that waits for exactly that condition, `notify` (not `notify_all`) suffices.

**Why Task B is correct.** A depth-first search colours each node *grey* while it is on the current path and *black* when everything reachable from it has been explored. An edge to a grey node closes a cycle, and the slice of the path from that node onward is exactly the cycle (the tail before it is left out). An edge to a black node cannot close a cycle — everything behind it was fully explored and cycle-free — which is why the diamond is not reported (a plain "visited" set would wrongly report it). The explicit stack of iterators replaces recursion, so a chain of 5,000 nodes costs memory, not the interpreter's recursion limit.

</details>

## Questions to answer in your lab notes

1. In Step 3, why did making the `if` version use `notify_all()` not fix it, while changing `if` to `while` fixed it completely?
2. The semaphore buffer needs no `while` loop but the condition-variable buffer does. What property of a semaphore makes the loop unnecessary?
3. In Step 7 the cycle was found by following one outgoing edge per thread. Describe a system in which a thread has *two* outgoing edges, and say why Task B needs a real graph search.
4. A timeout turns a deadlock into a failure. What must the thread do after it times out so that the system recovers rather than only reporting?

## Clean-up

```bash
cd ~ && rm -rf ~/os-lab3
```
