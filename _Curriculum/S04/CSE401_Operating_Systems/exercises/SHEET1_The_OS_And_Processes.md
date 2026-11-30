> **Navigation**: [← B3-OS syllabus](../README.md) · Weeks 1–2 · Lectures: [L01](../lectures/L01_The_Operating_System_And_The_System_Call_Boundary.md), [L02](../lectures/L02_Processes_Fork_Exec_Wait_And_Signals.md) · Lab: [Lab 1](../labs/LAB1_A_Mini_Shell.md)

# Exercise Sheet 1 — The Operating System and Processes

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md)) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Answers that depend on counting processes were checked by running the code on the reference machine.

---

## Exercise 1 ★ — Three jobs, three abstractions (outcome 1)

For each physical resource, name the abstraction the operating system offers and one thing the abstraction hides: (a) the CPU, (b) physical memory, (c) a disk.

<details><summary>Solution</summary>

(a) CPU → the **process** (each running program behaves as if it had its own CPU); it hides that one CPU is being switched between many programs by the timer and the scheduler. (b) Memory → the **address space** (a private range of addresses); it hides where the data really sits in physical memory, and that other programs' data is there too. (c) Disk → the **file** (a named sequence of bytes); it hides sectors, blocks, caching and the controller's protocol.

**Grading.** Full: three correct pairs with a sensible "hides". Partial: correct abstractions, weak "hides". None: confuses the abstraction with the device (for example, "the disk abstraction is the disk driver").

</details>

## Exercise 2 ★ — Which way into the kernel? (outcome 1)

Classify each event as a **trap** (system call), an **exception** or an **interrupt**, and say whether it is synchronous with the running program: (a) the program calls `read`; (b) the program divides by zero; (c) a network packet arrives; (d) the program touches a page of memory for the first time; (e) the timer fires; (f) a user-mode program executes a privileged instruction.

<details><summary>Solution</summary>

(a) **Trap**, synchronous — the program asked. (b) **Exception**, synchronous — caused by that instruction. (c) **Interrupt**, asynchronous — a device, unrelated to the current instruction. (d) **Exception** (a page fault), synchronous — and usually not an error: the kernel loads or allocates the page and resumes the instruction (L08). (e) **Interrupt**, asynchronous. (f) **Exception**, synchronous — the hardware refuses and the kernel typically terminates the program.

**Grading.** Full: six correct with synchronous/asynchronous. Partial: four or five correct. None: page fault called an interrupt *and* timer called a trap.

</details>

## Exercise 3 ★★ — Limited direct execution (outcome 1)

Programs run directly on the CPU. (a) What would go wrong if the hardware had no timer interrupt? (b) What would go wrong if a user program could write the trap table? (c) Why not avoid both problems by interpreting every instruction instead?

<details><summary>Solution</summary>

(a) The kernel would regain the CPU only when a program made a system call or faulted; a program in an infinite loop would keep the CPU forever and no other program could run (the cooperative-system failure). (b) The program could point a trap entry at its own code, so the next system call would jump into the program's code **in kernel mode** — full control of the machine. The trap table must be set only in kernel mode, at boot. (c) Interpretation would make every program tens to hundreds of times slower; limited direct execution keeps hardware speed for ordinary instructions and involves the kernel only on traps, exceptions and interrupts.

**Grading.** Full: all three with the mechanism (no regaining control; kernel-mode jump to attacker code; speed). Partial: two of three. None: answers that say "the OS checks every instruction".

</details>

## Exercise 4 ★★ — What the boundary costs (outcome 1)

On the reference machine a real system call cost about 265 ns more than staying in user space (Lab 1, Step 1). A logger writes 10 million messages of 50 bytes each. (a) Estimate the time spent only on crossing into the kernel if it calls `write` once per message. (b) The same if it buffers and calls `write` once per 64 KiB. (c) Name one reason a program might still choose (a).

<details><summary>Solution</summary>

(a) 10⁷ calls × 265 ns ≈ **2.65 s** of pure boundary overhead. (b) Total data is 5 × 10⁸ bytes; 5 × 10⁸ / 65,536 ≈ 7,630 calls × 265 ns ≈ **2 ms**. (c) **Durability and visibility**: with buffering, messages sit in user memory until the buffer is flushed and are lost if the process crashes; a logger that must not lose the last message before a crash (or that other processes must see immediately) writes each message — and pays for it. Many loggers compromise: buffer, but flush on a timer and on errors.

**Grading.** Full: both estimates within a factor of two and a real trade-off for (c). Partial: correct method, arithmetic slip. None: claims buffering changes the amount of data copied.

</details>

## Exercise 5 ★★ — Counting processes (outcome 2)

How many processes exist at the end (counting the original) for: (a) `for i in range(4): os.fork()`; (b) `for i in range(4): if os.fork() == 0: break`; (c) `os.fork(); os.fork(); if os.fork() == 0: os.fork()`?

<details><summary>Solution</summary>

(a) Every process continues the loop, so each iteration doubles the count: 2⁴ = **16**. (b) In each iteration only the *parent* continues; each new child breaks out at once, so the original creates one child per iteration: 1 + 4 = **5**. (c) 4 after the first two forks, 8 after the third; the 4 children of the third fork each fork once more: **12**. (The reference machine printed 5 for (b) and 12 for (c).)

**Grading.** Full: 16, 5, 12 with reasoning. Partial: two of three. None: 4, 4, 3 (counting fork calls instead of processes).

</details>

## Exercise 6 ★★ — Reading exit statuses (outcome 2)

Interpret each result: (a) `waitpid` returns a raw status of `0x0200`; (b) a shell reports `$? = 130` after you press Ctrl-C; (c) a container exits with 143 during a deployment; (d) a program exits with 139.

<details><summary>Solution</summary>

(a) Normal exit with code **2** (the code is in the second byte; `WIFEXITED` true, `WEXITSTATUS` 2). (b) 130 = 128 + 2: killed by **SIGINT**, which is what Ctrl-C sends to the foreground process group. (c) 143 = 128 + 15: killed by **SIGTERM** — the polite stop an orchestrator sends first; a program that handles SIGTERM can shut down cleanly instead. (d) 139 = 128 + 11: killed by **SIGSEGV**, an invalid memory access (L08).

**Grading.** Full: all four including the signal names. Partial: three. None: treats 130, 143 and 139 as ordinary exit codes chosen by the program.

</details>

## Exercise 7 ★★ — Zombies and orphans (outcome 2)

A long-running server forks a worker for each request and never calls `wait`. (a) What accumulates, and what eventually fails? (b) The server crashes. What happens to its zombies and to workers still running? (c) Why does this matter more inside a container?

<details><summary>Solution</summary>

(a) Each finished worker stays a **zombie** (state `Z`) holding a process-table entry and its exit status; eventually the system or the user's process limit is exhausted and new `fork` calls fail. (b) When the parent dies, its children — zombies and live workers — are **re-parented** to PID 1 (or the nearest subreaper), which reaps the zombies, and reaps the live workers when they exit. (c) In a container, PID 1 is often the application itself or a shell script, which may never call `wait` for children it did not start; orphans then become zombies that nobody reaps. The fix is a small init process (or the runtime's init option) as PID 1.

**Grading.** Full: zombies and the limit, re-parenting and reaping, the container PID-1 point. Partial: two of three. None: "zombies use CPU" or "orphans are killed".

</details>

## Exercise 8 ★★★ — Wiring a three-stage pipeline (outcome 2)

A shell runs `a | b | c`. It creates two pipes, P1 (between `a` and `b`) and P2 (between `b` and `c`), and forks three children. (a) For each of the four processes (shell, `a`, `b`, `c`), list which pipe ends it must close and which it keeps, and onto which descriptor each kept end is moved. (b) The shell forgets to close the write end of P2. Which process hangs, and why? (c) Why must the shell fork `c` before waiting for `a`?

<details><summary>Solution</summary>

(a) **`a`**: keeps P1-write as fd 1; closes P1-read, P2-read and P2-write. **`b`**: keeps P1-read as fd 0 and P2-write as fd 1; closes P1-write and P2-read. **`c`**: keeps P2-read as fd 0; closes P1-read, P1-write and P2-write. **Shell**: closes all four ends (it uses none of them); in a careful implementation it closes each end as soon as the last child that needs it has been forked.

(b) **`c`** hangs. When `b` finishes and closes its fd 1, the shell still holds a write end of P2, so `c` never sees end-of-file and waits forever. (`a` and `b` finish normally.) The data is all there; only the end-of-file is missing.

(c) A pipe buffer holds only 64 KiB by default. If `a` produces more than `b` and `c` can buffer before they exist, `a` blocks on a full pipe waiting for a reader that has not been started, and the shell, waiting for `a`, never starts it: a deadlock. All stages must run at the same time.

**Grading.** Full: correct keep/close table, `c` hangs with the end-of-file reason, the buffer argument. Partial: table with one error, or (b) right without the reason. None: says the shell should keep the pipe ends "to be safe".

</details>

## Exercise 9 ★★★ — Why `fork` and `exec` are separate (outcome 2)

Design a single system call `spawn(path, argv, …)` that could replace `fork` + `exec` for the command `cd /tmp && exec sort < in.txt > out.txt 2> err.txt`, run as a child of the shell. List every parameter your call needs. Then explain what this tells you about the design of `fork`/`exec`, and name the POSIX interface that takes your approach.

<details><summary>Solution</summary>

The child must start in `/tmp`, have `in.txt` open on fd 0, `out.txt` (created or truncated) on fd 1 and `err.txt` on fd 2, and run `sort`. So `spawn` needs: the program path and arguments, the environment, **a working directory**, and **a list of file actions** ("open this path with these flags onto descriptor N", "close descriptor M", "duplicate descriptor X onto Y"). Real shells need more still: signal dispositions to reset, process group and terminal control, resource limits, user and group changes. Each new kind of set-up would need a new parameter.

With `fork`/`exec`, the child simply runs ordinary code — `chdir`, `open`, `dup2`, `close`, `setrlimit` — in the gap before `exec`, so any set-up the language can express is possible without changing the system-call interface. The price is that `fork` must create a copy of the parent first (cheap thanks to copy-on-write, but not free for very large processes). POSIX's **`posix_spawn`** takes the single-call approach, with "file actions" and "attributes" objects listing the set-up, and it can be faster for large parents; its set-up options are limited to what the interface lists.

**Grading.** Full: working directory, file actions for all three descriptors, at least one further need, the generality argument and `posix_spawn`. Partial: parameters right, analysis thin. None: a call with only path and argv.

</details>

---

**Self-check before the exam.** You should be able to do Exercises 5, 6 and 8 in under 10 minutes each without looking at the solutions.
