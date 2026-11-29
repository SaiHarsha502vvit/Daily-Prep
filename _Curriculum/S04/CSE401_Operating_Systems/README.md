> **Navigation**: [← Programme](../../PROGRAMME.md) · Term B3 · Previous course page (kept as reference): [reference/previous_week_plan_2026-10.md](reference/previous_week_plan_2026-10.md)

# B3-OS — Operating Systems and System Software

| | |
| --- | --- |
| **Programme ID** | B3-OS (repository folder CSE401) |
| **Modelled on** | TUM IN0009 *Grundlagen: Betriebssysteme und Systemsoftware*, 5 ECTS |
| **Workload** | about 130 hours over 14 weeks (about 9 hours a week: 2 lecture, 3 reading, 4 lab and exercises) |
| **Prerequisites** | B1-PROG (you can write and run Python programs), B1-ARCH (registers, memory, machine instructions), B2-ADS (queues, heaps, hash tables) |
| **Status** | 🔨 **Pilot rebuild.** Finished to the standard: lecture L04, lab 2, exercise sheet 2. Everything else below is listed with its source and marked *to write* or *reuse*. |

## Intended learning outcomes

After this course you can:

1. **Explain** what the kernel does on behalf of a program, and trace a program's system calls with `strace`.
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
- **Needed from Lab 1:** `strace`. Install it yourself with `sudo apt install strace` (the course never asks you to enter a password into anything else).
- **Optional, for the C versions of the labs:** `sudo apt install build-essential gdb`. TUM's course uses C; the Python versions teach the same mechanisms through the same system calls (`os.fork`, `os.execvp`, `os.pipe`, `mmap`). The C variants will be added once the toolchain is available.

## Weekly plan

Reading: *Operating Systems: Three Easy Pieces* (OSTEP, free at https://pages.cs.wisc.edu/~remzi/OSTEP/, version 1.10, November 2023). Chapter numbers below are as listed on that page.

| Week | Lecture | Existing material it uses | OSTEP reading | Lab / sheet | State |
| --- | --- | --- | --- | --- | --- |
| 1 | L01 The operating system and the system-call boundary | [I01](../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md) (syscalls, vDSO, `strace`) | Ch 2 Introduction, Ch 6 Direct Execution | Sheet 1 (part) | Reuse I01; lecture wrapper to write |
| 2 | L02 Processes: `fork`, `exec`, `wait`, signals, PID 1 | [I01](../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md) | Ch 4 Processes, Ch 5 Process API | Lab 1 (mini shell), Sheet 1 | Reuse I01; lab to write |
| 3 | L03 Threads: what is shared and what is not | [13/19 Concurrency models](../../../13_Developer_Essentials/19_Concurrency_Models_Coroutines.md) | Ch 26 Concurrency and Threads, Ch 27 Thread API | Sheet 2 (part) | To write |
| 4 | **[L04 Mutual exclusion and locks](lectures/L04_Mutual_Exclusion_And_Locks.md)** | — | Ch 28 Locks, Ch 29 Locked Data Structures | **[Lab 2](labs/LAB2_Races_And_Locks.md)**, **[Sheet 2](exercises/SHEET2_Threads_And_Locks.md)** | ✅ Done |
| 5 | L05 Condition variables, semaphores and deadlock | — | Ch 30 Condition Variables, Ch 31 Semaphores, Ch 32 Concurrency Bugs | Lab 3 (producer–consumer, deadlock), Sheet 3 (part) | To write |
| 6 | L06 CPU scheduling | — (new; this lecture is the repository's single home for scheduling, and `22_DevOps` links here) | Ch 7 CPU Scheduling, Ch 8 Multi-level Feedback, Ch 9 Lottery Scheduling, Ch 10 Multi-CPU Scheduling | Lab 4 (scheduler simulator), Sheet 3 | To write |
| 7 | L07 Address spaces, paging and the TLB | — (new; single home for virtual memory, linked from `22_DevOps`) | Ch 13 Address Spaces, Ch 15 Address Translation, Ch 18 Introduction to Paging, Ch 19 Translation Lookaside Buffers, Ch 20 Advanced Page Tables | Lab 5 (page-table walk), Sheet 4 (part) | To write |
| 8 | L08 Page faults, copy-on-write, swapping and memory pressure | — | Ch 21 Swapping: Mechanisms, Ch 22 Swapping: Policies, Ch 23 Complete VM Systems | Lab 5 (part 2), Sheet 4 | To write |
| 9 | L09 Files, descriptors, the VFS and the page cache | [I02](../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md) | Ch 39 Files and Directories | Lab 6 (files, page cache, durability), Sheet 5 (part) | Reuse I02 |
| 10 | L10 File-system implementation and crash consistency | [I02](../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md) Part 7 | Ch 40 File System Implementation, Ch 42 FSCK and Journaling | Sheet 5 (part) | Partly exists |
| 11 | L11 I/O devices, interrupts and storage | — | Ch 36 I/O Devices, Ch 37 Hard Disk Drives, Ch 38 RAID | Sheet 5 | To write |
| 12 | L12 Isolation: virtual machines and containers | [16 Linux administration](../../../22_DevOps/16_Linux_Administration.md) | Appendix "Virtual Machines" | Lab 7 (a container by hand with `unshare`), Sheet 6 | To write |
| 13 | Project work | — | — | Project | To write |
| 14 | Review and exam | — | — | Exam | To write |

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
