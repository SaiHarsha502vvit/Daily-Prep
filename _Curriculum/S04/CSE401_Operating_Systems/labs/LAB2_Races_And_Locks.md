> **Navigation**: [← B3-OS syllabus](../README.md) · Week 4 · Lecture: [L04 Mutual exclusion and locks](../lectures/L04_Mutual_Exclusion_And_Locks.md) · Exercises: [Sheet 2](../exercises/SHEET2_Threads_And_Locks.md)

# Lab 2 — Races and Locks

| | |
| --- | --- |
| **Goal** | Watch a race lose updates, prove with exhaustive enumeration which orderings are possible, fix the race with a lock, then make the fix fast. |
| **Outcomes tested** | B3-OS outcomes 3 and 4 |
| **Time** | about 3 hours |
| **Environment** | Linux or WSL2 Ubuntu 24.04, Python 3.12, at least 2 CPU cores. Nothing to install or download. |
| **Files** | Everything is in [`lab2/`](lab2/): `interleavings.py`, `race_real.py`, `race_threads_yield.py`, `lock_cost.py`, `spin_vs_block.py`, your starter `lab2_student.py`, and the checker `check_lab2.py` |
| **Graded by** | `python3 check_lab2.py lab2_student.py` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | WSL2 Ubuntu 24.04, kernel 6.6.87, Python 3.12.3, 12 logical CPUs. Timings on your machine will differ; correctness results must not. |

## Setup

From this course's `labs/` folder (in WSL the repository is under `/mnt/<drive>/...`):

```bash
cp -r lab2 ~/os-lab2 && cd ~/os-lab2
python3 --version        # expected: Python 3.12.x (3.10 or newer works)
nproc                    # expected: 2 or more
```

## Step 1 — Every possible ordering

Run the enumerator:

```bash
python3 interleavings.py
```

**Expected output:**

```text
1. two threads each do x += 1 (load/add/store), 20 interleavings:
   final x = 1   e.g. A0 A1 B0 A2 B1 B2
   final x = 2   e.g. A0 A1 A2 B0 B1 B2

2. naive flag lock (check, then set), 70 interleavings: max threads inside the critical section:
   1 inside at once   e.g. A0 A1 A2 A3 B0 B1 B2 B3
   2 inside at once   e.g. A0 B0 A1 A2 B1 B2 A3 B3

3. test-and-set lock, 20 interleavings: max inside = [1]  (1 means mutual exclusion holds)
```

**Do:** for trace `A0 A1 B0 A2 B1 B2`, write on paper the value of `x` and of each thread's register after every step. **Check:** your last line must read `x = 1`.

## Step 2 — Three threads

Extend the idea to three threads. Save this as `three.py` and run it:

```python
from itertools import permutations
from math import factorial
def outcomes(nthreads, steps=3):
    seq = [t for t in range(nthreads) for _ in range(steps)]
    orders, finals = set(permutations(seq)), set()
    for order in orders:
        x = 0; reg = [0] * nthreads; pc = [0] * nthreads
        for t in order:
            if pc[t] == 0: reg[t] = x          # load
            elif pc[t] == 1: reg[t] += 1        # add
            else: x = reg[t]                   # store
            pc[t] += 1
        finals.add(x)
    return len(orders), sorted(finals)
print("2 threads:", outcomes(2)); print("3 threads:", outcomes(3))
print("formula 3 threads x 3 steps:", factorial(9) // factorial(3) ** 3)
```

**Expected output:**

```text
2 threads: (20, [1, 2])
3 threads: (1680, [1, 2, 3])
formula 3 threads x 3 steps: 1680
```

**Check:** before running, predict both counts with the formula (n·k)! / (k!)ⁿ for n threads of k steps. Your prediction must match.

## Step 3 — The race on real hardware

```bash
python3 race_real.py
```

**Expected (counts for "processes, no lock" vary run to run; the rest must match):**

```text
threads, no lock, run 1:   800,000 of 800,000
...
processes, no lock, run 1:   274,741 of 800,000  lost 525,259 (66%)  0.07s
...
processes, with lock:   800,000 of 800,000  lost 0  1.88s
```

**Check:** `python3 race_real.py | grep "with lock"` must show `lost 0`; at least one "processes, no lock" line must show a loss. If yours shows no loss, you probably have one CPU — check `nproc`.

## Step 4 — The race the interpreter hid

```bash
python3 race_threads_yield.py
```

**Expected:** a total far below 8,000 (around 2,000 on the reference machine).

**Do:** explain in two sentences why Step 3's threaded runs were exact and this one is not. **Check:** your explanation must mention where the interpreter is allowed to switch threads.

## Step 5 — What a lock costs, and how to pay less

```bash
python3 lock_cost.py
python3 spin_vs_block.py
```

**Expected shape:** every `result` is `800,000`; time falls sharply as the lock is taken less often; the spinning waiter uses about one CPU-second per second of waiting and the blocking waiter close to zero.

## Step 6 — Graded task

Open `lab2_student.py` and implement:

- **Task A** `safe_increment_all(n, workers)`: start `workers` processes, each adding 1 to one shared counter `n` times; return the exact final value. Use `mp.RawValue("q", 0)` and an `mp.Lock()`.
- **Task B** `fast_safe_increment_all(n, workers)`: the same exact result, at least **10× faster** than Task A.

**Check:**

```bash
python3 check_lab2.py lab2_student.py ; echo "exit=$?"
```

**Expected when done:**

```text
[PASS] A exact with a lock: got 800000, expected 800000
[PASS] B exact: got 800000, expected 800000
[PASS] B at least 10x faster than A: A 1.94s, B 0.03s
RESULT: ALL PASS
exit=0
```

The checker was tested three ways: the empty starter fails all three checks, an implementation without a lock fails (it returned 272,169 and 269,338), and the reference solution passes. The speed rule has a wide margin: the reference solution was about 70–120× faster on 12 cores, about 20× when limited to 2 cores (`taskset -c 0,1`) and about 14× on a single core.

<details><summary>Reference solution (open only after your checker passes or after a real attempt)</summary>

```python
import multiprocessing as mp

def _each_add_locked(v, lock, n):
    for _ in range(n):
        with lock:
            v.value += 1

def _batch_then_add(v, lock, n):
    local = 0
    for _ in range(n):
        local += 1           # private to this process: no sharing, no lock
    with lock:               # one critical section per process
        v.value += local

def _run(target, n, workers):
    v, lock = mp.RawValue("q", 0), mp.Lock()
    ps = [mp.Process(target=target, args=(v, lock, n)) for _ in range(workers)]
    for p in ps: p.start()
    for p in ps: p.join()
    return v.value

def safe_increment_all(n, workers):
    return _run(_each_add_locked, n, workers)

def fast_safe_increment_all(n, workers):
    return _run(_batch_then_add, n, workers)
```

Why it is correct: in Task A every read-modify-write of the shared counter happens while holding the lock, so no two can interleave. In Task B each process counts in a private variable, which no other process can see, and touches the shared counter exactly once, under the lock. Why B is fast: it takes the lock 4 times instead of 800,000.

</details>

## Questions to answer in your lab notes

1. In Step 5, the version that takes the lock every 200,000 adds was about as fast as the *unlocked* version in Step 3. Why is it correct when the unlocked one is not?
2. What property of the counter does Task B give up while the processes are still running? Name a program where that would matter.
3. The spinning waiter used slightly *more* than one CPU-second for a one-second wait. Give a plausible reason.

## Clean-up

```bash
cd ~ && rm -rf ~/os-lab2
```
