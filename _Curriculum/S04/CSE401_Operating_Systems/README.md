> **Navigation**: [← Programme](../../PROGRAMME.md) · Term B3 · Previous course page (kept as reference): [reference/previous_week_plan_2026-10.md](reference/previous_week_plan_2026-10.md)

# B3-OS — Operating Systems and System Software

| | |
| --- | --- |
| **Programme ID** | B3-OS (repository folder CSE401) |
| **Modelled on** | TUM IN0009 *Grundlagen: Betriebssysteme und Systemsoftware*, 5 ECTS |
| **Workload** | about 130 hours over 14 weeks (about 9 hours a week: 2 lecture, 3 reading, 4 lab and exercises) |
| **Prerequisites** | B1-PROG (you can write and run Python programs), B1-ARCH (registers, memory, machine instructions), B2-ADS (queues, heaps, hash tables) |
| **Status** | ✅ **Meets the course standard (D016)** as of 2026-11-30: 12 lectures, 7 labs with graders, 6 exercise sheets with solutions, a project with an acceptance checker and rubric, and an exam with grading criteria. Every grader was rerun against its empty starter (fails) and its documented reference solution (passes, also on 2 CPUs). |

## Intended learning outcomes

After this course you can:

1. **Explain** what the kernel does on behalf of a program, measure what crossing into the kernel costs, and read a system-call trace (`strace` output, as in I01).
2. **Derive** the life cycle of a process (`fork`, `exec`, `wait`, exit, signals) and build a small shell that runs pipelines.
3. **Prove** by enumerating interleavings whether a piece of concurrent code can lose updates or let two threads into a critical section, and fix it with the right primitive.
4. **Choose** between spinning and blocking, and between coarse and fine-grained locking, using measured costs.
5. **Design** producer–consumer and other coordination with condition variables and semaphores, and recognise, prevent and detect deadlock.
6. **Compare** scheduling policies (FIFO, round robin, MLFQ, fair schedulers) by the metric each optimises, and simulate them.
7. **Compute** address translation through multi-level page tables, and explain page faults, copy-on-write, swapping and memory pressure.
8. **Trace** a `read` and a `write` through file descriptors, the VFS and the page cache, and reason about durability (`fsync`) and crash consistency.
9. **Describe** how devices, interrupts and storage work, and why I/O dominates latency.
10. **Build** an isolated environment from namespaces and cgroups, and explain how it differs from a virtual machine.

## Lab environment

- **Required:** WSL2 Ubuntu 24.04 (or any Linux), **Python 3.12**, a machine with at least 2 CPU cores. Every lab in this course runs with only these.
- **Optional:** `strace`, to reproduce the system-call traces shown in I01 (linked from L01 and L02). Install it yourself with `sudo apt install strace`; no lab requires it.
- **Optional, for the C versions of the labs:** `sudo apt install build-essential gdb`. TUM's course uses C; the Python versions teach the same mechanisms through the same system calls (`os.fork`, `os.execvp`, `os.pipe`, `mmap`). The C variants will be added once the toolchain is available.

## Weekly plan

Reading: *Operating Systems: Three Easy Pieces* (OSTEP, free at https://pages.cs.wisc.edu/~remzi/OSTEP/, version 1.10, November 2023). Chapter numbers below are as listed on that page.

| Week | Lecture | Existing material it uses | OSTEP reading | Lab / sheet / assessment |
| --- | --- | --- | --- | --- |
| 1 | [L01 The operating system and the system-call boundary](lectures/L01_The_Operating_System_And_The_System_Call_Boundary.md) | [I01](../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md) §3.5 | Ch 2 Introduction, Ch 6 Direct Execution | [Lab 1](labs/LAB1_A_Mini_Shell.md) Steps 1–3, [Sheet 1](exercises/SHEET1_The_OS_And_Processes.md) |
| 2 | [L02 Processes: `fork`, `exec`, `wait`, signals and pipes](lectures/L02_Processes_Fork_Exec_Wait_And_Signals.md) | [I01](../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md) Part 3 | Ch 4 Processes, Ch 5 Process API | [Lab 1](labs/LAB1_A_Mini_Shell.md) (mini shell), [Sheet 1](exercises/SHEET1_The_OS_And_Processes.md) |
| 3 | [L03 Threads: what is shared and what is not](lectures/L03_Threads_What_Is_Shared.md) | [13/19 Concurrency models](../../../13_Developer_Essentials/19_Concurrency_Models_Coroutines.md) | Ch 26 Concurrency and Threads, Ch 27 Thread API | [Sheet 2](exercises/SHEET2_Threads_And_Locks.md) |
| 4 | [L04 Mutual exclusion and locks](lectures/L04_Mutual_Exclusion_And_Locks.md) | — | Ch 28 Locks, Ch 29 Locked Data Structures | [Lab 2](labs/LAB2_Races_And_Locks.md), [Sheet 2](exercises/SHEET2_Threads_And_Locks.md) |
| 5 | [L05 Condition variables, semaphores and deadlock](lectures/L05_Condition_Variables_Semaphores_And_Deadlock.md) | — | Ch 30 Condition Variables, Ch 31 Semaphores, Ch 32 Concurrency Bugs | [Lab 3](labs/LAB3_Producer_Consumer_And_Deadlock.md), [Sheet 3](exercises/SHEET3_Synchronisation_And_Scheduling.md) Part A |
| 6 | [L06 CPU scheduling](lectures/L06_CPU_Scheduling.md) | — (the repository's single home for scheduling) | Ch 7 CPU Scheduling, Ch 8 Multi-level Feedback, Ch 9 Lottery Scheduling, Ch 10 Multi-CPU Scheduling | [Lab 4](labs/LAB4_Scheduler_Simulator.md), [Sheet 3](exercises/SHEET3_Synchronisation_And_Scheduling.md) Part B |
| 7 | [L07 Address spaces, paging and the TLB](lectures/L07_Address_Spaces_Paging_And_The_TLB.md) | — (the repository's single home for virtual memory) | Ch 13 Address Spaces, Ch 15 Address Translation, Ch 18 Introduction to Paging, Ch 19 Translation Lookaside Buffers, Ch 20 Advanced Page Tables | [Lab 5](labs/LAB5_Page_Tables_And_Page_Faults.md), [Sheet 4](exercises/SHEET4_Virtual_Memory.md) |
| 8 | [L08 Page faults, copy-on-write and memory pressure](lectures/L08_Page_Faults_Copy_On_Write_And_Memory_Pressure.md) | — | Ch 21 Swapping: Mechanisms, Ch 22 Swapping: Policies, Ch 23 Complete VM Systems | [Lab 5](labs/LAB5_Page_Tables_And_Page_Faults.md) (measured part), [Sheet 4](exercises/SHEET4_Virtual_Memory.md) |
| 9 | [L09 Files, descriptors, the VFS and the page cache](lectures/L09_Files_Descriptors_The_VFS_And_The_Page_Cache.md) | [I02](../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md) | Ch 39 Files and Directories | [Lab 6](labs/LAB6_Files_Durability_And_Storage.md), [Sheet 5](exercises/SHEET5_Files_Storage_And_IO.md) |
| 10 | [L10 File-system implementation and crash consistency](lectures/L10_File_System_Implementation_And_Crash_Consistency.md) | [I02](../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md) Part 7 | Ch 40 File System Implementation, Ch 42 FSCK and Journaling | [Lab 6](labs/LAB6_Files_Durability_And_Storage.md), [Sheet 5](exercises/SHEET5_Files_Storage_And_IO.md) |
| 11 | [L11 I/O devices, interrupts and storage](lectures/L11_IO_Devices_Interrupts_And_Storage.md) | — | Ch 36 I/O Devices, Ch 37 Hard Disk Drives, Ch 38 RAID | [Lab 6](labs/LAB6_Files_Durability_And_Storage.md) (RAID part), [Sheet 5](exercises/SHEET5_Files_Storage_And_IO.md) |
| 12 | [L12 Isolation: virtual machines and containers](lectures/L12_Isolation_Virtual_Machines_And_Containers.md) | [16 Linux administration](../../../22_DevOps/16_Linux_Administration.md) | Appendix "Virtual Machines" | [Lab 7](labs/LAB7_A_Container_By_Hand.md), [Sheet 6](exercises/SHEET6_Isolation.md) |
| 13 | Project work | — | — | [Project: an MLFQ scheduler](project/PROJECT_MLFQ_Scheduler.md), [rubric](project/RUBRIC.md) |
| 14 | Review and exam | — | — | [Final exam](exam/EXAM.md) |

Chapter numbers and titles are as listed on the OSTEP page (checked 2026-11-29).

## Course files

Exact paths for every artifact (lectures `lectures/L01_…`–`L12_…`; labs `labs/LAB1_…`–`LAB7_…` each with a `labs/labN/` folder holding its scripts, starter `labN_student.py` and grader `check_labN.py`; sheets `exercises/SHEET1_…`–`SHEET6_…`; `project/`; `exam/EXAM.md`). Sheets cover: 1 = L01–L02, 2 = L03–L04, 3 = L05–L06, 4 = L07–L08, 5 = L09–L11, 6 = L12. Authoring rules: [course_authoring_guide.md](../../TEMPLATES/course_authoring_guide.md).

## Assessment

| Part | Weight | How it is checked |
| --- | --- | --- |
| Labs 1–7 | 30% | Each lab has a check command; a lab counts when its checker prints `ALL PASS` and you can explain the result |
| Project | 30% | A scheduler simulator with an MLFQ policy, a trace of a given workload and a short report, graded with the course rubric |
| Exam | 40% | 120 minutes, written, closed book; questions in the style of the exercise sheets, with grading criteria |

## Reading list (verified)

| Source | Chapters |
| --- | --- |
| *Operating Systems: Three Easy Pieces*, Arpaci-Dusseau and Arpaci-Dusseau, v1.10 (FREE) | As in the weekly plan |
| *The Linux Programming Interface*, Kerrisk (PAID) | Ch 24 Process Creation, Ch 27 Program Execution, Ch 49 Memory Mappings, Ch 14 File Systems (as recorded in [BOOKS.md](../../../22_DevOps/BOOKS.md)) |

## Files this course uses

Every file below is assigned to B3-OS in `00_CURRICULUM/audit/file_roles.csv`.

| File | Used in |
| --- | --- |
| `22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md` | L01, L02, Lab 1 |
| `22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md` | L09, L10, Lab 6 |
| `22_DevOps/16_Linux_Administration.md` | L12, Lab 7 |
| `13_Developer_Essentials/19_Concurrency_Models_Coroutines.md` | L03 |
| `13_Developer_Essentials/02_Linux_CLI_Shell.md`, `07_Modern_Java/Ch65_OS_Fundamentals.md` | Reference |
| `reference/previous_week_plan_2026-10.md` | Reference (the course page before this rebuild) |

## Lecture review

All 12 lectures pass the repository's lesson gate. Claude completed the L01–L08 review. On 2026-12-12, L09–L12 were checked on Ubuntu 24.04 under WSL2 with Python 3.12.3. The filesystem, storage and namespace demos ran, and the embedded Lab 6 and Lab 7 references passed 13 and seven checks respectively. The temporary CPU scope used 1.00 second of CPU in 2.03 seconds of wall time. The memory scope returned status 137 and `oom_kill 1`. Timings and counters are sample observations. Physical power-loss and RAID hardware behaviour remain outside this verification.
