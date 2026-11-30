> **Navigation**: [← B3-OS syllabus](../README.md) · Week 6 · Lecture: [L06 CPU scheduling](../lectures/L06_CPU_Scheduling.md) · Exercises: [Sheet 3, Part B](../exercises/SHEET3_Synchronisation_And_Scheduling.md#part-b--scheduling-l06) · Next: [Project: MLFQ scheduler](../project/PROJECT_MLFQ_Scheduler.md)

# Lab 4 — A Scheduler Simulator

| | |
| --- | --- |
| **Goal** | Read a discrete-event scheduler simulator, implement round robin and SJF/STCF as policies for it, and compare policies by turnaround and response time. Predict, then measure, how Linux splits one CPU between two tasks of different nice values. |
| **Outcomes tested** | B3-OS outcome 6 |
| **Time** | about 3 hours |
| **Environment** | Linux or WSL2 Ubuntu 24.04, Python 3.12, at least 2 CPU cores for the measurement steps. Nothing to install or download. |
| **Files** | Everything is in [`lab4/`](lab4/): the provided engine `sched_sim.py` (do not edit), your starter `lab4_student.py`, the grader `check_lab4.py`, and the experiment scripts `policy_table.py`, `nice_share.py`, `fair_share_sim.py`, `lottery_demo.py`, `ctx_switches.py`, `loadavg_demo.py`, `cgroup_probe.py`, `cgroup_busy.py`, `throttle_math.py`, `throttle_measure.py` |
| **Graded by** | `python3 check_lab4.py lab4_student.py` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | WSL2 Ubuntu 24.04, kernel 6.6.87, Python 3.12.3, 12 logical CPUs, unprivileged user, 2026-11-29 and 2026-11-30. The grader is pure arithmetic on integers (no timing), so its results do not depend on the machine. The measurement steps give shares and ratios that do not depend on the machine's speed; absolute seconds do. |

## Setup

From this course's `labs/` folder:

```bash
cp -r lab4 ~/os-lab4 && cd ~/os-lab4
python3 --version        # expected: Python 3.12.x
nproc                    # expected: 2 or more
```

Keep `sched_sim.py` next to `check_lab4.py`: the grader uses **its own copy** of the engine from its folder, so editing yours does not change the grade.

## Step 1 — Read the engine and run the worked example

Open `sched_sim.py` and read the docstring at the top. Three things to understand before writing any code:

- A **job** is `Job(name, arrival, bursts)`; `bursts` alternates CPU, I/O, CPU, ... and always has odd length. `[5]` is one 5-tick CPU burst.
- A **policy** is a class with `enqueue(task, now, reason)`, `pick(now)`, `quantum(task)` and optionally `wants_preempt(running, now)`. The engine does everything else: arrivals, I/O, counting ticks, results.
- The order of events in one tick is fixed: arrivals and I/O completions are enqueued **first**, then a task whose quantum ended (or who is to be preempted) is enqueued, then the CPU picks. The grader's numbers depend on this rule.

`lab4_student.py` contains `FIFO` as the worked example. Run it:

```bash
python3 lab4_student.py
```

**Expected output:**

```text
FIFO on A(0,5) B(1,3) C(2,1)
  job    completion turnaround response
  A               5          5        0
  B               8          7        4
  C               9          7        6
  average turnaround 6.33, average response 3.33
```

**Check:** by hand, B arrives at tick 1 and cannot run until A ends at tick 5, so its response is 5 − 1 = 4, and it finishes at 5 + 3 = 8 with turnaround 8 − 1 = 7. Your hand numbers for C must be 9, 7 and 6.

## Step 2 — Predict round robin on paper

Before writing Task A, trace round robin with quantum 2 on this workload: A arrives at 0 with 4 ticks, B at 0 with 4, C at 2 with 2, D at 2 with 2. Write down who runs in each 2-tick slice and each job's completion time. **Remember the rule from Step 1: at tick 2, C and D are enqueued before the preempted A.**

**Check (after you finish Task A):** the engine must give completions A = 10, B = 12, C = 6, D = 8. If your hand trace has C and D finishing later, you put A ahead of them.

## Step 3 — Predict, then measure, the nice-value split

On Linux every task of the fair class has a weight derived from its nice value, and CPU time under contention is divided in proportion to weight (lecture L06, Section 7). Weights: nice 0 = 1024, nice 5 = 335.

**Predict** (write these down before running anything): the CPU share of a nice-0 loop and a nice-5 loop pinned to one CPU. Then run:

```bash
python3 fair_share_sim.py 0 5      # the model: a virtual-runtime scheduler with these weights
python3 nice_share.py 0 5 10 0     # the real thing: two busy loops on CPU 0 for 10 s, read /proc/PID/stat
```

**Expected output** (the second command's seconds vary, the shares and ratio must not):

```text
weights 1024 and 335: predicted share 75.3% / 24.7%
simulated over 100000 ticks: 75.3% / 24.7%   ratio 3.06
nice   0:   7.53 s of CPU   share  75.4%
nice   5:   2.46 s of CPU   share  24.6%
sum 9.99 s of 10 s interval on cpu 0
ratio measured 3.06
```

**Check:** your prediction (75.3% and 24.7%) must match the measurement within 2 percentage points. Then predict nice 0 against nice 10 (weights 1024 and 110) and run `python3 nice_share.py 0 10 8 0`; the measured ratio on the reference machine was 9.33 against a predicted 9.31.

If the sum is far below the interval, other programs are using CPU 0: try another CPU number as the last argument. If it fails with a CPU error, your machine has fewer CPUs than the number you passed.

## Step 4 — Task A: round robin

In `lab4_student.py`, implement `RoundRobin(quantum)`:

- `enqueue` appends the task to the **back** of one ready queue, whatever the reason (new arrival, I/O finished, quantum expired);
- `pick` removes and returns the task at the **front**, or `None` if the queue is empty;
- `quantum` returns the slice length.

Run the grader on just this task by looking at the lines that start `Task A`:

```bash
python3 check_lab4.py lab4_student.py | grep "Task A"
```

**Check:** all `Task A` lines must say `[PASS]`. Your Step 2 prediction must match the line for `ties`.

## Step 5 — Task B: SJF and STCF

Implement `SJF` and `STCF` (STCF extends SJF; it only adds `wants_preempt`):

- SJF keeps the ready tasks; `pick` chooses the one with the smallest `task.remaining` (ticks left in its **current CPU burst**); ties go to the task that has been ready longest (`ready_since`), then to the smaller `task.index`; `quantum` returns `None`.
- STCF additionally returns `True` from `wants_preempt` when some ready task has **strictly less** time left than the running one. Equal times must **not** preempt.

**Check:** all `Task B` lines must say `[PASS]`. Run `python3 policy_table.py staggered` for the exact averages your results should give: SJF 14.25 and STCF 13.00 average turnaround.

## Step 6 — Graded task

```bash
python3 check_lab4.py lab4_student.py ; echo "exit=$?"
```

**Expected when done** (36 checks: 6 for the FIFO example, 18 for Task A, 12 for Task B; the first and last lines shown):

```text
[PASS] worked example: fifo on convoy
...
[PASS] Task B: stcf on with_io
RESULT: ALL PASS
exit=0
```

Each line compares the completion, turnaround and response time of **every job** with an exact integer expectation on a fixed workload: `convoy`, `staggered`, `ties` (equal arrivals and equal lengths), `equal` (equal remaining times at an arrival), `idle_gap` (the CPU is idle between jobs) and `with_io` (jobs with I/O bursts). A failing line shows the first job that differs and the (completion, turnaround, response) you produced against the expected triple.

**How the grader was tested.** Three ways, all run on the reference machine:

| Submission | Result |
| --- | --- |
| The empty starter (`lab4_student.py` unchanged) | 6 pass (the provided FIFO), 30 fail, `RESULT: SOME FAILED`, exit 1 |
| Round robin that puts a preempted task at the **front** of the queue | 21 pass, 15 fail (every RR line with more than one slice) |
| STCF that never preempts (that is, SJF) | 34 pass, 2 fail (`staggered` and `with_io`) |
| SJF whose tie-break prefers the later task | 32 pass, 4 fail |
| STCF that preempts on equal remaining time (`<=` instead of `<`) | 35 pass, 1 fail (`equal`) |
| Engine variant that measures response from tick 0 instead of from arrival (a bug in `sched_sim.py` itself) | 6 pass, 30 fail |
| The reference solution below | 36 pass, 0 fail, `RESULT: ALL PASS`, exit 0; also on `taskset -c 0,1` |

The grader has no timing threshold, so it cannot fail on a slow machine. The expected values were also compared with an independently written simulator on 3,000 random single-burst workloads (RR with four quanta, SJF and STCF; no differences).

<details><summary>Reference solution (open only after your checker passes or after a real attempt). These classes replace the two TODO classes in `lab4_student.py`; pasted there, the checker prints ALL PASS.</summary>

```python
# Task A
class RoundRobin:
    def __init__(self, quantum):
        self.quantum_ticks = quantum
        self.q = deque()
    def enqueue(self, task, now, reason):
        self.q.append(task)                 # new, woken and preempted tasks all go to the BACK
    def pick(self, now):
        return self.q.popleft() if self.q else None
    def quantum(self, task):
        return self.quantum_ticks

# Task B
class SJF:
    def __init__(self):
        self.ready = []
    def enqueue(self, task, now, reason):
        self.ready.append(task)
    def pick(self, now):
        if not self.ready:
            return None
        best = min(self.ready, key=lambda t: (t.remaining, t.ready_since, t.index))
        self.ready.remove(best)
        return best
    def quantum(self, task):
        return None

class STCF(SJF):
    def wants_preempt(self, running, now):
        return any(t.remaining < running.remaining for t in self.ready)
```

Why it is correct: the engine enqueues arrivals and woken tasks first and the preempted task last, so a single FIFO queue is round robin. `pick` for SJF chooses the minimum of a key that encodes the whole tie-breaking rule. STCF asks the engine to preempt only when a ready task is **strictly** shorter; the engine then re-enqueues the running task, whose `ready_since` is the current tick, so on a tie the preempted task does not jump ahead of a task that has waited as long (that is the `equal` workload). Why `remaining` is the right key with I/O: the engine resets it to the length of the next CPU burst after every I/O wait, which is what SJF compares.

</details>

## Questions to answer in your lab notes

1. In Step 3 the nice-5 loop got 24.6% of the CPU although it never blocked. Which part of the scheduler guarantees it is not starved, and what would the shares be on a 2-CPU machine without pinning?
2. On the `staggered` workload RR has far better average response than FIFO and far worse average turnaround. Explain both from the schedule, not from the numbers.
3. The `equal` workload exists because one tie-break rule makes STCF with `<=` indistinguishable from STCF with `<`. Which rule, and why does the input order of the jobs matter?
4. Both Task A and Task B ignore context-switch cost. Pick a quantum for RR on the `convoy` workload if a switch costs 1 tick, and compute the average turnaround it gives; use `sched_sim.py` to check (hint: model a switch as 1 extra tick at the end of each slice by lengthening jobs).

## Optional: the other measurements

The lecture's context-switch, load-average and cgroup measurements run from this folder: `python3 ctx_switches.py 5 0`, `python3 loadavg_demo.py 4 60`, `python3 throttle_math.py 4 100 50000 100000`, and `systemd-run --user --scope -q -p CPUQuota=50% python3 throttle_measure.py 4 100`. The last works without privileges where systemd user sessions are available, and uses processes rather than threads because CPython threads cannot burn CPU in parallel (the GIL), whereas the quota counts all tasks of the cgroup alike; if your system refuses it, the lab does not depend on it.

## Clean-up

```bash
cd ~ && rm -rf ~/os-lab4
```
