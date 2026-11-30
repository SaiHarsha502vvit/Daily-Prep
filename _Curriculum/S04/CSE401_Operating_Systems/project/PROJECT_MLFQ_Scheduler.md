> **Navigation**: [← B3-OS syllabus](../README.md) · Weeks 13–14 · Builds on: [Lab 4](../labs/LAB4_Scheduler_Simulator.md) and [L06](../lectures/L06_CPU_Scheduling.md) · Marking: [RUBRIC.md](RUBRIC.md)

# Project — An MLFQ Scheduler, Its Traces and a Comparison

| | |
| --- | --- |
| **Goal** | Implement a multi-level feedback queue policy in the Lab 4 simulator, run it on three provided workloads (an interactive job mixed with CPU-bound jobs, an adversary that tries to game the scheduler, and a starvation stream), produce a trace for each, and write a short report comparing MLFQ with round robin and STCF on turnaround and response time. |
| **Outcome tested** | B3-OS outcome 6 (compare scheduling policies by the metric each optimises, and simulate them) |
| **Time** | about 18 hours (budget 15 to 20) |
| **Environment** | Linux or WSL2 Ubuntu 24.04, Python 3.12. Nothing to install. |
| **Files** | [`files/`](files/): `sched_sim.py` (the Lab 4 engine, unchanged), `workloads.py` (workloads and parameters), `mlfq_starter.py` (your skeleton), `check_project.py` (the acceptance checker) |
| **Graded by** | `python3 check_project.py mixed.trace gaming.trace starve.trace` must print `RESULT: ALL PASS`; then the report and a 15-minute review against the [rubric](RUBRIC.md) |
| **Verified on** | WSL2 Ubuntu 24.04, kernel 6.6.87, Python 3.12.3, 2026-11-30. The checker is deterministic arithmetic on the trace files; it uses no clocks. |

## 1. What you are building

Lecture L06 defines MLFQ by five rules. Here they are in the exact form the checker enforces:

| Rule | Statement |
| --- | --- |
| R1 Priority | The ready task in the lowest-numbered non-empty queue runs |
| R2 Round robin | Tasks in the same queue take turns; the slice is `quantum[level]` |
| R3 Arrival | A new task starts at level 0 |
| R4 Allotment | A task's CPU time is added up over **all** its slices since the last boost. With allotments `[4, 8, None]` it is at level 0 for its first 4 ticks, at level 1 for the next 8, and at level 2 afterwards. Giving up the CPU early (I/O) does not reset the total |
| R5 Boost | At ticks `S, 2S, 3S, ...` every task (running, ready or blocked) returns to level 0 with total 0 |

A task that wakes from I/O re-enters the **back** of the queue of its current level. The parameters are in `workloads.py` (`PARAMS`: 3 levels, slices 2, 4, 8, allotments 4, 8, boost every 40 ticks).

You write one class, `MLFQ`, with the same five policy methods as in Lab 4 (`enqueue`, `pick`, `quantum`, `wants_preempt`, `on_run`). The engine, the workloads and the trace writer are provided. Copy `files/` into a work folder together with your Lab 4 `lab4_student.py` (you need your own `RoundRobin` and `STCF` for the comparison) and start from `mlfq_starter.py`.

## 2. The three workloads

All are in `workloads.py`; read them before coding.

| Workload | Jobs | What it tests |
| --- | --- | --- |
| `mixed` | An interactive job I (1 tick of CPU, 3 ticks of I/O, repeated, 11 CPU ticks in total) and two CPU-bound jobs C1 and C2 (60 ticks each), all arriving at 0 | MLFQ should give I good response and turnaround while the CPU-bound jobs share the rest |
| `gaming` | An adversary G that computes 1 tick of its 2-tick slice, then does 1 tick of I/O, 50 times, and two honest CPU-bound jobs | R4: G must be demoted although it never uses a whole slice |
| `starve` | A long job L (40 ticks) and, from tick 10, a new 1-tick job **every tick** for 100 ticks | R5: without the boost L waits for the whole stream; with it, L runs every boost period |

## 3. Deliverables

1. `mlfq.py`: your policy (the filled-in `mlfq_starter.py`), runnable with `python3 mlfq.py WORKLOAD [BOOST]`.
2. Three trace files `mixed.trace`, `gaming.trace`, `starve.trace` produced by it with the default `PARAMS`.
3. `experiments.py` or equivalent: reproduces every number in the report with one command.
4. `REPORT.md`, at most about 1,500 words, containing:
   - **Table 1**: average turnaround and average response time of MLFQ, RR (state your quantum) and STCF on `mixed`, plus per-job values for I.
   - **Experiment 2 (gaming)**: `gaming` with R4 (total allotment) and with a deliberately gameable variant ("a task that gives up the CPU before its slice ends keeps its level"); completion times of G, C1 and C2 for both, and your explanation of the difference.
   - **Experiment 3 (starvation)**: `starve` with boost 40 and with boost 0 (switched off): the longest time L spends ready without running, in both cases, read from your trace.
   - **Experiment 4 (boost period)**: for S in {10, 20, 40, 80, 160}: I's turnaround in `mixed` and L's longest wait in `starve`. State what S trades off.
   - **Discussion**: which policy you would choose for (a) a desktop, (b) a batch cluster, with the metric that decides it; and one thing your simulation cannot show (for example context-switch cost, which the engine sets to zero).
5. Your answers to the reviewer questions in Section 6, ready for the 15-minute review.

## 4. Milestones

| # | Milestone | Hours | Done when |
| --- | --- | --- | --- |
| M1 | Read the engine and `workloads.py`; run your Lab 4 RR and STCF on the three workloads; record the baseline numbers for Table 1 | 2 | You can predict by hand the first 10 ticks of RR q=2 on `mixed` |
| M2 | MLFQ core: queues, R1 to R4 without the boost, trace writer working | 5 | `check_project.py mixed.trace` fails **only** the boost-related checks (and you can say why) |
| M3 | Boost (R5), including blocked and running tasks | 3 | All three traces pass the checker |
| M4 | The gameable variant behind a switch, and Experiment 2 | 3 | The checker **fails** the gameable trace on the priority or level check, and you can explain which line |
| M5 | Experiments 3 and 4 (a small script looping over boost values) | 2 | Every number in the report is printed by one command |
| M6 | Report, review preparation | 3 | A classmate can follow Table 1 without asking you anything |
| | **Total** | **18** | |

## 5. Acceptance criteria (checked by script)

`python3 check_project.py mixed.trace gaming.trace starve.trace` prints, for each trace file, nine lines. A trace passes when all nine are `[PASS]`:

1. the file parses (header with `workload`, `levels`, `quantum`, `allotment`, `boost`; rows `start,end,job,level`);
2. segments are well formed, in order and non-overlapping;
3. every job gets exactly its CPU time, and every job finishes;
4. no job runs before it arrives, after it finishes, or during its I/O (the checker replays each job's bursts from the workload);
5. the CPU is never idle while a job is ready;
6. the running job is always at the highest ready level (R1), where each ready job's level is computed from its CPU total since the last boost;
7. each segment's reported level equals the level implied by the allotments (R4) and resets at the boosts (R5): this is the check a gameable policy fails;
8. a boost period is declared (`boost > 0`);
9. no ready job waits longer than **S + q0 · (largest number of ready jobs during the wait)**: no starvation beyond the boost period plus one lap of the top queue.

The checker verifies *validity*, not optimality: any schedule that obeys the rules passes (for example, the order in which same-level tasks take turns is yours to choose, as long as you pick one consistently and document it).

**How the checker was tested.** On the reference machine, with an instructor reference implementation (not shipped, since writing it is the project) and deliberately broken variants:

| Trace | Result |
| --- | --- |
| Reference MLFQ on `mixed`, `gaming`, `starve` (boost 40) | 9 of 9 pass on each; `RESULT: ALL PASS` |
| Gameable variant on `gaming` (a task is demoted only after using a whole slice) | Fails check 6 (priority: "tick 11: G (level 1) ran while C2 was ready at level 0") and check 7 (level mismatch at tick 6) |
| Reference with the boost switched off, on `starve`, header `boost=0` | Fails checks 8 and 9 ("boost=0: nothing returns jobs to the top queue") |
| Same trace but header edited to say `boost=40` (a policy that claims a boost it does not perform) | Fails check 7 ("tick 110: L ran at level 1 but after 0 ticks since the last boost ... level 0") and check 9 ("L has been ready but not running for 45 ticks (bound ... = 44)") |
| `mlfq_starter.py` unchanged | `NotImplementedError`, no trace file written; the checker reports a parse failure |

For comparison, in the reference run on `starve`, L's longest wait while ready is 100 ticks with the boost switched off (it first runs again at tick 110, when the stream ends) and 37 ticks with a boost every 40 ticks.

## 6. Failure modes a reviewer will probe

Expect these questions in the review; each corresponds to a way a policy can be wrong while still printing plausible numbers.

| Probe | What a wrong answer looks like | Where it shows |
| --- | --- | --- |
| "Show me how a task blocked in I/O at the boost tick is handled." | The boost only moves *queued* tasks; the blocked task wakes at its old level | Check 7 on `mixed` or `starve` |
| "What happens to the running task at a boost, and to its slice?" | The running task keeps its low level until its next enqueue | Check 7 (level), or a stalled job |
| "A task wakes from I/O: where in the queue, and at what level?" | Back to level 0 (a hidden "interactive bonus" that makes gaming trivial), or to the front | `gaming` completion times; level check |
| "Why does your gaming experiment show G winning under the gameable rule?" | Cannot connect the rule to the trace | Experiment 2 |
| "What do your response times measure, and from when?" | Response measured from tick 0 instead of from arrival | Table 1; the engine does this for you: do not change it |
| "Your CPU-bound jobs: why does C2's response differ from C1's?" | Cannot explain from the round-robin order | Table 1 |
| "Which of your numbers would change if a context switch cost 1 tick?" | "None" | Discussion |
| "Change the quantum of queue 0 to 1: which check could fail, and why?" | No idea what the checker verifies | Checks 6, 7, 9 |
| "Why does STCF win on average turnaround, and why would you still not ship it?" | Only "it is optimal" with no mention of knowing the future or starvation | Discussion |

## 7. Hints

- The level of a task is a **function of one number**: its CPU ticks since the last boost. Compute it on demand instead of storing it; it cannot get out of sync.
- `on_run(task, now)` is called after every tick the task ran: add one to its total there, and record `(now, name, level)` using the level it **ran at**, before adding.
- `wants_preempt` is asked each tick while a task runs: that is the place to do the boost when `now` is a multiple of `S`, to demote a task whose allotment just ran out, and to let a higher queue preempt a lower one.
- Do the boost at most once per tick, whichever of `pick` or `wants_preempt` gets there first.
- A task preempted by a higher-priority arrival goes to the back of its own queue (state this choice in the report; the checker allows either).

## Reference solution

A reference policy is in [`reference_solution/mlfq_reference.py`](reference_solution/mlfq_reference.py). Open it only after your own `mlfq.py` passes `check_project.py`, or after a real attempt; comparing designs is part of the learning. It passes all nine checks on the three workloads (rerun by the course coordinator on 2026-11-30).
