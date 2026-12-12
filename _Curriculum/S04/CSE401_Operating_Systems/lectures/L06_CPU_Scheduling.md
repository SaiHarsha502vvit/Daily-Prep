> **Navigation**: [← B3-OS syllabus](../README.md) · Week 6 · Lab: [Lab 4](../labs/LAB4_Scheduler_Simulator.md) · Exercises: [Sheet 3, Part B](../exercises/SHEET3_Synchronisation_And_Scheduling.md#part-b--scheduling-l06) · Project: [MLFQ scheduler](../project/PROJECT_MLFQ_Scheduler.md) · Previous: [L05](L05_Condition_Variables_Semaphores_And_Deadlock.md)

# L06 — CPU Scheduling

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) define turnaround time, response time and throughput and compute them for a schedule; (2) trace FIFO, SJF, STCF, round robin and MLFQ on a workload and say which metric each one sacrifices; (3) explain why MLFQ needs a priority boost and an allotment rule, and how a program can game a scheduler that lacks them; (4) predict the CPU split between two tasks from their Linux nice values, then measure it; (5) say what the load average counts and what voluntary and involuntary context switches reveal; (6) derive how a cgroup CPU quota throttles a multi-threaded burst, and map Kubernetes CPU requests and limits to cgroup weight and quota. All of these serve syllabus outcome 6. |
| **Prerequisites** | L04 (locks, priority inversion); B2-ADS (queues, heaps) |
| **Reading** | OSTEP Ch 7 *CPU Scheduling*, Ch 8 *Multi-level Feedback*, Ch 9 *Lottery Scheduling*, Ch 10 *Multi-CPU Scheduling* |
| **Why this matters** | A busy machine nearly always has more runnable tasks than cores, and the rule that picks the next one decides how fast every program feels. Section 3 shows one long job making two short ones wait (FIFO average turnaround 27.00, against 13.00 for the best order), section 7 predicts a 75.3% CPU share from nice values and measures 75.4%, and section 10 shows a 0.5-CPU limit stretching a four-process burst that takes 100 ms unthrottled to about 790 ms. This lecture shows what each policy gives up, and how to predict a share or a stall before you measure. |
| **Time and route** | 2 hours lecture, 3 hours reading. Core path: sections 1 to 5, 7 and 10. Deep dives: section 6 (why shares follow weights), sections 8 and 9 (load average, context switches). Practice: four challenges, the self-test, [Lab 4](../labs/LAB4_Scheduler_Simulator.md) and the [MLFQ project](../project/PROJECT_MLFQ_Scheduler.md). |
| **Verified on** | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3, 12 logical CPUs, as an unprivileged user, on 2026-11-29 and 2026-11-30. Scripts are in [`../labs/lab4/`](../labs/lab4/). The kernel documentation pages were fetched on 2026-11-30. Items marked **not verified here** could not be run. Reruns on 2026-12-12 matched every deterministic number; measured shares and times varied slightly (nice 0 against 10 gave 9.28 to 9.33, the throttled burst 773 to 860 ms). |

---

## Before you start

Three things from earlier are used all the time.

- **Queues and heaps (B2-ADS).** A queue serves its front and a new item joins the back; a heap gives the smallest key. FIFO and round robin use the first, shortest-job policies the second.
- **Sleeping and spinning (L04).** A blocked task uses no CPU until it is woken; a spinning task keeps a CPU busy.
- **Shares and ratios.** A share is one task's CPU divided by the total, so weights 3 and 1 give 75% and 25%.

## The big picture

```mermaid
flowchart LR
    G["Goals conflict: turnaround, response, fairness"] --> F["FIFO, SJF, STCF: order by length"]
    G --> R["Round robin: bounded response"]
    F --> M["MLFQ: learn from the past"]
    R --> M
    M --> P["Proportional share: weights, vruntime, nice"]
    P --> C["Containers: cpu.weight and cpu.max"]
    P --> L["Observing it: load average, context switches"]
```

**How to read this diagram.** Start at the left box. Sections 3 to 5 are the middle boxes, from simple orders to MLFQ. Sections 6 and 7 cover proportional share, section 10 containers, and sections 8 and 9 how to observe a running system.

**Three questions lead through the lecture.** What does each policy give up? How can a scheduler learn which jobs are interactive without knowing the future? How do we predict a CPU share, or a stall under a quota, before measuring?

**The whole lecture in a few sentences.** Scheduling is a policy on top of the context switch, and the goals conflict: favouring turnaround hurts response, and the reverse. Shortest-first orders win on turnaround but need the future; round robin bounds response; MLFQ learns from observed behaviour. Linux divides the CPU by weights, and a container's CPU limit caps the total used per period, which throttles bursts.

---

## 1. The problem: more runnable tasks than CPUs

Almost any busy machine has more runnable tasks than CPU cores, so something must decide, many times a second, **which task gets which core next, and for how long**. That decision is **scheduling**. The **context switch** (saving one task's registers and loading another's) is the mechanism; the rule that chooses is the **policy**, and the policy is this lecture's subject. The same switching code can serve very different policies.

There is no best policy, because the goals conflict:

| Goal | Who cares | What it asks for |
| --- | --- | --- |
| **Throughput**: jobs finished per second | Batch systems, whoever pays for the machine | Never leave a CPU idle; avoid switching |
| **Turnaround time**: finish each job soon after it arrives | Batch users | Run short jobs before long ones |
| **Response time**: start each job soon after it arrives | Interactive users | Give everyone a turn quickly, so switch often |
| **Fairness**: everyone gets a share | Multi-user and multi-tenant systems | Do not let anyone run to the exclusion of others |

Optimising turnaround means *not* switching away from short jobs; optimising response means switching constantly. Every policy below is a different compromise, and the job of this lecture is to show **exactly what each one gives up**.

## 2. Metrics, defined

For a job write **a** for its arrival time, **s** for the first time it runs, and **c** for its completion time. Then

- **turnaround time** T = c − a (arrival to completion),
- **response time** R = s − a (arrival to first run),
- **throughput** = jobs completed ÷ elapsed time.

The tables below report averages over all jobs. Two modelling choices keep the arithmetic exact: time is in integer **ticks**, and a context switch costs zero ticks. Real switches cost microseconds, which is why a time slice shorter than that is pointless (Section 4).

Everything is computed by the Lab 4 simulator, [`sched_sim.py`](../labs/lab4/sched_sim.py). A job has an arrival tick and a list of bursts alternating CPU, I/O, CPU; a **policy** object with `enqueue`, `pick`, `quantum` and `wants_preempt` decides who runs. The reference results for the fixed workloads are the numbers in the grader, [`check_lab4.py`](../labs/lab4/check_lab4.py), and [`policy_table.py`](../labs/lab4/policy_table.py) prints their averages. The first workload is the classic *convoy*: three jobs arrive together, one long (24 ticks) and two short (3 ticks).

## 3. FIFO, SJF and STCF

**FIFO** (first in, first out, also FCFS) runs jobs in arrival order, each to completion. It is simple and cannot starve a job as long as every job before it finishes, but order decides everything: if the long job comes first, the short jobs wait behind it. This is the **convoy effect**, a short grocery order stuck behind a full cart.

**SJF** (shortest job first) runs, among the jobs that have arrived, the shortest one. When all jobs arrive together and run to completion it is provably optimal for average turnaround, by an exchange argument: if a longer job runs just before a shorter one, swapping them lowers the shorter job's turnaround by the longer one's length and raises the longer job's by only the shorter one's, so the sum falls. SJF needs run lengths in advance (real systems estimate from the previous burst), and it is not optimal with staggered arrivals: a long job that started just before a short one arrives makes the short one wait.

**STCF** (shortest time to completion first, also *preemptive SJF*) fixes that. Whenever a job arrives, compare its length with the time the running job still needs and run the smaller. Run the convoy and a staggered workload (B, C, D arrive at ticks 1, 2, 3):

```bash
cd labs/lab4 && python3 policy_table.py convoy staggered
```

```text
convoy: A(arrive 0, 24), B(arrive 0, 3), C(arrive 0, 3)
  policy      avg turnaround  avg response
  FIFO                 27.00         17.00
  RR q=1               15.67          1.00
  RR q=2               16.33          2.00
  RR q=4               15.67          3.67
  SJF                  13.00          3.00
  STCF                 13.00          3.00
staggered: A(arrive 0, 8), B(arrive 1, 4), C(arrive 2, 9), D(arrive 3, 5)
  policy      avg turnaround  avg response
  FIFO                 15.25          8.75
  RR q=1               19.00          0.75
  RR q=2               19.25          2.00
  RR q=4               18.25          4.50
  SJF                  14.25          7.75
  STCF                 13.00          4.25
```

Check the FIFO convoy by hand. A finishes at 24, B at 27, C at 30, so average turnaround is (24 + 27 + 30) / 3 = 27 and average response is (0 + 24 + 27) / 3 = 17. SJF runs B, C, A: completions 3, 6, 30 give (3 + 6 + 30) / 3 = 13. On the staggered workload SJF (14.25) cannot match STCF (13.00), because A is already running when the short jobs arrive and SJF will not interrupt it.

STCF is the best of these for turnaround and still mediocre for response (4.25 on the staggered workload). It also **starves long jobs** if short ones keep arriving. And it needs the future: no scheduler can know the actual length of a computation in advance. STCF is a benchmark, not a design.

---

🔬 **Section Challenge — Turnaround and response**

**Challenge 1 (Calculation):** Jobs A, B, C all arrive at tick 0 with lengths 5, 2, 1. Compute the average turnaround under FIFO in the order A, B, C and under SJF.

<details><summary>Answer</summary>

FIFO: completions 5, 7, 8, so the average is 20 / 3 = **6.67**. SJF runs C, B, A: completions 1, 3, 8, average (1 + 3 + 8) / 3 = **4**. Every time a shorter job moves ahead of a longer one the sum of completion times falls. (Nothing is preempted, so response equals waiting: FIFO 0, 5, 7 gives 4; SJF 0, 1, 3 gives 1.33.)

</details>

---

## 4. Round robin: trading turnaround for response

**Round robin** (RR) gives each ready job a **time slice** (quantum) of *q* ticks and cycles through them: a job that uses up its slice goes to the **back** of the queue, and a new job joins the back too. With n jobs ready, no job waits more than (n − 1)·q ticks for its first turn, so response time is short and bounded, which is what interactive systems need. In the convoy with q = 1, B and C finish at ticks 8 and 9 instead of 27 and 30, and the average response falls from 17.00 to 1.00.

The price is in the table. On the staggered workload RR with q = 1 has an average turnaround of 19.00, *worse* than FIFO's 15.25: RR stretches every job out by interleaving it with the others. RR is among the worst policies for turnaround when jobs have similar lengths, and, with a small quantum, the best of those listed for response.

The quantum is the knob. It must be much longer than a context switch (microseconds, plus the cost of cold caches afterwards), or the machine spends its time switching, and short enough for good response. A quantum so long that no job uses it up degenerates to FIFO. The staggered table shows the trend as q grows: average response rises from 0.75 to 2.00 to 4.50, toward FIFO's 8.75.

One detail matters for exact answers and trips up first attempts. When a job's slice ends at the same tick as an arrival, which enters the queue first? The simulator's contract (and the grader's numbers) say **arrivals enter before the preempted job**. Change the rule and the schedule changes; that is why the contract is written down in [`sched_sim.py`](../labs/lab4/sched_sim.py).

## 5. Multi-level feedback queues (MLFQ)

STCF is optimal for turnaround but needs the future; RR is good for response but wastes turnaround. **MLFQ** gets a useful part of both without knowing the future, by **learning from the past**: a job that gives up the CPU early is probably interactive and deserves quick service; a job that keeps using its whole slice is a batch job and can wait. It has several queues, each with a priority and (here) its own time slice. The rules, in the form used by the course project:

1. **Priority.** The ready job in the highest-priority non-empty queue runs.
2. **Round robin.** Jobs in the same queue take turns with that queue's slice.
3. **Arrival.** A new job starts in the top queue.
4. **Allotment.** A job's CPU time is added up over *all* its slices at a level. When it has used the level's allotment it moves down one queue, **however often it gave up the CPU in between**.
5. **Boost.** Every *S* ticks, move every job to the top queue with a fresh allotment.

```mermaid
flowchart TD
    New["New job arrives"] --> Q0["Queue 0 (slice 2, allotment 4 ticks)"]
    Q0 -->|"allotment 4 used up, in any mix of slices"| Q1["Queue 1 (slice 4, allotment 8 ticks)"]
    Q1 -->|"allotment 8 used up"| Q2["Queue 2 (bottom, slice 8)"]
    Q0 -->|"blocks for I/O: wakes at the back of Queue 0, usage still counted"| Q0
    Q1 -->|"blocks for I/O: wakes at the back of Queue 1, usage still counted"| Q1
    Q1 -->|"boost every S ticks"| Q0
    Q2 -->|"boost every S ticks"| Q0
```

**How to read this diagram.** A job enters at the top and moves down only by *using CPU*: the downward arrows are labelled with the allotment, not the time slice. The two self-loops are a job that blocks for I/O and returns to the same queue, with the time it already used still counted toward demotion. The two boost arrows are the only way back up. The thing to notice is that demotion depends on **total CPU used at a level**, the rule that stops a program from staying at the top by giving up the CPU just before its slice ends.

Here is the behaviour on the project's *mixed* workload: an interactive job I (ten pairs of 1 tick of CPU and 3 ticks of I/O, then one last CPU tick: 11 CPU ticks in all) with two CPU-bound jobs C1 and C2 of 60 ticks, slices 2, 4, 8, allotments 4 and 8, boost every 40 ticks. These are the first ticks of the trace produced by the instructor reference implementation (not shipped, because writing it is the [project](../project/PROJECT_MLFQ_Scheduler.md)):

```text
start,end,job,level
0,1,I,0
1,3,C1,0
3,5,C2,0
5,7,C1,0
7,8,I,0
8,10,C2,0
10,11,C1,1
11,12,I,0
12,15,C2,1
```

I runs its single tick and blocks. C1 and C2 alternate in 2-tick slices at level 0. After C1's second slice (ticks 5 to 7) it has used 4 ticks, so at tick 10 it runs at level 1. I wakes from I/O at tick 4 and waits its turn behind the tasks already queued at level 0 (it runs at tick 7); when it wakes again at tick 11 the CPU-bound jobs have sunk to level 1, so it preempts C1 and runs **at once**, ahead of C2: that is the whole trick. Measured with the reference implementation, and RR and STCF from the same simulator; the three rows below are condensed from that run into one line per policy (per job: turnaround, response in ticks), not literal script output:

```text
mixed  RR q=2   I: 71, 0    C1: 129, 1    C2: 131, 3    avg turnaround 110.3   avg response 1.33
mixed  STCF     I: 41, 0    C1:  71, 1    C2: 131, 71   avg turnaround  81.0   avg response 24.00
mixed  MLFQ     I: 54, 0    C1: 125, 1    C2: 131, 3    avg turnaround 103.3   avg response 1.33
```

MLFQ keeps RR's response times (1.33) while finishing the interactive job at 54 instead of 71. STCF has far better turnaround (81.0) but C2 waits 71 ticks for its first run. MLFQ does not match STCF on turnaround, because it does not know job lengths, and does not pretend to.

**Two problems and their fixes.** *Starvation*: if short jobs keep the top queue busy, a long job at the bottom may never run; the boost (rule 5) returns every job to the top at least once per *S* ticks. *Gaming*: under the older rule "a job that gives up the CPU before its slice ends keeps its level", a program can compute for most of each slice, issue a trivial I/O and stay at the top forever; rule 4 closes the hole by counting total time. The project's *gaming* workload has an adversary G that computes 1 of its 2 top-level ticks, then does 1 tick of I/O, fifty times, beside two honest CPU-bound jobs. Completion times with the old rule and with rule 4 (condensed from the reference run):

```text
gaming  MLFQ, yield keeps your level    G finishes at 104   C1 at 170   C2 at 169
gaming  MLFQ, rule 4 (total allotment)  G finishes at 175   C1 at 164   C2 at 162
```

Gaming lets G finish far sooner at a cost of 6 to 7 ticks to each honest job (small, because G wants only half a CPU). The exact old-rule finish depends on details the old rule leaves open (does a yield reset the allotment? what does a boost do?): an independent simulator gave 105 to 135 against the reference's 104, while the rule-4 row reproduces exactly. Rule 4 has its own cost (in the mixed workload I finishes at 54, against 47 if its early yields kept its level): a long-lived interactive job eventually uses up its allotments and is demoted until the next boost. The boost period *S* and the allotments are tuning decisions: a small *S* lets batch jobs keep re-entering the top and disturbing interactive ones; a large *S* prolongs starvation.

---

🔬 **Section Challenge — MLFQ**

**Challenge 2 (Reasoning):** A program computes for 1 tick, performs a 1-tick I/O, and repeats; the top queue has a 4-tick allotment. After 8 ticks of CPU in total, at which level does it run under rule 4, and under the old "yield keeps your level" rule?

<details><summary>Answer</summary>

Under rule 4 its level-0 total reaches 4 after four 1-tick runs, so it moves to queue 1; with allotment 8 there, it stays in queue 1 until 12 ticks of CPU in total, so after 8 ticks it runs in **queue 1**, and each return from I/O now waits behind any job in queue 0. Under the old rule it never uses a full slice, so it is still at **level 0** after any number of cycles. That difference is the loophole.

</details>

---

## 6. Proportional share: from "who is first" to "who gets how much"

MLFQ asks *who is most urgent*. A second family asks *what fraction of the CPU does each task deserve?* Give each task **tickets** (a weight) and aim for proportional shares. A **lottery scheduler** draws a random ticket each slice and runs its holder. Run [`lottery_demo.py`](../labs/lab4/lottery_demo.py) with 1024 tickets against 335:

```text
tickets 1024 and 335: expected share of A = 75.3%
      100 draws: A got  72.0%
     1000 draws: A got  77.1%
   100000 draws: A got  75.3%
```

The share converges slowly: its standard deviation after *n* draws is √(p(1−p)/n), 4.3 percentage points at 100 draws and 1.4 at 1,000, so a lottery is unfair over short intervals. The deterministic alternative keeps a **virtual runtime** (vruntime) per task: always run the task with the **smallest vruntime**, and while it runs advance its vruntime by (time run) × 1024 ÷ weight. A heavy task's clock ticks slowly, so it stays smallest and runs longer. [`fair_share_sim.py`](../labs/lab4/fair_share_sim.py) is that scheduler in about twenty lines:

```bash
python3 fair_share_sim.py 0 5
```

```text
weights 1024 and 335: predicted share 75.3% / 24.7%
simulated over 100000 ticks: 75.3% / 24.7%   ratio 3.06
```

Derive why. After the system has run for a long time every task's vruntime is about equal (otherwise the smaller one would be running). If task A ran *a* ticks and task B ran *b* ticks, then a·1024/w<sub>A</sub> ≈ b·1024/w<sub>B</sub>, so **a : b = w<sub>A</sub> : w<sub>B</sub>**. Shares are proportional to weights, with no randomness and with the error never larger than one slice. This is the idea behind Linux's default scheduler.

## 7. Linux: nice, weights, and CFS to EEVDF

Linux uses several scheduling classes; ordinary programs belong to the **fair class**, which implements proportional share. A task's **nice value**, from −20 to 19 (default 0, higher means *nicer to others*), selects its weight from a fixed table in the kernel: nice 0 has weight 1024 and **each step changes the weight by about 1.25 times**, so nice 5 has weight 335 and nice 10 has weight 110. (The table's entries for 0 to 10 are used in [`fair_share_sim.py`](../labs/lab4/fair_share_sim.py); they are not re-verified here against the kernel source, but the measurements below agree with them to two digits. The kernel's own nice-design page, fetched 2026-11-30, says nice levels are *multiplicative*, so the effect of one step does not depend on the starting level, and gives the example that a pair at nice +10 and +11 splits the CPU 55% to 45%; a 1.25 ratio gives 55.6% to 44.4%.)

**Predict, then measure.** Two CPU-bound Python loops are pinned to one CPU with `taskset` (here: with `os.sched_setaffinity` before forking, which is what `taskset` calls), one at nice 0 and one at nice 5. Before running, write down the CPU share each should get: weights 1024 and 335 give 1024 / 1359 = **75.3%** and **24.7%**. Then run [`nice_share.py`](../labs/lab4/nice_share.py), which reads each child's `utime + stime` from `/proc/PID/stat` after a fixed ten seconds:

```bash
python3 nice_share.py 0 5 10 0
```

```text
nice   0:   7.53 s of CPU   share  75.4%
nice   5:   2.46 s of CPU   share  24.6%
sum 9.99 s of 10 s interval on cpu 0
ratio measured 3.06
```

The prediction was 75.3%; the measurement is 75.4%. The ratio 3.06 is 1024 / 335 = 3.057. Two more runs show the table at work. Equal nice values split 49.9% / 50.1%. Nice 0 against nice 10 predicts 1024 / 110 = 9.31 and measured **9.33** (90.3% / 9.7%). Shares are computed from the sum of CPU actually received, because on a busy shared machine the interval total can differ slightly from the wall-clock interval.

**CFS and EEVDF.** Before 6.6 the fair class was the *Completely Fair Scheduler* (CFS), built on the vruntime idea above. The kernel documentation (docs.kernel.org, "EEVDF Scheduler", fetched 2026-11-30) says Linux began moving from CFS to **EEVDF** (Earliest Eligible Virtual Deadline First) in **version 6.6**, so the kernel measured here (6.6.87) runs EEVDF. Per that page, each task has a *lag*: the service it deserved minus the service it received. Only tasks with lag of zero or more are eligible, and among them the scheduler runs the one with the **earliest virtual deadline**; on newer kernels (the documentation page describes it; 6.12 or later, not verified here), tasks that ask for shorter slices via `sched_setattr()` get earlier deadlines and so better latency. Weights still decide the *share*; what changed is how latency is arranged inside it. The page gives no weight numbers, so the table above stays marked as not re-verified, and internals such as the default slice length are **not verified here** (`/sys/kernel/debug/sched` is denied to an unprivileged user).

---

## 8. Task states, the run queue and the load average

A task is always in one state, and only some states compete for the CPU.

```mermaid
flowchart LR
    Runnable["Runnable, state R (in the run queue)"] -->|"scheduler picks it"| Running["Running, state R (on a CPU)"]
    Running -->|"slice ends or a higher-priority task wakes: involuntary switch"| Runnable
    Running -->|"sleeps or waits for I/O: voluntary switch"| Sleeping["Sleeping, state S (interruptible)"]
    Running -->|"inside a kernel wait that cannot be interrupted, usually disk I/O"| DState["Uninterruptible, state D"]
    Sleeping -->|"event arrives or signal"| Runnable
    DState -->|"the I/O completes"| Runnable
    Running -->|"exit"| Gone["Exited"]
```

**How to read this diagram.** Follow one task. It sits in the run queue as *runnable*, the scheduler puts it on a CPU, and it leaves the CPU in one of two ways: it is thrown off (the arrow back to runnable, an **involuntary** context switch) or it gives the CPU up because it must wait (the arrows to sleeping or uninterruptible, a **voluntary** switch). The thing to notice is that both `R` boxes are the same state in `ps` and in `/proc`: a task waiting for a CPU and a task using one both show `R`, so "R" means *wants the CPU or has it*.

The **load average** is three numbers (the last 1, 5 and 15 minutes) in `/proc/loadavg`: a damped average of the number of tasks that are runnable **plus, on Linux, tasks in uninterruptible sleep (D)**. It is *not* CPU utilisation. A load of 4 means all CPUs busy with nothing waiting on a 4-CPU machine, but two tasks always waiting on a 2-CPU machine; a high load with idle CPUs usually means many tasks stuck in D (or tasks pinned to a few busy CPUs), typically on a slow disk or network file system (creating a D-state task needs a slow device: **not verified here**). Start four CPU-bound loops and sample `/proc/loadavg` with [`loadavg_demo.py`](../labs/lab4/loadavg_demo.py):

```bash
python3 loadavg_demo.py 4 60
```

```text
before                       loadavg(1,5,15 min) = 0.16 0.03 0.01   running/total = 1/300
4 busy loops, t=10 s         loadavg(1,5,15 min) = 0.91 0.20 0.06   running/total = 7/257
4 busy loops, t=30 s         loadavg(1,5,15 min) = 1.79 0.44 0.15   running/total = 5/246
4 busy loops, t=60 s         loadavg(1,5,15 min) = 2.66 0.79 0.27   running/total = 5/246
```

The fourth field is *runnable now / total tasks*. The 1-minute average should climb as 4 × (1 − e<sup>−t/60</sup>), **2.53** after 60 seconds; the measured 2.66 is a little higher, partly because the run started at 0.16 rather than 0 (4 − 3.84·e<sup>−1</sup> = 2.59) and partly because other tasks were also runnable (the field shows 5 to 7, not 4). The starting load matters too: a rerun that began at 0.90 read 2.86 at 60 seconds, which is 4 − (4 − 0.90)·e<sup>−1</sup> = 2.86. Load average **lags**: 0.91 after ten seconds of full load. For *now*, use the run-queue length in `vmstat` or `top`.

## 9. Context switches: voluntary and involuntary

`/proc/PID/status` counts how often a task left the CPU: `voluntary_ctxt_switches` when it blocked (the arrows from running to sleeping in the state diagram) and `nonvoluntary_ctxt_switches` when the scheduler took the CPU away. Predict first. A CPU-bound task never blocks, so it should show **no** voluntary switches; against a competitor on the same CPU it should be preempted at the end of each slice, so many involuntary ones. A task that sleeps 10 ms at a time should show about 100 voluntary switches per second and almost no involuntary ones. [`ctx_switches.py`](../labs/lab4/ctx_switches.py) pins three tasks to one CPU for five seconds: two spinners and one sleeper.

```bash
python3 ctx_switches.py 5 0
```

```text
process                     voluntary  involuntary  state   over 5 s on cpu 0
cpu-bound A                         0          686      R
cpu-bound B (competitor)            0          697      R
sleeper                           493            0      S
```

The sleeper made 493 voluntary switches in five seconds (about 99 per second, one per nap, as predicted) and was never preempted. The spinners were preempted about 690 times each; they got about 2.5 s each, so the mean stretch between preemptions was 2.5 s / 690, roughly **3.6 ms** (4.0 ms with the sleeper removed: its wake-ups also preempt) (the kernel's setting itself is **not verified here**). In practice: many *involuntary* switches mean a task wants more CPU than it gets; many *voluntary* ones mean it waits on I/O, locks or timers.

## 10. Containers: cpu.weight, cpu.max, and Kubernetes

Linux **cgroup v2** attaches resource controls to groups of tasks. Two of them decide CPU, the two halves of this lecture. **`cpu.weight`** (1 to 10000, default 100) is *proportional share* between sibling groups and matters only under contention, like nice. **`cpu.max`** is a **quota and period** in microseconds, `"QUOTA PERIOD"`, such as `50000 100000`: the group may use at most QUOTA µs of CPU in every PERIOD µs (default period 100 ms), even on an idle machine, so it is a **cap**, not a share.


Both work **without privileges** through systemd. [`cgroup_busy.py`](../labs/lab4/cgroup_busy.py) spins and reports the CPU charged to its own cgroup. Two scopes on one CPU, weights 300 and 100:

```bash
taskset -c 0 systemd-run --user --scope -q -p CPUWeight=300 python3 cgroup_busy.py A 8 &
taskset -c 0 systemd-run --user --scope -q -p CPUWeight=100 python3 cgroup_busy.py B 8 ; wait
```

```text
A: cpu.weight=300 cpu.max='max 100000' CPU charged to the cgroup = 6.55 s of 8 s
B: cpu.weight=100 cpu.max='max 100000' CPU charged to the cgroup = 2.22 s of 8 s
```

The two add to 8.77 s, more than 8 s of one CPU: the two 8 s windows overlapped only partly, so each scope was also charged some time alone. The ratio 6.55 / 2.22 = 2.95 is therefore only roughly the weight ratio 3 (a rerun gave 6.02 and 2.11). For the cap, `systemd-run --user --scope -p CPUQuota=50% CMD` was accepted without a password and produced a cgroup with `cpu.max` = `50000 100000` (creating a cgroup directly with `mkdir` under `/sys/fs/cgroup` is refused: Permission denied). With [`cgroup_probe.py`](../labs/lab4/cgroup_probe.py), one CPU-bound process got CPU seconds ÷ wall seconds of 1.00 outside the scope and **0.50** inside it.

**Throttling a burst.** The quota covers *all* threads of the group. Four threads needing 100 ms of CPU each, under `50000 100000`, need 400 ms of CPU but only 50 ms is available per 100 ms period. With four free CPUs they burn the 50 ms in 50 / 4 = **12.5 ms**, and the kernel then **throttles** the group until the period ends. 400 / 50 = 8 periods are needed; the first 7 are used up, and the last needs only 12.5 ms of wall time, so the burst ends at 7 × 100 + 12.5 = **712.5 ms** instead of 100 ms. [`throttle_math.py`](../labs/lab4/throttle_math.py) does the arithmetic:

```text
4 threads x 100 ms CPU each, cpu.max = 50000 100000
  CPU the burst needs  : 400 ms
  quota per period     : 50 ms of CPU  = 0.5 CPUs on average
  without a quota      : 100 ms wall (one CPU per thread)
  wall time with quota : 712.5 ms
  runs for 12.5 ms of each 100 ms period, then is throttled
```

```mermaid
flowchart LR
    P1["Period 1, 0 to 100 ms: 4 threads run 12.5 ms (quota 50 ms used)"] --> T1["Throttled for 87.5 ms: no thread runs"]
    T1 --> P2["Period 2: quota refilled, 4 threads run 12.5 ms"]
    P2 --> T2["Throttled again for 87.5 ms"]
    T2 --> Dots["... periods 3 to 7 the same ..."]
    Dots --> P8["Period 8: the last 50 ms of CPU needs 12.5 ms of wall time: done at 712.5 ms"]
```

**How to read this diagram.** Time runs left to right through the 100 ms periods. In every period the four threads spend the whole quota almost at once, in 12.5 ms, and then the group is frozen until the period ends and the quota is refilled. The thing to notice is that **average CPU use is capped at 0.5 CPU, yet the work finishes in bursts followed by long stalls**: a request that would take 100 ms unthrottled takes seven times as long, with latency spikes, not errors.

Measure it with [`throttle_measure.py`](../labs/lab4/throttle_measure.py). It uses processes, because CPython threads cannot burn CPU in parallel in the default build (the global interpreter lock), and the quota counts every task of the cgroup the same way; four threads use about one CPU, still above the 0.5-CPU quota: a threaded version was throttled too (745 to 763 ms, `nr_throttled` +7), but in 50 ms runs, not 12.5 ms ones, so it does not show this section's four-CPU arithmetic. Four processes burn 100 ms of CPU each inside a 50% scope, and `cpu.stat` is read before and after:

```bash
systemd-run --user --scope -q -p CPUQuota=50% python3 throttle_measure.py 4 100
```

```text
4 processes x 100 ms CPU each: wall 792 ms
  nr_periods      +8
  nr_throttled    +8
  throttled_usec  +2713688
```

Without the quota the same burst took 112 ms and showed no periods. Three runs in the scope took 792, 860 and 786 ms (eight or nine throttled periods), and three reruns 773, 790 and 778 ms against the predicted 712.5 ms. The arithmetic assumes the burst begins exactly at a period boundary with a full quota; real bursts begin at an arbitrary phase of the period and spend time starting the processes, so measured times scatter around the prediction. For a second burst, six processes of 50 ms each under `CPUQuota=200%`, the same arithmetic predicts 116.7 ms and three runs took 105, 103 and 126 ms, and eight reruns took 60 to 128 ms. Seven of the eight were throttled (`nr_throttled` rose); one, at 60 ms, was not, and the reason was not investigated. `throttled_usec` (2.7 s) exceeds the wall time because the kernel adds up the group's throttled time on every CPU it ran on, one per process here: 8 periods × 87.5 ms × 4 = 2.8 s.

**Kubernetes.** A container runtime configures the same two controls from a pod's `resources` (the operator's view is in [Reading the Pod spec like an operator](../../../../22_DevOps/18_Kubernetes_Complete.md#reading-the-pod-spec-like-an-operator) and is not repeated here). A CPU **request** becomes the group's **weight** (a share under contention, and the basis for placing the pod on a node); a CPU **limit** becomes its **quota**, with the default 100 ms period. A limit of `500m` is the `50000 100000` measured above, so a multi-threaded service under a 0.5-CPU limit is throttled in the pattern of the timeline. The exact millicores-to-`cpu.weight` conversion is **not verified here** (it needs a cluster); the proportionality is what matters.

```mermaid
flowchart TD
    Spec["Pod spec: resources.requests.cpu 250m, resources.limits.cpu 500m"] --> Req["requests.cpu: used by the Kubernetes scheduler to place the pod, and set as the container cgroup's cpu.weight"]
    Spec --> Lim["limits.cpu: set as the container cgroup's cpu.max quota and period"]
    Req --> Contended{"Is the node's CPU contended?"}
    Contended -->|"yes"| Share["Weight decides the share: 250m gets about a quarter of what a 1000m request gets"]
    Contended -->|"no"| Free["The container may use idle CPU up to its limit"]
    Lim --> Cap["Quota caps usage even on an idle node: 500m means 50 ms per 100 ms across all threads"]
    Cap --> Throttle["Above the cap: throttled (latency spikes, nr_throttled rises), never killed"]
```

**How to read this diagram.** Start at the pod spec and follow the two branches. The request branch ends in *relative* behaviour: it matters only when the node is busy. The limit branch ends in an *absolute* cap: it applies on an idle node too and shows up as throttling. The thing to notice is the last box: exceeding a CPU limit does not kill the container (a memory limit does); it slows it down, which is why the symptom is latency rather than a crash.

---

🔬 **Section Challenge — Weights, quotas and shares**

**Challenge 3 (Calculation):** Three CPU-bound tasks share one CPU at nice 0, nice 0 and nice 5. What share does each get? What if the machine had four CPUs and these were the only runnable tasks?

<details><summary>Answer</summary>

Weights 1024, 1024 and 335 sum to 2383, so the shares are 43.0%, 43.0% and 14.1% of the one CPU. With four CPUs each task can have a CPU to itself and **every one gets 100%**: weights only matter when tasks *compete*. This is why a nice value or a Kubernetes CPU request never slows a task on an idle machine.

</details>

**Challenge 4 (Calculation):** A service has `limits.cpu: 1` (quota 100000 per 100000 µs) and runs 8 busy threads on a 16-CPU node. When it receives a burst needing 400 ms of CPU, how long does the burst take, and how long is the group throttled in the first period?

<details><summary>Answer</summary>

Quota 100 ms per period; 8 threads use it up in 100 / 8 = **12.5 ms** of wall time and are then throttled for the remaining **87.5 ms**. The burst needs 400 / 100 = 4 periods, the last of which takes only the time to burn the remaining quota: 3 × 100 + 12.5 = **312.5 ms** instead of the 50 ms (400 ms ÷ 8 threads) it would take unthrottled. Lowering the thread count to the limit, or raising the quota, removes the stall.

</details>

---

## 11. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Service is slow in bursts, CPU graphs show well under the limit | CPU quota throttling: the average is below the cap but each period's quota is spent in a few milliseconds | `nr_throttled` and `throttled_usec` in the container's `cpu.stat` rise | Raise or remove the CPU limit, or reduce the number of busy threads to match it |
| High load average, CPUs idle | Usually many tasks in uninterruptible sleep (D), waiting on a slow disk or file system (or tasks pinned to a few CPUs) | `ps` shows state `D`; `vmstat` shows `b` blocked | Fix the I/O device or mount; do not add CPUs |
| High load average, CPUs 100% busy | More runnable tasks than CPUs | Run-queue length (`vmstat` `r` column) above the CPU count; high involuntary switches | Reduce work, add CPUs, or lower the priority of batch work |
| One tenant starves the rest | No quota, or quotas only | Compare per-cgroup `cpu.stat usage_usec` | Set weights (requests) *and* a cap where isolation is required |
| Interactive job becomes sluggish after a while under MLFQ | Its total CPU used up its allotments and it was demoted | Trace shows its level rising | Tune allotments or the boost period |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A shorter quantum always gives better response." | A slice near the cost of a context switch spends the machine on switching (section 4). |
| "Nice and `cpu.weight` split the CPU on any machine." | They matter only under contention, so an idle machine ignores them (section 10). |
| "A high load average means busy CPUs." | On Linux it also counts tasks in uninterruptible sleep (section 8). |
| "A container over its CPU limit is killed." | It is throttled and slowed, never killed (section 10). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Quantum** | the longest a task may run before it is preempted, also called the time slice |
| **Convoy effect** | short jobs stuck behind one long job |
| **Allotment** | the total CPU a job may use at one MLFQ level before moving down |
| **Virtual runtime** | a per-task clock that advances more slowly for heavier tasks |
| **Nice value** | a number from -20 to 19 that picks a task's weight |
| **Throttling** | freezing a cgroup until its period ends after it used its quota |

## 12. The lecture on one page

- On the convoy workload FIFO averaged 27.00 ticks of turnaround and SJF or STCF 13.00; round robin with q = 1 cut response from 17.00 to 1.00.
- On the mixed workload MLFQ kept round robin's response of 1.33 and finished the interactive job at 54 instead of 71. On the gaming workload, rule 4 moved the gaming job's finish from 104 to 175.
- Nice 0 against nice 5 predicted 75.3% and measured 75.4%, from weights 1024 and 335.
- Four spinning loops took the load average to 2.66 in 60 s; the sleeper made 493 voluntary switches and the spinners about 690 involuntary ones.
- A quota of 50000 per 100000 µs turned a 100 ms burst on four threads into a predicted 712.5 ms and a measured 773 to 860 ms.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in parentheses.

1. Round robin with q = 2 on A (arrives 0, 4 ticks), B (arrives 0, 2 ticks) and C (arrives 2, 2 ticks). Arrivals enter before a preempted job. When does each finish, and what is the average response? What changes if the preempted job entered first? (4)
2. Two tasks have weights 1024 and 512. Each tick the task with the smaller vruntime runs and its vruntime grows by 1024 ÷ weight; a tie goes to A. Who runs in the first six ticks, and what ratio results? (6)
3. Four CPU-bound loops start on a machine whose 1-minute load is 0. What does the load read after 120 s, and when does it first read 2.0? Ignore other tasks. (8)
4. A (arrives 0, 6 ticks) and B (arrives 2, 2 ticks). Find the average turnaround and B's response under SJF and under STCF. (3)

<details><summary>Answers with reasons</summary>

1. A runs 0 to 2. At tick 2 C arrives and A's slice ends, so the queue is B, C, A. B runs 2 to 4, C 4 to 6, A 6 to 8. Finishes: B 4, C 6, A 8. Responses 0, 2, 2: average 1.33. If the preempted A entered first the queue would be B, A, C: A finishes at 6, C at 8, and C's response becomes 4 (average 2.00). The average turnaround is 5.33 either way, so only the order and one response change.
2. The increments are 1 for A and 2 for B. The order is A, B, A, A, B, A: after A runs twice both clocks read 2 and the tie goes to A. A ran 4 ticks and B 2, a ratio of 2 : 1, the weight ratio.
3. Load follows 4 × (1 − e^(−t/60)), so after 120 s it reads 4 × (1 − e^(−2)) = 3.46. The formula crosses 2.0 when e^(−t/60) = 0.5, at t = 60 ln 2 = 41.6 s; the kernel updates every 5 s, so the first value printed above 2.0 is at 45 s.
4. SJF cannot interrupt A: A finishes at 6 and B runs 6 to 8, so turnarounds are 6 and 6, average 6.00, and B's response is 4. STCF switches to B at tick 2, because 2 is less than A's remaining 4: B finishes at 4 (turnaround 2, response 0) and A at 8, so the average is 5.00.

</details>

If all four are right, do [Lab 4](../labs/LAB4_Scheduler_Simulator.md).

**Next:** L07 turns from time to space: virtual addresses, page tables and the TLB. Scheduling returns in the project, where you build the MLFQ policy.

## Reading

- OSTEP Ch 7 *CPU Scheduling* and Ch 8 *Multi-level Feedback* (before Lab 4), Ch 9 *Lottery Scheduling* (before the vruntime section), Ch 10 *Multi-CPU Scheduling* (per-CPU run queues and balancing; sections 3 to 7 and 9 used one CPU, kept there with `taskset`; sections 8 and 10 used several).
- Kernel documentation, `docs.kernel.org`: "EEVDF Scheduler" and "Scheduler Nice Design" (the two pages cited in Section 7).

Chapter numbers and titles were checked against the OSTEP page (version 1.10); the contents summaries in this lecture are this course's own, not the book's.
