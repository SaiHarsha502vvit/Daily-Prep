> **Navigation**: [← B3-OS syllabus](../README.md) · [Project: MLFQ scheduler](PROJECT_MLFQ_Scheduler.md)

# Rubric — MLFQ Scheduler Project

**Verified on** WSL2 Ubuntu 24.04, Python 3.12.3, 2026-11-30 (the numbers quoted come from the reference run of the project).

The project is worth 30% of the course grade. It tests **outcome 6** of the [syllabus](../README.md): *compare scheduling policies (FIFO, round robin, MLFQ, fair schedulers) by the metric each optimises, and simulate them.* Every row below names the part of outcome 6 it measures. Total: 100 points.

**Gate.** If `python3 check_project.py mixed.trace gaming.trace starve.trace` does not print `RESULT: ALL PASS` for traces produced by the submitted `mlfq.py`, the maximum mark is 59 and rows A and B are capped at the partial level, because the evidence the report builds on is not trustworthy. Traces edited by hand, or produced by a different program than the one submitted, score 0 on the project and are reported.

| Row | Points | Measures (outcome 6) | Full credit | Partial | None |
| --- | --- | --- | --- | --- | --- |
| **A. A correct simulation of MLFQ** | 30 | *Simulate* | All three traces pass the checker; the code implements R1 to R5 as written in the project page; boost handles running, queued **and blocked** tasks; the level is derived from the CPU total since the last boost (no state that can drift) | 3 to 6 checks fail on one trace, or the boost mishandles blocked tasks | Not runnable, or traces fail the parse or work-conservation checks |
| **B. Evidence: experiments reproduce from one command** | 15 | *Compare by metric* | `experiments.py` prints every number in the report; the experiments use the provided workloads unchanged; Table 1 contains average turnaround and response for MLFQ, RR and STCF | Some numbers are copied by hand, or one policy is missing | Numbers cannot be reproduced |
| **C. Comparison of policies by the metric each optimises** | 20 | *Compare* | Explains from the schedules (not from the numbers alone) why STCF wins turnaround and loses response, why RR wins response and loses turnaround, and where MLFQ lands; ties each claim to a row of Table 1; says what MLFQ gives up compared with STCF (it does not know job lengths) | Correct claims without the mechanism, or one policy misjudged | Ranks policies without reference to a metric |
| **D. Gaming and starvation** | 15 | *Compare, by what each design prevents* | Experiment 2 shows the gameable variant letting G finish earlier and the cost to C1 and C2, with the trace line where the levels differ; Experiment 3 reports L's longest wait with and without the boost, read from the trace; Experiment 4 states what the boost period trades off, with numbers | One experiment correct, or numbers without the explanation | Neither shown |
| **E. Review (15 minutes, live)** | 15 | *Explain* | Answers the probes in the project page, Section 6, from the code and traces: the blocked task at a boost, the wake-up level, what each checker line verifies, which numbers would change with a non-zero switch cost | Answers about half, or only by reading the code aloud | Cannot explain the submitted code |
| **F. Report clarity and honesty** | 5 | | Under about 1,500 words; tables labelled; says what the simulator cannot show (no switch cost, one CPU, no real I/O device); no claim unsupported by a number from the experiments | Long or vague in places | Claims contradicted by the data |

## Grade bands

| Points | Meaning |
| --- | --- |
| 90 to 100 | Correct, reproducible, and the explanations come from the mechanism; the reviewer's extra questions (for example a changed quantum) are answered by predicting the checker's response |
| 75 to 89 | Correct simulation and honest numbers; explanations partly numerical rather than mechanistic |
| 60 to 74 | The checker passes, but the comparison or the experiments are thin |
| below 60 | The checker does not pass, or the work is not the student's own understanding |

## Marking notes for the reviewer

- **Run the checker yourself** on the submitted traces, then regenerate the traces with `python3 mlfq.py WORKLOAD` and compare. A mismatch is a gate failure.
- **The checker proves validity, not optimality.** Two correct submissions may have different traces if they order same-level tasks differently; both pass. Do not mark a different but valid order as an error.
- **The checker computes levels from CPU totals**, so a per-slice (gameable) demotion rule fails it on `gaming`. If a submission passes anyway, ask to see `workloads.py` and the header of each trace: the default `PARAMS` were probably changed.
- For row C, a student who writes "MLFQ is the best of the three" without naming a metric receives at most half the row: MLFQ is not best at average turnaround on `mixed` (STCF is, 81.0 against about 103 in the reference run) but has the best response times, tied with RR; the point is the trade.
- For row E, the strongest answers *predict* the effect of a change before running it: "with quantum 1 at level 0 the interactive job's response stays 0 but the CPU-bound jobs interleave more finely, so check 9's bound shrinks".
