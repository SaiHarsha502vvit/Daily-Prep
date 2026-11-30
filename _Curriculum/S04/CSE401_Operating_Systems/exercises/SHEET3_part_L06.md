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
