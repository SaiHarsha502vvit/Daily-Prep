> **Navigation**: [← B3-OS syllabus](../README.md) · Week 2 · Previous: [L01](L01_The_Operating_System_And_The_System_Call_Boundary.md) · Next: [L03 Threads](L03_Threads_What_Is_Shared.md) · Lab: [Lab 1](../labs/LAB1_A_Mini_Shell.md) · Exercises: [Sheet 1](../exercises/SHEET1_The_OS_And_Processes.md)

# L02 — Processes: `fork`, `exec`, `wait`, Signals and Pipes

| | |
| --- | --- |
| **Why this matters** | Shells, container runtimes and CI jobs start programs with `fork` and `exec` (or their variants) and `wait`, and reports their ends as numbers such as 137. Section 4 decodes that number and shows a finished process that still has a table entry; section 6 shows one forgotten `close` turning a 10 ms program into one that never ends. |
| **Learning outcomes** | After this lecture you can (1) list what the kernel records about a process and read it from `/proc`; (2) predict how many processes a sequence of `fork` calls creates; (3) explain why process creation is split into `fork` and `exec`, using the shell as the argument; (4) decode what a parent learns from `wait`, including the shell's 128 + N convention; (5) explain zombies and orphans and show one; (6) wire a pipeline with `pipe` and `dup2`, and explain why every unused pipe end must be closed. |
| **Prerequisites** | L01 (system calls, context switches) |
| **Reading** | OSTEP Ch 4 *Processes*, Ch 5 *Process API*; then [I01 Parts 3.1–3.11](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#part-3-the-mechanism-at-kernel-level), which traces each of these system calls with `strace` |
| **Time and route** | 2 hours lecture, 3 hours reading. Core path: sections 1 to 6. Deep dives: signals (section 5) and the I01 links. Practice: four challenges, the self-test, then [Lab 1](../labs/LAB1_A_Mini_Shell.md). |
| **Verified on** | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3. The scripts are in [`../labs/lab1/`](../labs/lab1/). |

This lecture is the *course* view of processes: the model, the rules and the reasoning you need for the exam and for Lab 1. The kernel-level detail — the exact system calls, the dynamic loader, `/proc`, the history of `fork` — is already written, with real traces, in the repository's kernel chapter [I01](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md). Each section below links the part of I01 that goes deeper; read it after the section, not instead of it.

---

## Before you start

Two things from earlier are used all the time.

- **File descriptors.** 0 is standard input, 1 standard output, 2 standard error; `os.write(1, b"hi")` writes to standard output.
- **The shell's `$?`.** It holds the last command's status: `false; echo $?` prints 1.

## The big picture

```mermaid
flowchart LR
    A["A process: program plus kernel record"] --> B["fork: parent and child"]
    B --> C["The gap: dup2, close pipe ends"]
    C --> D["exec: the child runs a new program"]
    D --> E["exit: zombie until the parent waits"]
    D -.-> F["Signals can arrive at any point"]
    C --> G["Pipes join processes"]
```

**How to read this diagram.** Start at the left box and follow the solid arrows from creation to exit (sections 1 to 4). The third box is the gap between `fork` and `exec`, where sections 3 and 6 set up redirection and pipes. The dotted arrow is section 5.

**Three questions lead through the lecture.** What does the kernel keep for a process? Why are creating a process and running a program two calls? How does a parent learn how a child ended?

**The whole lecture in a few sentences.** A process is a program plus the kernel's record of it. `fork` copies it and `exec` replaces the program; the gap between them lets a shell rearrange descriptors for any program. The parent collects the exit status with `wait`, and pipes end cleanly only when every spare end is closed.

---

## 1. A process is a program plus the state of running it

A **program** is a file: instructions and data on disk. A **process** is that program *running*: the program's memory image plus everything the kernel must remember to stop it and resume it later. From L01 you know what that must include — the CPU registers saved at the last switch — and the other jobs of the OS add the rest:

| The kernel records… | Because… | See it in `/proc/PID/` |
| --- | --- | --- |
| A process ID and its parent's ID | To name it, and to know who is told when it ends | `status`: `Pid`, `PPid` |
| Its state (running, waiting, stopped, finished) | The scheduler must know who can run | `status`: `State` |
| Saved registers, program counter, stack pointer | To resume it after a context switch | (kernel-only) |
| Its address space (memory map) | Each process has private memory (L07) | `maps`, `status`: `VmRSS`, `VmSize` |
| Open files | The descriptors it uses for I/O | `fd/` |
| Credentials (user, group) | Permission checks on every operation | `status`: `Uid`, `Gid` |
| Signal handling and pending signals | Asynchronous notification (Section 5) | `status`: `SigIgn`, `SigCgt`, … |
| Accounting: CPU time, context switches | Scheduling and limits | `stat`, `status`: `voluntary_ctxt_switches` |

On Linux this record is the `task_struct`. I01 reads a live process through `/proc` field by field in [§3.4](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#34-a-running-process-seen-through-proc).

The **state** field moves through a small set of values that you will meet in `ps` and `top` for the rest of your career:

```mermaid
stateDiagram-v2
    [*] --> Runnable: fork
    Runnable --> Running: scheduler picks it
    Running --> Runnable: preempted (timer, L01)
    Running --> Sleeping: waits for an event (I/O, lock, timer)
    Sleeping --> Runnable: event happens
    Running --> Stopped: SIGSTOP or Ctrl-Z
    Stopped --> Runnable: SIGCONT
    Running --> Zombie: exit
    Zombie --> [*]: parent calls wait
    Runnable: Runnable (R)
    Running: Running (R)
    Sleeping: Sleeping (S, or D if uninterruptible)
    Stopped: Stopped (T)
    Zombie: Zombie (Z)
```

**How to read this diagram.** A process starts runnable after `fork` and moves to running when the scheduler gives it a CPU; the timer can push it back to runnable at any moment (L01). From running it can go to sleep waiting for something, be stopped by a signal, or exit. The letters in brackets are what `ps` prints in its `STAT` column; `ps` shows both runnable and running as `R`. The thing to notice is the last state: **exiting does not remove a process** — it becomes a zombie until its parent collects its exit status, which Section 4 shows happening.

## 2. Creating processes: `fork`

The classic way to create a process on Unix is for an existing process to call **`fork()`**, and the kernel makes a near-identical copy (`vfork`, `posix_spawn` and `clone` are variants, section 3). Both copies return from the same `fork` call. The visible difference is the return value: the child gets 0, the parent gets the child's process ID. Apart from that and the IDs, everything else — memory contents, open files, the current directory — starts out the same (the memory is not really copied at once; it is shared copy-on-write, which L08 measures).

Because both processes continue from the same point, forks compound. Predict what this prints before you run it:

```python
import os
for i in range(3):
    os.fork()
print(f"pid {os.getpid()}", flush=True)
```

```text
fork-count puzzle printed 8 lines
```

Each `fork` doubles the number of processes that execute the rest of the loop: 1 → 2 → 4 → 8. After *n* forks in a straight line there are 2ⁿ processes, which is exactly how an accidental "fork bomb" exhausts a machine and why systems limit processes per user (I01 [§6.2](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#62-limits-and-fork-bombs)).

## 3. Running a different program: `exec`, and why it is separate

`fork` gives you a second copy of the *same* program. To run a *different* program, the process calls **`execve(path, argv, envp)`**, which replaces its memory image with the new program's and starts it from the beginning. The process ID, the parent and the open files stay the same (except descriptors marked close-on-exec, which the kernel closes). If `exec` fails, for example because the file does not exist, it returns an error and the old program carries on. A successful `exec` never returns, because the code that called it no longer exists. I01 traces what `execve` does inside the kernel and what the dynamic loader does afterwards in [§3.2](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#32-inside-execve-from-a-path-to-a-running-program) and [§3.3](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#33-what-the-dynamic-loader-does--read-straight-off-the-trace).

Why two calls instead of one "create a process running program X"? Derive it from what a shell must do for `sort < in.txt > out.txt`:

1. Create a new process.
2. In that new process — but *before* `sort` starts — open `in.txt` as standard input and `out.txt` as standard output.
3. Start `sort`, which reads descriptor 0 and writes descriptor 1, knowing nothing about files.

Step 2 has to run *in the child*, *after* creation and *before* the new program. The gap between `fork` and `exec` is exactly that place: the child is still running the shell's code, so it can rearrange its own descriptors, change directory, drop privileges or set limits, and then `exec`. A single combined call would need a parameter for every possible piece of set-up. That flexibility is the reason the split survived; its cost (copying a large parent just to throw the copy away) and the alternatives that avoid it (`vfork`, `posix_spawn`, `clone` with flags) are compared in I01 [§3.6](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#36-why-fork-gets-slower-as-your-process-gets-bigger--measured) and [§4.1](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#41-creating-a-process).

```mermaid
sequenceDiagram
    participant Sh as Shell (parent)
    participant K as Kernel
    participant C as Child
    Sh->>K: fork()
    K-->>Sh: returns child PID
    K-->>C: returns 0 (same code, new process)
    C->>K: open in.txt, dup2 onto fd 0
    C->>K: open out.txt, dup2 onto fd 1
    C->>K: execve sort
    Note over C: now running sort, reading fd 0 and writing fd 1
    Sh->>K: waitpid(child PID)
    C->>K: exit(0)
    K-->>Sh: child's exit status
```

**How to read this diagram.** Read it top to bottom. After `fork` there are two processes running the shell's code; the child uses the gap before `execve` to point descriptors 0 and 1 at the files, then becomes `sort`. Meanwhile the parent waits. The thing to notice is the order in the child column: **set-up happens between `fork` and `exec`**, so the program that finally runs needs no knowledge of redirection at all.

## 4. Ending: `exit`, `wait`, zombies and orphans

A process ends by calling `exit(status)` (or by being killed by a signal). Its parent learns how it ended by calling **`wait`** or **`waitpid`**, which stores a raw status word that encodes *either* an exit code *or* the number of the signal that killed it. Decode both cases ([`status.py`](../labs/lab1/status.py)):

```text
child that calls _exit(3): exited with code 3 (raw status 0x0300)
child that gets SIGKILL:   killed by signal 9 (SIGKILL), raw status 0x0009
```

For a normal exit the code sits in the second byte of the raw status (0x03 in 0x0300); for a death by signal the signal number sits in the low bits (9). Never interpret the raw word yourself — use the macros (`WIFEXITED`, `WEXITSTATUS`, `WIFSIGNALED`, `WTERMSIG`; in Python `os.WIFEXITED` and friends). Shells flatten the two cases into one number, `$?`:

```text
shell reports $? = 137
shell reports $? = 3
```

**137 = 128 + 9**: the shell reports "killed by signal N" as 128 + N. That is why a container or CI job that "exited with 137" was almost always killed with SIGKILL (a program can also call `exit(137)` itself) — very often by the kernel's out-of-memory killer (L08) — and 143 means 128 + 15, SIGTERM.

What happens between a child's exit and the parent's `wait`? The kernel has freed the child's memory but must keep its exit status somewhere for the parent to collect. So the child stays in the process table as a **zombie**. Make one on purpose: the child exits at once, and the parent waits half a second before calling `waitpid` ([`zombie.py`](../labs/lab1/zombie.py)):

```text
PID    PPID STAT COMMAND
    582     581 Z+   python3
after waitpid: no such process
```

`STAT` is `Z`: the child has finished but still holds a process-table entry until its parent reaps it. One zombie is harmless; a long-running parent that never calls `wait` accumulates them until the system runs out of process IDs. If the *parent* dies first, the child becomes an **orphan** and is re-parented to an ancestor that reaps it: the nearest "subreaper" if there is one, otherwise PID 1 of its PID namespace. That is why the first process in a container must reap children it did not start, which I01 [§3.7](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#37-exit-wait-zombies-orphans) and [§3.11](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#311-pid-1-the-process-the-kernel-treats-differently) trace in detail.

---

🔬 **Section Challenge — Process life cycle**

**Challenge 1 (Calculation):** How many processes exist at the end of `fork(); fork(); if fork() == 0: fork()` (counting the original), assuming every call succeeds?

<details><summary>Answer</summary>

After the first two forks there are 4 processes. Each of the 4 runs the third `fork`, giving 8; in each pair the child (return value 0) runs one more `fork`, so the 4 children each create one more process: **12** in total. Work it as a tree: 1 → 2 → 4 → 4 parents plus 4 children, and the 4 children each add 1.

</details>

**Challenge 2 (Debug):** A CI job fails with "process exited with code 137" and no error message from the program. What happened, and what do you check first?

<details><summary>Answer</summary>

137 = 128 + 9, so the process was **killed by SIGKILL**, which cannot be caught — the program had no chance to print anything. The most common sender is the kernel's out-of-memory killer, when the job exceeded its memory limit (in a container, the cgroup limit — L08); other senders are a timeout that escalates to SIGKILL or a person or orchestrator killing it. Check the kernel log (`dmesg`) or the cgroup's memory events for an OOM kill, and the job's memory limit, before looking at the code.

</details>

---

## 5. Signals: asynchronous notification

A **signal** is the kernel delivering a small numbered notification to a process: you pressed Ctrl-C (SIGINT), a child exited (SIGCHLD), a timer expired (SIGALRM), someone asked politely to terminate (SIGTERM) or forcefully (SIGKILL), or the process wrote to a pipe nobody reads (SIGPIPE). For each signal a process can take the default action (often: terminate), ignore it, or run a handler — except SIGKILL and SIGSTOP, which cannot be caught or ignored, so the system almost always has a way to stop a process (a process in uninterruptible sleep acts on SIGKILL only when it wakes).

Two facts matter for the lab. First, **signal dispositions survive `exec` when they are "ignore"** (a handler cannot survive, since the code is replaced, so caught signals reset to default). Second, **Python starts with SIGPIPE ignored**:

```text
Python starts with SIGPIPE disposition: 1
```

(1 is `SIG_IGN`.) A program `exec`'d from a Python process therefore inherits "ignore SIGPIPE" unless the child restores the default first. For a pipeline like `yes | head -n 3`, that changes *how* `yes` ends when `head` quits: with the default it is killed silently by SIGPIPE; with SIGPIPE ignored it gets a write error instead and exits complaining. Python's own `subprocess` module restores the default for exactly this reason. How signals are delivered, and why Ctrl-C stops a whole pipeline (process groups and sessions), is in I01 [§3.8](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#38-signals-how-the-kernel-interrupts-a-program) and [§3.9](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#39-process-groups-sessions-and-why-ctrl-c-kills-the-whole-pipeline).

## 6. Pipes and redirection

A **pipe** is a one-way kernel buffer with two file descriptors: whatever is written to the write end can be read from the read end. To build `a | b`, the shell creates a pipe, forks twice, and in each child uses **`dup2`** to move one end onto standard output (in `a`) or standard input (in `b`) before `exec`. Neither program knows a pipe exists. The system-call trace of a real shell doing this is in I01 [§3.10](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#310-pipes-and-redirection-at-syscall-level).

One rule decides whether a pipeline works or hangs: **a reader sees end-of-file only when *no* process still holds the write end open.** After `fork`, the parent *and* both children each hold copies of both ends. If any copy of the write end stays open — typically the parent's — the reader waits forever for data that will never come. Demonstrate it ([`pipe_hang.py`](../labs/lab1/pipe_hang.py)): a child reads until end-of-file; the parent writes "hello" and then either closes its write end or forgets to:

```text
parent closes its write end:   reader finished after 0.010 s
parent forgets to close it:    reader still blocked after 2 s (killed): it never saw end-of-file
```

The data arrived in both cases. Only the forgotten `close` differs, and it turns a 10 ms program into one that never finishes. This is a common bug in hand-written shells, and Lab 1's grader tests for it.

```mermaid
flowchart LR
    subgraph Parent["Shell (parent)"]
        PW["write end: must be CLOSED"]
        PR["read end: must be CLOSED"]
    end
    subgraph A["Child 1: runs a"]
        AW["fd 1 = pipe write end"]
    end
    subgraph B["Child 2: runs b"]
        BR["fd 0 = pipe read end"]
    end
    AW -->|"bytes"| Pipe["Kernel pipe buffer"]
    Pipe -->|"bytes, then end-of-file when every write end is closed"| BR
```

**How to read this diagram.** Data flows left to right: child 1's standard output is the pipe's write end, child 2's standard input is the read end, and the kernel's buffer sits between them. The parent box is the trap: after the two forks the shell still holds both ends, and it must close them, because end-of-file reaches child 2 only when **every** write end is closed — including the parent's copy, which nobody is writing to. The thing to notice is that the bug lives in the process that is *not* part of the pipeline.

A pipe also has a limited buffer (64 KiB by default on Linux). That is why the stages of a pipeline must run **at the same time**: if the shell waited for `a` to finish before starting `b`, `a` would block as soon as the buffer filled, waiting for a reader that does not exist yet. Lab 1 tests for this mistake too.

---

🔬 **Section Challenge — Pipes**

**Challenge 3 (Debug):** A student's shell runs `printf hello | cat` correctly but `seq 1 1000000 | wc -l` hangs. What is the most likely bug, and how would you confirm it?

<details><summary>Answer</summary>

The shell probably runs the stages **one after another** (waiting for `seq` before starting `wc`). `printf hello` writes 5 bytes, which fit in the pipe buffer, so `printf` finishes and `cat` then reads them. `seq 1 1000000` writes about 6.9 MB, which does not fit in a 64 KiB buffer, so `seq` blocks forever waiting for a reader that has not been started. Confirm with `ps`: `seq` is alive and sleeping (`S`), `wc` does not exist. Fix: fork all stages before waiting for any of them. (A forgotten `close` of a write end would hang *both* examples, which is how you tell the two bugs apart.)

</details>

**Challenge 4 (Reasoning):** Why does `sort` not need any code to support `sort < file`, while a program that reads a filename argument does?

<details><summary>Answer</summary>

With `< file`, the shell opens the file and uses `dup2` in the child, between `fork` and `exec`, to make it descriptor 0. `sort` then reads standard input like always; it need not tell a file from a terminal or a pipe, and normally does not. A program given a filename has to open the file itself. This is the payoff of separating `fork` from `exec`: redirection is implemented once, in the shell, for every program.

</details>

---

## 7. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Pipeline never finishes; nothing is using CPU | A write end left open (often in the parent) | `ls -l /proc/PID/fd` of the reader and of the shell shows the pipe still open | Close every unused end immediately after `fork`/`dup2` |
| Large pipelines hang, small ones work | Stages run sequentially | `ps` shows the producer sleeping and no consumer | Start all stages, then wait for all |
| `<defunct>` processes pile up | Parent never calls `wait` | `ps -o pid,ppid,stat` shows `Z` with the same parent | Reap children (`waitpid` in a SIGCHLD handler or loop); use a proper init in containers |
| Job "exited 137" with no logs | Killed by SIGKILL, often the OOM killer | `dmesg`, cgroup `memory.events` | Raise the limit or reduce memory use (L08) |
| A child program behaves differently when started from your tool than from a terminal | Inherited ignored signals or unexpected open descriptors | `/proc/PID/status` (`SigIgn`), `/proc/PID/fd` | Reset signal dispositions and close extra descriptors before `exec` |
| Machine stops creating processes | Fork bomb or runaway spawning | `ps` count per user | Process limits per user and per cgroup |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A zombie is a process that hangs or runs." | It has already finished; only its table entry is left (section 4). |
| "`wait` returns the child's exit code." | It returns a raw word that holds either a code or a signal number (section 4). |
| "A program can catch any signal." | SIGKILL and SIGSTOP cannot be caught (section 5). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Reap** | collect a child's exit status with `wait`, which frees its table entry |
| **`dup2`** | make one descriptor a copy of another |
| **Disposition** | what a process does on a signal: default, ignore or run a handler |
| **Raw status** | the word `wait` stores; decode it with `WIFEXITED` and its relatives |

## 8. The lecture on one page

- `/proc/PID/` shows the kernel's record of a process.
- `fork` returns twice, so n forks in a line make 2ⁿ processes; the redirection work happens between `fork` and `exec`.
- A shell shows death by signal N as 128 + N, so 137 means SIGKILL.
- Unreaped children pile up until the parent waits or dies.
- A pipeline needs every spare pipe end closed and all stages running at once.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in parentheses.

1. A parent forks three children that exit at once, then sleeps 60 s without `wait`. After 5 s, what does `ps` show for them? What happens if the parent is killed? (4)
2. A shell runs `a | b`. Both children `dup2` and close both original pipe ends; the parent closes nothing. How many descriptors refer to the write end while `a` runs, and after `a` exits? (6)
3. A process ignores SIGINT, installs a handler for SIGTERM, then calls `exec`. What are the two dispositions in the new program? (5)
4. In a shell's child, `execvp("nosuchprog", ...)` sits inside `try/except OSError: pass`, followed by the shell's loop code. What runs? (3)

<details><summary>Answers with reasons</summary>

1. Three entries in state `Z` (measured: three `Z+` lines). Only the parent's `wait` can remove them. If the parent dies, the nearest subreaper, otherwise PID 1, adopts and reaps them (measured: none left; in WSL the adopter was a relay process, not PID 1).
2. One copy in the parent; after two forks, three. Child 1's `dup2` onto descriptor 1 adds a copy and its `close` removes the original, and child 2 closes its copy. So two while `a` runs (the parent's and `a`'s descriptor 1), and one after `a` exits: the parent's. `b` never sees end-of-file.
3. SIGINT stays ignored and SIGTERM is back at the default (measured: 1 and 0). A handler points into code that `exec` replaced.
4. Two shells. The failed `exec` returns, so the child falls into the shell's loop beside its parent (measured: the next line printed twice). The child should print an error and `_exit(127)`.

</details>

If all four are right, do [Lab 1](../labs/LAB1_A_Mini_Shell.md).

**Next:** L03 asks what a process looks like when it has more than one thread of execution, and what they share.

## Reading

- OSTEP Ch 4 *Processes* and Ch 5 *Process API* (titles as listed on the OSTEP page, version 1.10).
- [I01 Part 3](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#part-3-the-mechanism-at-kernel-level) — every system call in this lecture, traced on Linux.
