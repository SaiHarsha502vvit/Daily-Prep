> **Navigation**: [← B3-OS syllabus](../README.md) · Week 14

# B3-OS Final Exam — Operating Systems and System Software

| | |
| --- | --- |
| **Time** | 120 minutes, closed book. A non-programmable calculator is allowed. |
| **Points** | 100. Pass: 50. Grade bands (suggested): 50–59 sufficient, 60–74 satisfactory, 75–89 good, 90–100 very good. |
| **Coverage** | One question per learning outcome of the [syllabus](../README.md) (outcome numbers in brackets). |
| **How to use it for self-study** | Sit it in one go, on paper, after Lab 7 and the project. Mark yourself with the grading criteria under each question — they are written so that two markers would give the same score. Every computed model answer was checked by running code (WSL2 Ubuntu 24.04, Python 3.12.3). |

---

## Question 1 — The system-call boundary [outcome 1] (8 points)

(a) A program in user mode wants to read a file. Describe, in order, what the program, the CPU and the kernel do from the moment the program asks until it has the data. Say why the program cannot jump to the kernel's `read` code directly. (5)

(b) On a machine where a system call costs about 265 ns more than a function call that stays in user space, estimate the boundary overhead of reading 1 GB one byte per `read` call, and with 64 KiB per call. (3)

<details><summary>Model answer and grading</summary>

(a) The program (usually through the C library) places the system-call number and arguments in registers and executes the **trap instruction**. The CPU switches to **kernel mode**, saves the user registers needed to resume, and jumps to the handler address the kernel installed in the **trap table at boot**. The kernel validates the arguments (is the descriptor open? is the buffer in the caller's address space?), performs the read (from the page cache, or after starting device I/O and blocking the process), copies data into the user buffer, and executes **return-from-trap**, which restores user state and user mode and resumes the program after the trap with the result in a register. The program cannot jump into kernel code because kernel memory is not accessible in user mode, and the only entry points are the ones the kernel registered; this is what keeps the kernel in control.

(b) Byte at a time: 10⁹ calls × 265 ns ≈ **265 s**. 64 KiB at a time: 10⁹ / 65,536 ≈ 15,259 calls × 265 ns ≈ **4 ms**.

**Grading.** (a) 1 point each: trap instruction with number/arguments in registers; mode switch and state save; jump to a kernel-chosen handler (trap table); argument check and the work; return-from-trap. Lose the "why not jump" point if the trap table / no kernel-chosen entry is missing. (b) 1.5 each; accept any value within a factor of 1.5.

</details>

## Question 2 — Processes [outcome 2] (10 points)

(a) How many processes exist at the end (including the original) of `fork(); if (fork() == 0) { fork(); }`? Draw the process tree. (3)

(b) A shell runs `grep error app.log | sort | uniq -c`. List the pipe ends each of the four processes (shell, `grep`, `sort`, `uniq`) must close, and explain what happens if the shell forgets to close the write end of the second pipe. (5)

(c) A batch job "exited with code 137". What happened? (2)

<details><summary>Model answer and grading</summary>

(a) After the first `fork` there are 2 processes. Each runs the second `fork` (4 processes); in each pair the child (return value 0) forks once more: 4 + 2 = **6**. Tree: P → C1 (first fork); P → C2 and C1 → C3 (second fork); C2 → C4 and C3 → C5 (third fork).

(b) With pipe P1 between `grep` and `sort`, and P2 between `sort` and `uniq`: `grep` keeps P1-write as fd 1 and closes P1-read, P2-read, P2-write. `sort` keeps P1-read (fd 0) and P2-write (fd 1), closes P1-write and P2-read. `uniq` keeps P2-read (fd 0), closes P1-read, P1-write, P2-write. The shell closes all four ends. If the shell keeps P2's write end open, `uniq` never sees end-of-file after `sort` finishes, so it waits forever, and the shell, waiting for `uniq`, hangs too. (`sort` cannot even start writing output until it has read all of its input, which it does once `grep` exits and P1's write ends are closed.)

(c) 137 = 128 + 9: the job was **killed by SIGKILL**, most often by the kernel's out-of-memory killer (for example at a container's memory limit) or by a timeout that escalated to SIGKILL. It had no chance to log anything.

**Grading.** (a) 2 for 6, 1 for a correct tree. (b) 3 for the close lists (−1 per error, minimum 0), 2 for the hang with the end-of-file reason. (c) 1 for SIGKILL from 128 + 9, 1 for naming a likely sender.

</details>

## Question 3 — Races [outcome 3] (10 points)

A bank account starts with `balance = 150`. Two threads each run, without a lock:

```text
if balance >= 100:            # step 0: read balance and compare
    tmp = balance             # step 1: read balance again
    tmp = tmp - 100           # step 2
    balance = tmp             # step 3: write
```

Treat each line as one atomic step, and the `if` as succeeding or failing on the value read in step 0.

(a) List every possible pair (number of withdrawals paid out, final balance). For each, give one interleaving. (6)

(b) Which outcomes are bugs, and which property of the critical section does the code violate? (2)

(c) Fix it with a lock. Where exactly must `acquire` and `release` go, and why is protecting only steps 1–3 not enough? (2)

<details><summary>Model answer and grading</summary>

(a) Enumerating all 70 interleavings gives exactly three outcomes:

- **1 withdrawal, balance 50** (2 interleavings): one thread runs all four steps before the other starts; the second reads 50 in step 0 and the `if` fails. Example: A0 A1 A2 A3 B0 B1 B2 B3.
- **2 withdrawals, balance −50** (8 interleavings): both pass the check on 150, but B reads `balance` in step 1 *after* A has written 50, so B writes −50. Example: A0 A1 A2 B0 A3 B1 B2 B3.
- **2 withdrawals, balance 50** (60 interleavings): both pass the check, and both read 150 in step 1 before either writes; both write 50 — two payouts, one deduction. Example: A0 A1 A2 B0 B1 A3 B2 B3.

(b) Both two-withdrawal outcomes are bugs: an **overdraft** (−50) and a **lost update** (200 paid out, only 100 deducted). The code violates **mutual exclusion** on the shared balance: the check-then-act sequence is a critical section that two threads can be inside at once.

(c) `acquire` before step 0 and `release` after step 3 (also on the path where the check fails). Protecting only steps 1–3 still lets both threads pass the check on 150 before either withdraws, so the overdraft remains possible: the **check and the act must be one critical section**.

**Grading.** (a) 2 points per outcome with a valid interleaving (1 without an interleaving). (b) 1 for naming both bugs, 1 for mutual exclusion. (c) 1 for lock placement including the failed-check path, 1 for the check-then-act reason.

</details>

## Question 4 — Locks and their cost [outcome 4] (8 points)

(a) A lock protects a critical section that is held for about 50 ns on a 16-core machine; another protects one that writes to a log file and is held for up to 3 ms. For each, choose spinning, blocking, or spinning briefly then blocking, and justify with numbers, assuming sleeping and waking costs about 5 µs. (4)

(b) Four processes each add 1 to a shared counter 200,000 times. Taking the lock for every addition took 2.08 s; taking it once per 1,000 additions took 0.03 s, with the same correct result. Explain the difference and name what the faster version gives up. (4)

<details><summary>Model answer and grading</summary>

(a) **50 ns**: spin. The expected wait is about 1% of the 5 µs cost of sleeping, and the holder is running on another core. **3 ms**: block. Spinning for 3 ms burns 3 ms of CPU — 600 times the sleep cost — and the holder may be descheduled; better still, move the file write out of the critical section. Spinning briefly then blocking is the right *general* choice when the wait is usually short but sometimes long, which is what library mutexes do.

(b) The cost is in the **number of lock acquisitions** (800,000 against 800), each of which crosses into an OS-backed semaphore and contends with three other processes; the work inside the critical section is trivial. Counting privately and adding the subtotal under the lock cuts acquisitions by 1,000×. It gives up **freshness**: while the processes run, the shared counter can be behind by up to 1,000 per process, so anyone reading it mid-run sees a stale value.

**Grading.** (a) 2 per case: correct choice (1) and numeric reason (1). (b) 2 for "fewer acquisitions / contention", 2 for staleness.

</details>

## Question 5 — Waiting, semaphores and deadlock [outcome 5] (12 points)

(a) A bounded buffer uses one mutex and one condition variable `not_empty`. A consumer does: `lock; if buffer is empty: wait(not_empty); take an item; unlock`. With two consumers and one producer, show how a consumer can try to take from an empty buffer, and give the fix. (5)

(b) Threads T1, T2 and T3 use locks A, B and C. T1 holds A and waits for B; T2 holds B and waits for C; T3 holds C and waits for A. Name the four conditions for deadlock and show each holds here. Draw the wait-for graph. (4)

(c) Give a rule that makes this deadlock impossible, and prove in two sentences why it works. (3)

<details><summary>Model answer and grading</summary>

(a) Consumer C1 finds the buffer empty and waits (releasing the lock). The producer adds one item and signals; C1 is woken but must re-acquire the lock first. Before it does, consumer C2 acquires the lock, sees one item and takes it. Then C1 runs: because it used `if`, it does not re-check and tries to take from the now **empty** buffer. Fix: **`while buffer is empty: wait(not_empty)`** — after waking, re-check the condition, because being signalled only means "the condition was true at some point", not "it is true now" (and wake-ups can also be spurious).

(b) **Mutual exclusion**: each lock is held by one thread at a time. **Hold and wait**: each thread holds one lock while waiting for another. **No preemption**: locks cannot be taken away from their holders. **Circular wait**: T1 → T2 → T3 → T1 in the wait-for graph (T1 waits for B held by T2; T2 waits for C held by T3; T3 waits for A held by T1).

(c) **Acquire locks in one global order**, for example A before B before C. Then a thread holding a lock only waits for a lock that is higher in the order; following waits from thread to thread climbs strictly up the order and can never return to its start, so no cycle — and without circular wait there is no deadlock. (Here T3, which needs C and A, must take A first.)

**Grading.** (a) 3 for a valid interleaving showing the empty take, 2 for `while` with the reason. (b) 2 for the four conditions, 2 for showing them here with the cycle. (c) 1 for the rule, 2 for the no-cycle proof.

</details>

## Question 6 — Scheduling [outcome 6] (12 points)

Four jobs arrive: A at time 0 needing 8 units of CPU, B at 1 needing 4, C at 2 needing 2, D at 3 needing 1. No I/O.

(a) For FIFO, SJF (non-preemptive), STCF and round robin with quantum 2, give each job's completion time, the average turnaround time and the average response time. For round robin, jobs that arrive during a quantum join the queue before the preempted job is put back. (8)

(b) Which policy is best for average turnaround here, and which for response time? Why can't a real scheduler simply run STCF? (2)

(c) An MLFQ scheduler lowers a job's priority once it has used its time allotment at a level. A job sleeps for a moment just before its allotment runs out, every time. What does it gain, and which MLFQ rule prevents it? (2)

<details><summary>Model answer and grading</summary>

(a) Computed with a simulator:

| Policy | Completion A, B, C, D | Turnaround A, B, C, D | Avg turnaround | Response A, B, C, D | Avg response |
| --- | --- | --- | --- | --- | --- |
| FIFO | 8, 12, 14, 15 | 8, 11, 12, 12 | **10.75** | 0, 7, 10, 11 | **7.00** |
| SJF | 8, 15, 11, 9 | 8, 14, 9, 6 | **9.25** | 0, 10, 7, 5 | **5.50** |
| STCF | 15, 8, 4, 5 | 15, 7, 2, 2 | **6.50** | 0, 0, 0, 1 | **0.25** |
| RR q=2 | 15, 11, 6, 9 | 15, 10, 4, 6 | **8.75** | 0, 1, 2, 5 | **2.00** |

(SJF: A runs 0–8 because nothing else has arrived at 0; then D, C, B by length. STCF: B preempts A at 1; C preempts B at 2; D waits for C (tie on remaining time, C arrived first) and runs 4–5; then B, then A.)

(b) **STCF** is best on both averages here (6.50 and 0.25). A real scheduler cannot run STCF because it needs to know each job's remaining run time in advance, which it does not; MLFQ approximates it by observing behaviour.

(c) By giving up the CPU just before its allotment is used, the job **never loses priority** and keeps preempting CPU-bound jobs — gaming the scheduler. The rule that prevents it is **accounting for total CPU time used at a level** (not per scheduling burst): once the job has used its allotment in total, it moves down regardless of how often it yielded. (A periodic priority boost addresses starvation, not gaming.)

**Grading.** (a) 2 per policy: completion/turnaround correct (1), response correct (1); allow one arithmetic slip per policy for partial credit. (b) 1 for STCF, 1 for "needs future knowledge". (c) 1 for the gain, 1 for total-allotment accounting.

</details>

## Question 7 — Virtual memory [outcome 7] (12 points)

A 32-bit system uses 4 KiB pages and a two-level page table: 10 bits of directory index, 10 bits of table index, 12 bits of offset. The directory has entry `0x001` present, pointing to table T1; entry `0x002` not present. T1 has entry `0x003` present with frame number `0x5A`, and entry `0x004` not present.

(a) Translate the virtual addresses `0x00403ABC`, `0x00404010` and `0x00800123`, or say exactly where translation stops. (5)

(b) How large is a flat, single-level page table for this system with 4-byte entries, per process? How much memory does the two-level scheme need for a process that uses only 4 MiB at the bottom and 4 MiB at the top of its address space? (3)

(c) The TLB lookup takes 1 ns, a memory access 100 ns, and a TLB miss needs the two page-table accesses. Compute the effective access time for hit rates of 99% and 90%. (2)

(d) A process forks; the child writes to 1,000 pages it inherited. How many pages are physically copied, and when? (2)

<details><summary>Model answer and grading</summary>

(a) `0x00403ABC` → directory `0x001`, table `0x003`, offset `0xABC` → frame `0x5A` → physical **`0x0005AABC`**. `0x00404010` → directory `0x001`, table `0x004` → **page fault: page not present** (in T1). `0x00800123` → directory `0x002` → **page fault: directory entry not present** (no table at all).

(b) Flat: 2²⁰ entries × 4 bytes = **4 MiB per process**. Two-level: one directory (1,024 entries × 4 B = 4 KiB) plus one page table for each 4 MiB region in use (each 4 KiB): 4 + 4 + 4 = **12 KiB**.

(c) Hit: 1 + 100 = 101 ns. Miss: 1 + 2 × 100 (walk) + 100 (data) = 301 ns. At 99%: 0.99 × 101 + 0.01 × 301 = **103 ns**. At 90%: 0.9 × 101 + 0.1 × 301 = **121 ns**.

(d) **1,000 pages**, each copied **at the child's first write** to it (a copy-on-write page fault); pages that neither process writes stay shared, so a fork itself copies no data pages.

**Grading.** (a) 2 + 1.5 + 1.5. (b) 1.5 each. (c) 1 each. (d) 1 for the number, 1 for "on first write via a fault".

</details>

## Question 8 — Files and durability [outcome 8] (10 points)

(a) A process opens a file, reads 100 bytes, then forks. The child reads 100 more bytes. Where does the parent's next read start, and which kernel object explains it? (3)

(b) A program saves its configuration by opening `config.json` with truncation and writing the new contents. The machine loses power halfway through. What can the file contain afterwards? Give the safe procedure, and say what each step protects against. (5)

(c) Why does deleting a 40 GB log file sometimes free no disk space, and how do you free it without a restart? (2)

<details><summary>Model answer and grading</summary>

(a) At **byte 200**. After `fork`, parent and child descriptors refer to the **same open file description**, which holds the file offset; the child's read moved the shared offset from 100 to 200. (Two separate `open` calls would create two open file descriptions with independent offsets.)

(b) The file may be empty, partly written, or contain a mix: truncation happened first and the new contents were not all on disk, so neither the old nor the new configuration survives. Safe procedure: (1) write the new contents to a **temporary file in the same directory**; (2) **`fsync` the temporary file**, so its data is on stable storage; (3) **`rename` it over `config.json`**, which replaces the name atomically, so a reader or a crash sees either the old or the new file, never a mix; (4) **`fsync` the directory**, so the rename itself is durable. Without (2) the rename could survive a crash while the data does not (an empty or partial new file); without (4) the old name may come back after the crash.

(c) A process still has the file **open**: deleting removes the name, but the inode and its blocks stay allocated until the last descriptor closes. Find it with `ls -l /proc/*/fd | grep deleted` (or `lsof +L1`) and truncate it through the descriptor, for example `: > /proc/PID/fd/N`, or restart that process.

**Grading.** (a) 1 for 200, 2 for the shared open file description. (b) 1 for the crash outcome, 1 per step with what it protects (4). (c) 1 for the open-descriptor reason, 1 for the fix.

</details>

## Question 9 — Devices and storage [outcome 9] (8 points)

(a) A disk spins at 7,200 RPM, has an average seek time of 4 ms and transfers 200 MB/s. Compute the time for one random 4 KiB read, the resulting reads per second and MB/s, and the time to read 100 MB sequentially. (4)

(b) Four 2 TB disks form RAID 5. What is the usable capacity, and how many disk failures does it survive? The three data blocks of a stripe are `10110010`, `01101100`, `11100001`. Compute the parity block, then rebuild the second data block after its disk fails. (4)

<details><summary>Model answer and grading</summary>

(a) Average rotational delay = half a revolution = 0.5 × 60 / 7,200 s ≈ 4.17 ms. Transfer of 4 KiB at 200 MB/s ≈ 0.02 ms. Random read ≈ 4 + 4.17 + 0.02 ≈ **8.19 ms**, so about **122 reads per second**, about **0.5 MB/s**. Sequential 100 MB: one seek and rotation (≈ 8.2 ms) plus 100 MB / 200 MB/s = 500 ms ≈ **0.51 s** — about 400 times the throughput of random 4 KiB reads.

(b) Usable capacity = (4 − 1) × 2 TB = **6 TB** (one disk's worth holds parity, spread across the disks); it survives **one** disk failure. Parity = `10110010` XOR `01101100` XOR `11100001` = **`00111111`**. Rebuild block 2 = block 1 XOR block 3 XOR parity = `10110010` XOR `11100001` XOR `00111111` = **`01101100`**, which equals the lost block.

**Grading.** (a) 1 for rotation, 1 for the random-read time, 1 for IOPS and MB/s, 1 for sequential. (b) 1 for capacity, 1 for failures, 1 for parity, 1 for the rebuild.

</details>

## Question 10 — Isolation [outcome 10] (10 points)

(a) Explain how an unprivileged user can start a process that sees itself as PID 1, with uid 0, its own hostname and only a loopback network interface. Name each namespace involved and the order of the steps. (4)

(b) That process creates a file in a directory shared with the host. Who owns the file on the host, and why can the process not read the host's `/etc/shadow`? (2)

(c) A container has `cpu.max = 50000 100000` and runs 4 busy threads on a 4-core host. How long does it run in each 100 ms period, and what is the worst-case extra latency for a request? (2)

(d) Give one reason to run untrusted customer code in a virtual machine rather than a container, even though the container starts in milliseconds. (2)

<details><summary>Model answer and grading</summary>

(a) `fork`; in the child, `unshare` new **user**, **PID**, **mount**, **UTS** and **network** namespaces; write the **uid/gid maps** (deny `setgroups` first) so that uid 0 inside maps to the user's own uid outside — this grants capabilities over the new namespaces; set the hostname (UTS); `fork` again, because the *next* child becomes **PID 1** of the new PID namespace; in it, make mounts private and mount a fresh `/proc` (mount namespace), then `exec` the program. The new network namespace contains only `lo`.

(b) The host sees the file owned by the **mapped uid** (the original user, for example 1000). `/etc/shadow` is owned by host uid 0, which is not mapped into the namespace; the kernel checks the host file against the process's real, mapped identity, which has no right to it.

(c) 4 threads on 4 cores use the 50 ms of quota in **12.5 ms** of wall time, then the whole group is throttled for **87.5 ms**; a request arriving just after the burst can wait up to about **87.5 ms**.

(d) A container shares the **host kernel**, so any kernel vulnerability reachable through a system call the container may make can lead to escape; a VM's boundary is the much smaller virtual-hardware interface (or use a sandboxed runtime or microVM to get a similar boundary with faster start-up).

**Grading.** (a) 1 for the namespaces, 1 for uid mapping, 1 for the second fork and PID 1, 1 for the private `/proc`. (b) 1 each. (c) 1 for 12.5 ms / 87.5 ms, 1 for the latency. (d) 2 for shared-kernel attack surface.

</details>
