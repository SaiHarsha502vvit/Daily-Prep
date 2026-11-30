> **Navigation**: [← B3-OS syllabus](../README.md) · Weeks 5–6 · Lectures: [L05 Condition variables, semaphores and deadlock](../lectures/L05_Condition_Variables_Semaphores_And_Deadlock.md) · Lab: [Lab 3](../labs/LAB3_Producer_Consumer_And_Deadlock.md)

# Exercise Sheet 3 — Synchronisation and Scheduling

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md)) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Part A covers lecture L05; Part B covers lecture L06 (scheduling). Answers that depend on enumeration or on running code were checked on WSL2 Ubuntu 24.04, Python 3.12.3, using the scripts in [`labs/lab3/`](../labs/lab3/) (`lock_model.py`, which prints the 87-state and 72-state results used in Exercise 6, `waitfor_live.py` and the Lab 3 reference solution for Exercise 4).

## Part A — Condition variables, semaphores and deadlock (L05)

---

## Exercise 1 ★ — Spot the correct wait (outcome 5)

A class has `self.lock = threading.Lock()`, `self.cv = threading.Condition(self.lock)` and a deque `self.items`. Three versions of `get` are proposed. Which are correct? For each wrong one, name the failure.

```python
# (a)
def get(self):
    with self.lock:
        while not self.items:
            self.cv.wait()
        return self.items.popleft()

# (b)
def get(self):
    with self.lock:
        if not self.items:
            self.cv.wait()
        return self.items.popleft()

# (c)
def get(self):
    while not self.items:
        with self.lock:
            self.cv.wait()
    with self.lock:
        return self.items.popleft()
```

<details><summary>Solution</summary>

**(a) is correct.** The test, the wait and the removal all happen under the lock, and the loop re-tests after every wake-up.

**(b) is wrong:** `if` assumes the condition is still true when `wait` returns. Another consumer can enter between the producer's signal and this thread's re-acquisition of the lock and take the item, so `popleft` runs on an empty deque and raises `IndexError` (the 12-step trace in L05 Section 4).

**(c) is wrong in two ways.** The test `not self.items` is made **without the lock**, so it can race with a producer; and between the test and `wait` a producer can append and signal while this thread is not yet waiting, so the signal is lost and the thread sleeps although the buffer is non-empty (a lost wake-up). The final `popleft` is also not protected together with the test, so another consumer can take the item in between.

**Grading.** Full: (a) correct, (b) wrong with the empty-deque interleaving or a clear statement that being woken does not guarantee the condition, (c) wrong because the test is outside the lock / lost wake-up. Partial: correct verdicts but one reason missing. None: "(b) is fine because there is only one consumer" without noticing that `put` and other consumers still interleave, or no reasons.

</details>

## Exercise 2 ★ — Following a semaphore (outcome 5)

`s = Semaphore(2)`. Threads A, B, C, D run these steps in this global order: A acquires, B acquires, C acquires, A releases, D acquires, B releases, C releases, D releases. Give the value of `s` after each step, and say which acquires block and when they resume.

<details><summary>Solution</summary>

| Step | Value after | Note |
| --- | --- | --- |
| start | 2 | |
| A acquires | 1 | |
| B acquires | 0 | |
| C acquires | 0 | **C blocks**: value is 0, so it sleeps instead of decrementing |
| A releases | 0 | the release hands its unit to the sleeping C, which resumes holding one |
| D acquires | 0 | **D blocks** |
| B releases | 0 | hands the unit to D, which resumes |
| C releases | 1 | nobody is waiting, so the value rises |
| D releases | 2 | back to the initial value |

Whenever threads are waiting, a release wakes one of them instead of raising the value: the value never goes above 0 while someone sleeps. The final value equals the initial value because every acquire was matched by a release, which is the invariant to check when you debug a semaphore (a final value above the initial one means an extra release).

**Grading.** Full: the value sequence and both blocking points. Partial: values correct but blocking not identified, or the wake-up described as incrementing the value. None: treats the semaphore as a lock that only one thread can hold.

</details>

## Exercise 3 ★★ — A rendezvous (outcome 5)

Threads A and B must meet: neither may continue past the meeting point until both have reached it. Use two semaphores, `a_here` and `b_here`, both initially 0. (a) Write the code for A and for B. (b) A colleague writes `acquire` first in both threads and `release` afterwards. What happens? (c) Is the order inside your own solution safe if the roles are swapped, `release` first in A but `acquire` first in B? Explain.

<details><summary>Solution</summary>

(a)

```text
A:  a_here.release()       # "I have arrived"
    b_here.acquire()       # wait until B has arrived
    ...continue

B:  b_here.release()
    a_here.acquire()
    ...continue
```

Each thread announces its own arrival first and then waits for the other's. Whichever arrives first sleeps until the other's `release`; the semaphore remembers a `release` that came early (the value becomes 1), so the late thread does not block.

(b) With `acquire` first in both, A sleeps on `b_here` (value 0) and B sleeps on `a_here` (value 0); the `release` that would wake each is *after* the `acquire`, so neither ever runs it: **deadlock**, the circular wait of L05 in its smallest form. With `acquire(timeout=1)` instead of a plain `acquire`, the effect is visible: one of the two threads times out first and reports failure, and only its subsequent `release` lets the other proceed. With a plain `acquire`, both would wait forever.

(c) Yes, it is safe: A announces then waits, B waits then announces. If B reaches its `acquire` first it sleeps until A's `release`; A's `acquire` of `b_here` then waits until B has been woken and released. Only the "both wait before either announces" arrangement is fatal, and that needs both threads to start with `acquire`. (It is safe, but it is asymmetric and harder to reason about; the symmetric version in (a) is preferred.)

**Grading.** Full: correct code in (a), deadlock explained in (b), correct verdict with reason in (c). Partial: (a) and (b) correct, (c) missing. None: uses one semaphore initialised to 1, which gives mutual exclusion, not a rendezvous.

</details>

## Exercise 4 ★★ — Find the deadlock (outcome 5)

Five threads and five locks. Lock holders: L1 is held by T1, L2 by T2, L3 by T3, L4 by T4, L5 by T5. Waiting: T1 waits for L2, T2 for L3, T3 for L1, T4 for L1, T5 for L4. (a) Draw the wait-for graph (an edge from a thread to the thread holding the lock it wants). (b) List the cycle. (c) Which threads are on the cycle and which are blocked but not on it? (d) Name the four necessary conditions and show each one in this system. (e) Which single thread would you abort, and does aborting T4 help?

<details><summary>Solution</summary>

(a) Edges: T1 → T2 (T2 holds L2), T2 → T3, T3 → T1, T4 → T1 (T1 holds L1), T5 → T4 (T4 holds L4). Running `find_deadlock` from the Lab 3 reference on this graph returned `['T1', 'T2', 'T3']`.

(b) The cycle is **T1 → T2 → T3 → T1**.

(c) T1, T2, T3 are on the cycle. T4 and T5 are blocked, but **not on a cycle**: T4 waits for T1 and T5 waits for T4. They are stuck behind the deadlock and will run again if it is broken.

(d) *Mutual exclusion*: each lock has one holder. *Hold and wait*: every thread on the cycle holds a lock (T1 holds L1) while waiting for another. *No preemption*: nothing can take a lock from its holder. *Circular wait*: the cycle in (b).

(e) Abort (or make give up its lock) any one of **T1, T2, T3**: say T3. That releases L3, so T2 acquires it, finishes and releases L2; T1 gets L2 and finishes, releasing L1, which T4 can then take; T5 follows. **Aborting T4 does not help**: T1, T2, T3 are still in the cycle. The victim must be a member of the cycle.

**Grading.** Full: correct graph, the cycle, the distinction between cycle members and merely blocked threads, all four conditions illustrated, and a cycle member as victim. Partial: cycle found but T4/T5 misclassified, or conditions listed without illustration. None: reports all five as "the deadlock" and chooses T5 as the victim.

</details>

## Exercise 5 ★★★ — One condition variable for two conditions (outcome 5)

A bounded buffer of capacity 1 uses **one** condition variable `cv` for both "not empty" and "not full", with `while` loops around every `wait` and with `notify()` (wake one) after every `put` and every `get`. (a) Describe an execution with two consumers and two producers in which every thread ends up asleep while the buffer needs a thread to proceed. (b) Give two different repairs. (c) Why did `while` not save the program?

<details><summary>Solution</summary>

(a) Python's `notify()` wakes the waiter that has waited longest. Start: the buffer is empty and consumers C1, C2 wait, in that order (queue: C1, C2). P1 puts an item (buffer full) and calls `notify()`, which wakes C1; C1 becomes runnable but must re-acquire the lock. Before C1 runs, P2 arrives, finds the buffer full and waits (queue: C2, P2). C1 now runs, takes the item (buffer empty) and calls `notify()`, which wakes **C2**, the longest waiter — the wrong kind of thread. C2 sees an empty buffer, goes back to sleep (queue: P2, C2). P2 is waiting for space, and there *is* space, but the only wake-up has been used up on a consumer. With no thread left to signal, P2 and C2 sleep forever although P2 could proceed. (This schedule is possible by reasoning about the scheduler; it was **not** reproduced by running the code here, because it depends on thread timing that cannot be forced reliably.)

(b) *Repair 1:* use `notify_all()` (broadcast): every waiter wakes, re-tests, and the ones that can proceed do so (at the cost of waking threads that go back to sleep). *Repair 2:* use **two condition variables**, `not_empty` and `not_full`, on the same lock, and have `put` signal `not_empty` and `get` signal `not_full`, so a signal always goes to the kind of thread that can use it (the design of L05 Section 3).

(c) The `while` loop protects a thread that is woken *wrongly*, by making it re-test and sleep again. It cannot help a thread that is **never woken**. The bug is a wake-up delivered to the wrong thread, so it is a failure of signalling, not of testing.

**Grading.** Full: a concrete schedule showing the signal consumed by the wrong kind of waiter, both repairs, and the explanation in (c). Partial: the repairs and the idea "signal woke the wrong thread" without a schedule. None: blames missing locks, or says `while` should have fixed it.

</details>

## Exercise 6 ★★★ — A ring of three, and the fix (outcome 5)

Three threads each need two locks and take them in this order: T0 takes L0 then L1; T1 takes L1 then L2; T2 takes L2 then L0. (a) Show a schedule that deadlocks and say how many locks are held at that point. (b) The enumerator, run on this system (each thread: lock first, lock second, unlock second, unlock first), found 87 reachable states, exactly one of which is a deadlock. Which state is it? (c) Change **one** thread's order so that no deadlock is possible, and prove it. (d) The enumerator, run on your fix, reports 72 reachable states and 0 deadlocks. Why are there fewer states?

<details><summary>Solution</summary>

(a) T0 takes L0, T1 takes L1, T2 takes L2: three steps, and all **three locks are held**. Now T0 needs L1 (held by T1), T1 needs L2 (held by T2) and T2 needs L0 (held by T0): a ring of waits.

(b) The single deadlocked state is exactly the one reached by those three steps (`A: lock L0`, `B: lock L1`, `C: lock L2` in the enumerator's trace, with A, B and C standing for T0, T1 and T2): each thread has taken its first lock and none can take its second. Every other schedule is one in which at least one thread gets both locks and finishes, releasing what the others need.

(c) Make T2 take **L0 first, then L2** (the lowest-numbered lock first, which is a global order L0 < L1 < L2). Now every thread acquires in increasing order: (L0, L1), (L1, L2), (L0, L2). *Proof:* a cycle of waits would require number(w₁) < number(w₂) < number(w₃) < number(w₁) for the locks the threads are waiting for (L05 Section 7), which is impossible, so no deadlock can occur. Intuitively, the thread that holds the highest lock can always finish, because it never waits for anything higher.

(d) Fewer states are reachable because the ordered system has **fewer ways to get stuck halfway**: T2 now competes with T0 for L0 *before* holding anything else, so combinations such as "T2 holds L2 while T0 holds L0" can no longer arise. The deadlock state was one of those combinations; the others are states that simply cannot occur once L0 must be taken first. The number is not a measure of safety (zero deadlocks is); it only shows that the repair removes states.

**Grading.** Full: the schedule and three locks held, the identification of the state, a fix with the ordering proof, and a sensible reading of the state count. Partial: correct fix without the proof, or (d) missing. None: "add a timeout" as the only fix (valid as detection, but it does not remove the cycle) or a fix that changes only the order of unlocking.

</details>

---

**Self-check before the exam.** You should be able to do Exercises 1, 3, 4 and 6 in under 10 minutes each without looking at the solutions.

## Part B — Scheduling (L06)

Exercises B1 to B5 test **outcome 6** (compare scheduling policies by the metric each optimises, and simulate them). Lecture: [L06](../lectures/L06_CPU_Scheduling.md); lab: [Lab 4](../labs/LAB4_Scheduler_Simulator.md). Every number in the solutions was checked by running the Lab 4 simulator (`sched_sim.py` with the reference policies) or, for B4, the project's instructor reference MLFQ; B5 was also run in a cgroup. **Verified on** WSL2 Ubuntu 24.04, kernel 6.6.87, Python 3.12.3, 12 logical CPUs, 2026-11-30. Tie rules are those of the simulator: arrivals and woken tasks enter the queue **before** a task whose slice has just ended; ties between equal lengths go to the task that has been ready longest.

---

## Exercise B1 ★ — Turnaround and response (outcome 6)

Jobs A, B, C all arrive at tick 0 and need 6, 2 and 4 ticks of CPU. Compute the **average turnaround** and **average response** under FIFO in the order A, B, C and under SJF. Which order minimises average turnaround, and why?

<details><summary>Solution</summary>

FIFO: A runs 0 to 6, B 6 to 8, C 8 to 12. Turnarounds 6, 8, 12 (average **8.67**); responses 0, 6, 8 (average **4.67**).

SJF runs B, C, A: B 0 to 2, C 2 to 6, A 6 to 12. Turnarounds 2, 6, 12 (average **6.67**); responses 0, 2, 6 (average **2.67**).

SJF minimises average turnaround when all jobs arrive together: for any pair of neighbours, running the shorter first lowers the sum (exchange argument, L06 Section 3), so the sorted order is optimal.

**Grading.** Full: all four averages and the exchange argument. Partial: correct averages without the argument, or one arithmetic slip. None: confuses turnaround with waiting time throughout, or gives completion times only.

</details>

## Exercise B2 ★★ — Round robin with arrivals (outcome 6)

Round robin, quantum 2. A arrives at tick 0 and needs 5 ticks, B arrives at 1 and needs 3, C arrives at 2 and needs 2. At a tick where a slice ends and a job arrives, the arrival is queued first. Give the schedule (who runs in each interval), each job's completion, turnaround and response, and the two averages.

<details><summary>Solution</summary>

Queue at tick 0: A. A runs 0 to 2. At tick 2 C arrives and A's slice ends; C is queued first, so the queue is B, C, A (B had arrived at 1).

| Interval | Runs | Queue afterwards |
| --- | --- | --- |
| 0 to 2 | A (3 left) | B, C, A |
| 2 to 4 | B (1 left) | C, A, B |
| 4 to 6 | C (done at 6) | A, B |
| 6 to 8 | A (1 left) | B, A |
| 8 to 9 | B (done at 9) | A |
| 9 to 10 | A (done at 10) | |

| Job | Completion | Turnaround | Response |
| --- | --- | --- | --- |
| A | 10 | 10 | 0 |
| B | 9 | 8 | 1 (first runs at 2, arrived at 1) |
| C | 6 | 4 | 2 (first runs at 4, arrived at 2) |

Averages: turnaround (10 + 8 + 4) / 3 = **7.33**, response (0 + 1 + 2) / 3 = **1.00**. If A were queued *before* C at tick 2, C would run after A's second slice and finish later: the order of the tie changes the answer.

**Grading.** Full: the schedule above with correct tie handling and all averages. Partial: correct schedule using the other tie convention, stated explicitly and applied consistently (no more than half credit for the numbers, full credit for the method). None: gives completion times without a schedule, or runs jobs to completion.

</details>

## Exercise B3 ★★ — Preemption helps (outcome 6)

Jobs: A arrives at 0 needing 7 ticks, B at 2 needing 4, C at 4 needing 1, D at 5 needing 4. Compute average turnaround and average response for FIFO, non-preemptive SJF and STCF. For STCF give the schedule. Which of the three would you use if response mattered, and what is STCF's practical weakness?

<details><summary>Solution</summary>

**FIFO:** A 0 to 7, B 7 to 11, C 11 to 12, D 12 to 16. Turnarounds 7, 9, 8, 11 (average **8.75**); responses 0, 5, 7, 7 (average **4.75**).

**SJF** (no preemption): A runs 0 to 7 (nothing can interrupt it); then C (1) 7 to 8, B (4) and D (4) tie, B has waited longer: B 8 to 12, D 12 to 16. Turnarounds 7, 10, 4, 11 (average **8.00**); responses 0, 6, 3, 7 (average **4.00**).

**STCF:** 0 to 2 A (5 left); B arrives needing 4 < 5: B 2 to 4 (2 left); C arrives at 4 needing 1 < 2: C 4 to 5, done; D arrives at 5 needing 4; B has 2 left, the smallest: B 5 to 7, done; then D (4) before A (5): D 7 to 11; A 11 to 16. Completions A 16, B 7, C 5, D 11; turnarounds 16, 5, 1, 6 (average **7.00**); responses 0, 0, 0, 2 (average **0.50**).

STCF is best on both metrics here and costs the long job A: its turnaround is 16 against 7 in FIFO. Its weakness is that it needs each job's remaining time in advance, and it can starve a long job if short ones keep arriving. For response, round robin or MLFQ would be used in practice because they need no knowledge of lengths.

**Grading.** Full: all six averages and the STCF schedule, plus both weaknesses. Partial: correct STCF schedule with arithmetic slips, or all averages without the discussion. None: treats SJF as preemptive and gets 7.00 for it without noticing the difference.

</details>

## Exercise B4 ★★★ — MLFQ by hand (outcome 6)

A two-queue MLFQ has slices 2 (queue 0) and 4 (queue 1), and an allotment of 4 ticks at queue 0, counted over all slices. The boost period is longer than the whole run. Jobs: X arrives at 0 and needs 9 ticks of CPU; Y arrives at 1 with bursts CPU 1, I/O 2, CPU 1, I/O 2, CPU 1; Z arrives at 2 and needs 6 ticks. A task that wakes from I/O or is preempted goes to the back of its queue; arrivals are queued before a preempted task.

(a) Give the schedule and each job's turnaround. (b) Compare Y's turnaround with round robin (quantum 2) and STCF. (c) Y is honest and interactive. Under the older rule "a task that gives up the CPU early keeps its level, and is demoted only after using a whole slice" Y finishes sooner. Why, and what is the danger of that rule?

<details><summary>Solution</summary>

(a) Total CPU needed is 9 + 3 + 6 = 18 ticks and the CPU is never idle, so the last job ends at 18.

| Interval | Runs | Level | Why |
| --- | --- | --- | --- |
| 0 to 2 | X | 0 | only job; slice used (X has used 2 of its 4-tick allotment) |
| 2 to 3 | Y | 0 | Y (arrived at 1) is ahead of Z (arrived at 2); runs 1 tick, then blocks until tick 5 |
| 3 to 5 | Z | 0 | Z's first slice (used 2 of 4) |
| 5 to 7 | X | 0 | queue at tick 5: X, then Y (wakes) and Z; X's second slice, total 4: demoted |
| 7 to 8 | Y | 0 | second CPU tick of Y; blocks until tick 10 |
| 8 to 10 | Z | 0 | Z's second slice, total 4: demoted |
| 10 to 11 | Y | 0 | Y's last tick; **done at 11** |
| 11 to 15 | X | 1 | queue 1: X and Z; X was queued first; full slice of 4 |
| 15 to 17 | Z | 1 | Z's last 2 ticks, **done at 17** |
| 17 to 18 | X | 1 | X's last tick, **done at 18** |

Turnarounds: X 18, **Y 10** (11 − 1), Z 15 (17 − 2); average **14.33**; responses 0, 1, 1 (average 0.67).

(b) Round robin with quantum 2: Y finishes at 13, turnaround **12**. STCF: Y finishes at 8, turnaround **7** (and average turnaround 11.00, against 14.33 for MLFQ). MLFQ's 10 sits between them: Y keeps priority over the CPU-bound jobs because each of its bursts is short, but it is not run to completion the way STCF would. MLFQ's average response (0.67) equals RR's and STCF's is 0.00.

(c) Y never uses a whole slice (each burst is 1 tick of a 2-tick slice), so the per-slice rule never demotes it and, in the reference run, Y finishes at 9 (turnaround 8). Under the total-allotment rule Y's three ticks stay inside the 4-tick allotment too, so Y's level is not the difference here: the difference is in **X and Z**, who under the per-slice rule are demoted after their first whole slices (at ticks 2 and 5) instead of after 4 ticks in total, which clears the way for Y. The danger of the per-slice rule is the adversary of the project: a task that computes for one tick of every two-tick slice looks exactly like Y but wants the CPU for a long time, and it never leaves queue 0.

**Grading.** Full: the schedule with levels, all three turnarounds, both comparisons, and the explanation in (c) that names the difference between the rules (what is counted toward demotion) and the gaming risk. Partial: a correct schedule with one error carried through consistently; or a correct schedule with a weak explanation. None: trace without queues (equivalent to round robin), or no explanation of demotion.

</details>

## Exercise B5 ★★★ — Shares and quotas (outcome 6)

(a) Three CPU-bound tasks share one CPU at nice 0, 5 and 10 (weights 1024, 335 and 110). What share of the CPU does each get? Would the shares change if the machine had three CPUs?

(b) A container has `cpu.max = 200000 100000` (a 2-CPU limit). It runs a burst on 6 threads, each needing 50 ms of CPU, on a node with 12 free CPUs. Assume the burst starts exactly at the beginning of a period with a full quota. How long does the burst take, and how much of each period are the threads throttled? What does a CPU limit do to a Kubernetes pod that has bursts like this?

<details><summary>Solution</summary>

(a) Weights sum to 1469: **69.7%**, **22.8%** and **7.5%** (1024 / 1469, 335 / 1469, 110 / 1469); the virtual-runtime model in `fair_share_sim.py`, extended to three tasks, gives 69.7, 22.8 and 7.5. With three CPUs each task can have a CPU to itself, so every one gets **100%** of a CPU: weights matter only under contention.

(b) The burst needs 6 × 50 = 300 ms of CPU; the quota is 200 ms per 100 ms period. Six threads run in parallel and spend the 200 ms quota in 200 / 6 = **33.3 ms**, then are throttled for **66.7 ms** of the period. The remaining 100 ms of CPU is spent in the next period in 100 / 6 = 16.7 ms: the burst ends at 100 + 16.7 = **116.7 ms**, against 50 ms without a limit. (`throttle_math.py 6 50 200000 100000` prints 116.7.) Measured under `systemd-run --user --scope -p CPUQuota=200%`, three runs took 105, 103 and 126 ms, each with `nr_throttled` rising; the scatter is the start-up and the arbitrary phase of the burst within the period, which the arithmetic ignores.

A pod with a CPU limit of 2 and bursts like this sees its latency rise by about a factor 2 to 3 for the burst (116.7 against 50 ms) although its **average** CPU use stays far below the limit, which is why dashboards that show average usage hide throttling; the counters to watch are `nr_throttled` and `throttled_usec` in `cpu.stat`.

**Grading.** Full: all shares, the three-CPU observation, the 33.3 / 66.7 ms split, 116.7 ms, and the average-versus-burst point. Partial: correct arithmetic but computing 150 ms (treating the quota as per-thread) or forgetting the second period. None: treats the limit as a share that applies only when the node is busy.

</details>
