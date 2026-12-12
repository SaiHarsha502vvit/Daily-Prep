> **Navigation**: [← B3-OS syllabus](../README.md) · Week 3 · Next: [L04 Mutual exclusion and locks](L04_Mutual_Exclusion_And_Locks.md) · Exercises: [Sheet 2](../exercises/SHEET2_Threads_And_Locks.md) · Scripts: [`../labs/lab3/`](../labs/lab3/)

# L03 — Threads: What Is Shared and What Is Not

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) derive from first principles what a thread must own privately and what it can share with its siblings; (2) state which of the two a variable, a heap object, a file descriptor and a stack frame is; (3) measure and compare the cost of creating a thread and creating a process, and explain the difference; (4) show by experiment that a thread sees another thread's writes immediately while a forked child does not, and explain it with copy-on-write; (5) predict, and explain under CPython 3.12's global interpreter lock, when threads speed up a program and when only processes do; (6) explain why threads overlap waiting even under the GIL; (7) describe the 1:1 kernel-thread model of Linux (`clone` with sharing flags). |
| **Prerequisites** | L02 processes (`fork`, `wait`); B1-ARCH (registers, stack, program counter) |
| **Reading** | OSTEP Ch 26 *Concurrency and Threads* and Ch 27 *Thread API* |
| **Why this matters** | A web server, a video player and a word processor each need several flows of work inside one program. Section 3 shows a thread's write seen by its parent while a forked child's is not, section 4 shows a fork from a 400 MiB parent costing 6.2 ms against 155 µs for a thread, and section 8 shows four threads running at 1.04 times the speed of one. This lecture says what a thread owns, what it shares, and what Python's lock changes. |
| **Time and route** | 2 hours lecture, 3 hours reading. Core path: sections 1 to 4 and 6. Deep dives: section 7 (the kernel's view) and section 8 (the GIL). Practice: three challenges, the self-test, then [L04](L04_Mutual_Exclusion_And_Locks.md) and [Lab 2](../labs/LAB2_Races_And_Locks.md). |
| **Verified on** | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3 (GIL enabled), 12 logical CPUs, stack limit `ulimit -s` = 8192 KiB. The scripts are in [`../labs/lab3/`](../labs/lab3/): `shared_or_private.py`, `create_cost.py`, `cpu_bound.py`, `io_overlap.py`. Timings vary from run to run and machine to machine; the *ratios* and the qualitative results are the point. |

---

## Before you start

Three things from earlier are used all the time.

- **Process (L02).** One address space and one descriptor table; `fork` makes a copy for the child.
- **Stack and program counter (B1-ARCH).** The stack holds the locals and return address of every active call: if `f` calls `g`, it holds f's frame, then g's. The program counter holds the next instruction's address.
- **Page (L07 teaches it in full).** Memory is managed in 4 KiB pages, so 400 MiB is 400 × 1,024 / 4 = 102,400 pages.

## The big picture

```mermaid
flowchart LR
    P["Process: one environment"] --> T["Thread: program counter, registers, stack"]
    T --> V["Private: stack, registers, TLS"]
    T --> S["Shared: code, globals, heap, files"]
    S --> C["Cheap to create, free to share, open to races"]
    T --> K["Linux: a task made by clone"]
    T --> G["CPython: the GIL"]
    G --> W["Overlaps waiting, not computing"]
```

**How to read this diagram.** Start at the left box. The two branches under Thread split private from shared (sections 2 and 5). Sections 3, 4 and 6 cover the cost and the hazard, section 7 the kernel, section 8 the GIL.

**Three questions lead through the lecture.** What must a flow own, and what can it share? What does a thread see that a forked child does not, and what does each cost? When do threads speed up CPython 3.12, and when only processes?

**The whole lecture in a few sentences.** A thread owns a program counter, registers, a stack and thread-local storage, and shares the rest of the process with its siblings. That makes creation cheap and communication free, and it makes races possible. A forked child gets a copy-on-write copy instead. Linux builds both with `clone` and different flags. In CPython the GIL lets threads overlap waiting but not computing.

---

## 1. Why a second kind of "thing that runs"

L02 gave you the **process**: a running program with its own address space, its own file descriptors and its own execution state, isolated from every other process by the kernel. That isolation is the process's great virtue and, for some programs, its great cost. Consider three programs:

- A web server whose 1,000 connections all need the same big in-memory cache.
- A video player that decodes on one core, draws on another and reads the file on a third.
- A word processor that must answer the keyboard while it saves a document to a slow disk.

With processes only, each of these is awkward: two processes cannot touch the same cache (you would copy it, or set up explicit shared memory or messages for every exchange), creating a process builds an address space, and switching between processes swaps address spaces, which is needless work when the activities are parts of one program that trust each other.

So the question this lecture answers is: **what is the smallest thing that can run independently, and what can it share with its siblings?** Derive the answer by asking what an activity actually needs to be a separate flow of execution, as opposed to merely a piece of data.

## 2. Deriving the thread

Pick a running function and freeze it in time. To resume it later, you must restore exactly:

1. **The program counter** — which instruction comes next.
2. **The registers** — the values currently being computed.
3. **The stack** — the local variables and return addresses of every function call currently active. Without it, "return" would not know where to return to.

That is the whole of what makes an execution *this* execution rather than another. Everything else a running program has — the compiled code, the global variables, the heap, the open files — is **not part of the flow**; it is the *environment* the flow runs in. Two flows can run in the same environment, as long as each has its own program counter, registers and stack.

A **thread** is exactly that: a flow of execution (program counter, registers, stack) that lives inside a process and shares the process's environment. A process with one thread is the classical process; a process may have many.

| Resource | Per thread (private) | Per process (shared by all its threads) |
| --- | --- | --- |
| Program counter, registers | yes | |
| Stack (locals, return addresses) | yes | |
| Thread-local storage (Section 5) | yes | |
| Code (the program text) | | yes |
| Global and static variables | | yes |
| Heap (`malloc`, Python objects) | | yes |
| Open files and sockets (the descriptor table) | | yes |
| Address space and page tables | | yes |
| Process ID, current directory, signal handlers | | yes |
| Kernel scheduling state (which CPU, run or sleep) | yes | |

Read the table as a design decision with a consequence. **Sharing the address space is what makes threads cheap and communication free**: one thread can hand another a pointer, and the other dereferences it with no copy. The same sharing is what makes threads dangerous: any thread can read and write any object, so two threads can interleave their updates — the race condition of [L04](L04_Mutual_Exclusion_And_Locks.md). Private stacks are what prevent the worst of it: each thread's local variables are its own.

```mermaid
flowchart TD
    subgraph P["One process (one address space, one descriptor table)"]
        subgraph SH["Shared by every thread"]
            Code["Code"]
            Glob["Globals"]
            Heap["Heap"]
            FD["Open files and sockets"]
        end
        subgraph T1["Thread 1"]
            R1["Registers + program counter"]
            S1["Stack 1"]
        end
        subgraph T2["Thread 2"]
            R2["Registers + program counter"]
            S2["Stack 2"]
        end
    end
    T1 -->|"reads and writes"| SH
    T2 -->|"reads and writes"| SH
```

**How to read this diagram.** The large box is one process; the box labelled "Shared" is the environment, and each thread box is the small private part. Both threads have arrows into the shared box, so a write by one is a write the other can read. The thing to notice is how little is private: only a stack and a register set. That is why creating a thread is cheaper than creating a process — there is almost nothing to build — and why every bug in this part of the course lives in the shared box.

### Stacks are private, but only by convention

Each thread's stack is a separate region of the one shared address space, so the protection is not enforced by hardware: if a thread passes the address of a local variable to another thread, the second can read and write it. In Python every local is a reference to a heap object, so a list created in a function and appended to a global list is shared in the full sense.

## 3. Measured: what a thread sees, what a child sees

Run [`shared_or_private.py`](../labs/lab3/shared_or_private.py). Its first part has a thread, then a forked child, each call the same function that increments a global counter and writes into a list on the heap:

```text
after a THREAD ran bump():  counter=1  box=42
inside the CHILD (pid 727): counter=1  box=42  id(box)=0x7fa8373acb40
after a CHILD ran bump():   counter=0  box=0  id(box)=0x7fa8373acb40
```

Three observations:

1. **The thread's writes are visible** to the parent as soon as the thread finishes (and, as L04 will show, in a racing program, while it is still running). There is one counter and one list.
2. **The child modified its own copy.** Inside the child `counter` is 1 and `box` is 42, but after the child exits the parent still has 0 and 0.
3. **The address of `box` is identical in the parent and the child** (`0x7fa8373acb40`). After the child's write, the two processes use the same *virtual* address for different *physical* memory.

The third observation is the key to how `fork` stays affordable. At `fork` the kernel does not copy the parent's memory. It copies the **page tables** and marks every page read-only in both processes (**copy-on-write**, L08 treats it in full). As long as both only read, they share the physical pages. The first time either writes to a page, the processor raises a page fault; the kernel allocates a fresh page, copies the old contents, points the writer's page table at the copy, and lets the write proceed. So the child's write to `box` hit a private copy; the parent's page was never touched. Threads never go through this: they use the same page table, so there is nothing to copy and nothing to separate.

> **A pitfall visible in this script.** The first line of the script's output is printed with `flush=True`. Without it, when standard output is a pipe the text sits in a buffer inside the *process*, `fork` duplicates the buffer along with everything else, and both parent and child eventually write it: the line appears twice. Forking copies user-space state you did not think of as "data".

The same script then starts three threads that each print their process ID and their thread ID:

```text
  thread T0: os.getpid()=724  native_id (kernel tid)=728
  thread T1: os.getpid()=724  native_id (kernel tid)=729
  thread T2: os.getpid()=724  native_id (kernel tid)=730
main thread:   os.getpid()=724  native_id=724
tasks listed in /proc/self/task: [724, 728, 729, 730]
```

(The numbers differ on every run; the pattern does not.) All threads report the **same process ID**, but each has its own kernel thread ID — the "native id" — and the kernel lists them as separate entries under `/proc/<pid>/task`. The main thread's thread ID equals the process ID. So to the Linux scheduler, each thread is a separate schedulable entity: Section 7 explains how the kernel creates them.

## 4. Creating and joining threads

A thread is created by calling a function that starts a new flow at a given function, and the creating thread normally later **joins** it: waits until it finishes. In Python:

```python
t = threading.Thread(target=work, args=(k,))
t.start()      # a new flow begins running work(k) concurrently
...            # the creator continues
t.join()       # block until work(k) returns
```

The POSIX equivalents are `pthread_create` and `pthread_join`. Two details matter later:

- **`start` returns before the thread has done anything.** The creator and the new thread now race. Nothing guarantees which prints first. Any ordering you rely on must be enforced by `join` or by a synchronisation primitive (L05).
- **`join` is one moment you know the thread's effects are complete** (the tools of L05 give others). Before the join, reading what a thread wrote is a race; after the join, the thread has finished and its writes are safely visible. The first script in Section 3 reads the results *after* `join` for this reason.

Join resembles `wait` for processes, but there is no parent/child hierarchy among threads: any thread may join any other.

### What does a thread cost to create?

Run [`create_cost.py`](../labs/lab3/create_cost.py): it creates and joins 500 workers that do nothing, using three methods, taking the best of five runs:

```text
creating and joining 500 do-nothing workers (best of 5, microseconds per worker)
  threading.Thread              152.4 us per worker   total    76.2 ms
  os.fork + _exit + wait        415.2 us per worker   total   207.6 ms
  multiprocessing (fork)        788.7 us per worker   total   394.3 ms
  os.fork with 400 MiB resident   6219.4 us per worker
  threading.Thread, same parent   154.7 us per worker
```

Read the table:

- A thread costs about 150 µs including Python's own bookkeeping; a bare `fork` costs about **2.7 times as much**, and Python's `multiprocessing.Process` (which adds its own set-up around `fork`) about **5 times**.
- The decisive rows are the last two. After the parent touched 400 MiB of memory, a `fork` costs **about 6.2 ms** — 15 times its earlier cost — while the thread cost is unchanged (155 µs). `fork` must copy a page-table entry for every page the parent has mapped, so its cost grows with the **size of the parent's address space**; creating a thread copies nothing, so its cost does not depend on memory size. (I01 measures the same effect for the shell: [§3.6 in I01](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#36-why-fork-gets-slower-as-your-process-gets-bigger--measured).)

The absolute numbers are large because Python adds overhead (in C a thread create-and-join is typically a few tens of microseconds: **not verified here**, no C compiler is installed); the *ratio* and the dependence on memory size belong to the mechanism.

```mermaid
sequenceDiagram
    participant M as Main thread
    participant K as Kernel
    participant W as New thread
    M->>K: create thread (share address space, new stack and thread ID)
    K-->>M: returns at once with the thread ID
    K->>W: first schedule: begin at the target function
    Note over M,W: both now run concurrently
    W->>W: runs work(k)
    M->>M: other work, may race with W
    W->>K: function returns, thread exits
    M->>K: join (block until W has exited)
    K-->>M: join returns, W's writes are complete
```

**How to read this diagram.** Time runs downward. The main thread asks the kernel for a new thread and gets control back immediately, long before the new thread has run a single instruction; from that point two flows overlap. The new thread's exit and the main thread's `join` meet at the bottom. The thing to notice is the **gap** between creation and join, in which nothing orders the two threads: every bug in L04 lives in that gap.

---

🔬 **Section Challenge — Sharing and cost**

**Challenge 1 (Classification):** A program has a global `config` dictionary, a function that reads a file into a local list `lines`, an open log file, and a pool of four worker threads. For each of `config`, `lines`, the log file descriptor and each worker's program counter, say shared or private, and name one way `lines` could become shared.

<details><summary>Answer</summary>

`config` is a global in the process's data, so **shared**; the log file descriptor belongs to the process's descriptor table, so **shared** (all workers write to the same open file, with a shared file offset, which is why concurrent writes to one descriptor interleave); each worker's program counter is **private** (it is part of the thread's saved state). `lines` is a local variable, so its *reference* lives on one thread's stack and is private — but the list itself lives on the heap. It becomes shared the moment a reference to it is stored somewhere another thread can reach: appended to a global list, put on a queue, or captured by a closure that a second thread runs.

</details>

---

## 5. Thread-local storage: private data under a shared name

Sometimes each thread needs its own copy of something that code reads through a *shared name*: the classic example is `errno`, the C library's variable for the last system-call error. If `errno` were an ordinary global, thread A's failed `read` could be overwritten by thread B's successful `write` before A looks at it. The solution is **thread-local storage** (TLS): a variable with one slot per thread, selected by the identity of the running thread.

The last part of `shared_or_private.py` shows Python's version, `threading.local()`:

```text
  thread 1 reads tls.value = 1
  thread 2 reads tls.value = 2
main reads tls.value = main
```

Three threads assign to the **same attribute name**, `tls.value`, yet each reads back its own value. Mechanically, the kernel and the C library give every thread a register (on x86-64 Linux, the `fs` segment base) that points at its private block, and the compiler emits accesses to "thread-local" variables as offsets from that register. The cost is one extra indirection per access, not a lock.

Use TLS for per-thread context that would otherwise be passed through every call (a database connection per worker, a request ID for logging, `errno`), not as a hiding place for shared state; and remember that in a thread *pool* a TLS value from the previous task is still there when the next task starts.

## 6. Why threads exist: two payoffs, and what they cost

Threads buy two different things; keep them apart, because they behave differently under CPython's GIL.

### Payoff 1: overlap waiting (I/O)

When a thread calls `read` on a socket with no data, the kernel puts it to **sleep** and runs something else; it uses no CPU until data arrives. If the program has other work, another thread can run it in the meantime. [`io_overlap.py`](../labs/lab3/io_overlap.py) waits eight times for half a second, once sequentially and once with eight threads, and also waits on a socket pair whose other end is fed by a timer thread:

```text
8 waits of 0.5 s each
  sleep, one after another :  4.00 s
  sleep, 8 threads        :  0.50 s
  socket recv, 8 threads  :  0.50 s
  CPU used by the 8 sleeping threads: 0.0023 s
```

Eight half-second waits take 4.00 s one after another and **0.50 s** with eight threads — an eight-fold overlap — and the threads together used 2.3 ms of CPU. A blocked thread consumes essentially nothing (the same measurement L04 made for blocking versus spinning). The overlap holds even in CPython with its GIL, for a reason Section 8 makes precise: **a thread that blocks in `sleep`, `recv` or `read` releases the GIL** (CPython releases it around such blocking calls).

### Payoff 2: use several cores (parallelism)

Four threads doing arithmetic could use four cores at once. Whether they do depends on the language runtime — and in CPython 3.12 they do not. Section 8 measures this. In C, Java, Go or Rust, threads on a 12-core machine really do run twelve at a time.

### What it costs

| Cost | Why |
| --- | --- |
| **Races** | All threads share the heap and globals; the interleaving of reads and writes is up to the scheduler (L04) |
| **Waiting logic and deadlock** | Threads that depend on each other need conditions and lock orders (L05) |
| **Debugging** | Bugs are timing-dependent: they vanish under a debugger and cannot be reproduced on demand |
| **Weaker isolation** | A fault in one thread can corrupt or kill the whole process; processes contain damage |
| **Memory** | Every thread reserves a stack (8 MiB of address space by default here, committed only as touched) |

The trade is between **cheap sharing with hazards** (threads) and **expensive isolation with safety** (processes). Browsers run tabs in separate processes (grouped by site, with a cap on their number) for containment and use threads inside each for speed.

## 7. How the kernel implements a thread: the 1:1 model

An operating system can offer threads in three ways:

| Model | Who schedules | What a blocking call does | Example |
| --- | --- | --- | --- |
| **User-level (N:1)**: a library switches between flows inside one kernel-visible thread | The library, in user space | One flow blocking in a system call blocks the **whole process** | Early green-thread libraries |
| **Kernel-level (1:1)**: every program thread is a kernel thread | The kernel scheduler | Only the calling thread sleeps; the others keep running | **Linux (NPTL), Windows, macOS** |
| **Hybrid (M:N)**: many user-level flows multiplexed over fewer kernel threads | Both | The runtime must keep other flows from being stranded | Go goroutines, Java virtual threads, Erlang processes |

Linux uses **1:1**. There is no separate "thread" object type in the kernel: both processes and threads are **tasks**, created by the same system call, `clone`, which takes flags saying what the new task shares with its creator. A new *process* (`fork`) gets copies of the address space and the descriptor table; a new *thread* shares the address space, the file descriptor table, the filesystem information and the signal handlers, and is placed in the same *thread group* so that `getpid()` gives the same answer to all of them. The repository records this in [I01 §4.2](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#42-executing-many-tasks-process-vs-thread-vs-event-loop), and [I01 §2.2](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#22-the-cost-problem-and-the-patches) lists the `clone` flags for `fork`, `vfork` and `posix_spawn`: the thread variant is the same call with `CLONE_VM | CLONE_FS | CLONE_FILES | CLONE_SIGHAND | CLONE_THREAD` and related flags. (Which exact flag set the C library passes is a detail of glibc; the pattern is what matters. Running `strace -f` on a threaded program would show the call; `strace` is not assumed installed for this lecture, so that output is **not verified here**.)

```mermaid
flowchart LR
    F["fork()"] -->|"clone flags: copy, do not share"| NP["New process: own page tables (copy-on-write), own descriptor table"]
    T["pthread_create()"] -->|"clone flags: share address space, files, signal handlers"| NT["New thread: same page tables, same descriptor table, own stack and thread ID"]
    NP --> Sched["Kernel scheduler: both are tasks, scheduled the same way"]
    NT --> Sched
```

**How to read this diagram.** Two user-visible calls lead to the same kernel mechanism, `clone`, with different sharing flags. Both results flow into one scheduler: the kernel does not distinguish "process" from "thread" when deciding who runs next. The thing to notice is that the difference between a process and a thread is **a set of flags**, not two separate designs — a thread is a process that shares more.

Because every thread is a kernel task, the 1:1 model gives true parallelism (two threads of one process can run on two cores at the same instant) and blocking system calls that affect only the caller. The price is that every create, block and wake-up goes through the kernel, which is why runtimes with millions of lightweight tasks (Go, Loom) multiplex user-level tasks over a few kernel threads; the comparison is in [Concurrency models, §1](../../../../13_Developer_Essentials/19_Concurrency_Models_Coroutines.md#1-process-vs-thread-vs-coroutine-the-complete-picture) and its later sections on virtual threads and goroutines.

## 8. CPython and the GIL: threads that share but cannot overlap computation

CPython (the standard Python interpreter) protects its internal data structures with one **global interpreter lock**. A thread must hold the GIL to execute Python bytecode, so **only one thread runs Python code at any instant**, however many cores exist. (Python 3.13 added an optional free-threaded build without the GIL; this course uses 3.12, which has it.) The interpreter asks the running thread to give up the GIL every 5 ms by default (`sys.getswitchinterval()`), and a thread releases it voluntarily around blocking operations such as `sleep`, `recv` and `read`.

Prediction first. Four independent CPU-bound tasks, run (a) one after another, (b) in four threads, (c) in four processes. On a 12-core machine, what do you expect from (b) and (c)? Then run [`cpu_bound.py`](../labs/lab3/cpu_bound.py) (each task is a loop of 10 million iterations):

```text
CPUs this process may use: 12; 4 tasks of 10,000,000 iterations
  1 thread, 4 tasks in a row           1.93 s
  4 threads                            1.85 s
  4 processes                          0.70 s
  speed-up of threads vs sequential:   1.04x
  speed-up of processes vs sequential: 2.75x
```

Four threads were **no faster than one** (1.04×; the run-to-run noise is a few percent): the GIL let one thread compute while the other three waited for it. Four processes were faster, 2.75×. That is below the ideal 4× because process start-up is part of the timed region and because cores may not sustain the same speed when several run together; both are plausible explanations and neither was isolated here.

Restrict the same program to two cores with `taskset -c 0,1 python3 cpu_bound.py`:

```text
CPUs this process may use: 2; 4 tasks of 10,000,000 iterations
  1 thread, 4 tasks in a row           2.15 s
  4 threads                            2.04 s
  4 processes                          1.79 s
  speed-up of threads vs sequential:   1.06x
  speed-up of processes vs sequential: 1.20x
```

Threads: still 1.06×. Processes: only 1.20×, since four processes cannot beat two cores and start-up eats the rest (a single run on a shared machine, so the least trustworthy number here).

```mermaid
sequenceDiagram
    participant A as Thread A
    participant G as The GIL
    participant B as Thread B
    A->>G: take the GIL
    A->>A: run Python bytecode
    B->>G: ask for the GIL (must wait)
    Note over A,B: after 5 ms B asks A to release
    A->>G: release the GIL
    B->>G: take the GIL
    B->>B: run Python bytecode
    B->>B: blocking call: sleep or recv
    B->>G: release the GIL while waiting in the kernel
    A->>G: take the GIL again
```

**How to read this diagram.** The GIL is a baton that only the running thread holds. A computes; B asks for the baton and waits; after the switch interval A hands it over and B computes. The last three steps are the important ones for I/O: when B calls something that blocks in the kernel it **hands the baton back** before sleeping. The thing to notice is that the baton is released at two kinds of moments — timer expiry and blocking calls — and L04's race with `time.sleep(0)` worked because a sleep is a place where the baton can change hands between a read and a write.

Why does the GIL not ruin the I/O result of Section 6? Because in that experiment the threads spend their time *outside* Python code, asleep in the kernel, holding no GIL. The rule that follows:

| Workload | Threads in CPython 3.12 | Processes |
| --- | --- | --- |
| Waiting on I/O, sleeping, network | Overlap fully | Overlap, at higher cost |
| Pure Python computation | No speed-up | Speed-up up to the core count |
| Computation inside a C extension that releases the GIL (NumPy operations, compression, `hashlib` on large buffers) | Can use several cores | Also fine |

This is why Python programs that need CPU parallelism reach for `multiprocessing`, `concurrent.futures.ProcessPoolExecutor`, or native extensions, and why threads remain valuable for servers whose time goes into waiting.

**The GIL is not a lock around your data.** It guarantees the interpreter's own consistency, not yours: `x += 1` on a shared variable still races when a switch falls between its load and store (L04 measured 75% of updates lost once a switch point was added). A GIL-free language has the same race at full strength. Do not treat the GIL as thread safety.

---

🔬 **Section Challenge — The GIL and the cores**

**Challenge 2 (Prediction):** A script downloads 200 web pages with a thread pool of 50 threads and then, for each page, runs a pure-Python parser. The download stage takes 40 s sequentially, the parse stage 20 s. Estimate the run time with threads for both stages, and say what to change to speed up the parse.

<details><summary>Answer</summary>

Download: the threads spend their time waiting on the network with the GIL released, so 50-way overlap cuts 40 s to roughly 40/50 = 0.8 s, bounded in practice by bandwidth and server limits — say 1–5 s. Parse: pure Python holds the GIL, so threads give **no** speed-up: about 20 s. Total ≈ 21–25 s. To speed up the parse, move it into **processes** (a process pool, 12 workers on this machine, an ideal ceiling of 20/12 ≈ 1.7 s, realistically a few seconds once serialisation of results is counted) or use a parser written in C that releases the GIL. Check with the measurement of Section 8 rather than trusting the estimate.

</details>

**Challenge 3 (Reasoning):** A forked child sets `box[0] = 42` and exits. The parent prints `box[0]` and sees 0. Another student says "so `fork` copied the whole 400 MiB list before the child wrote". Is that right? What does the kernel copy, and when?

<details><summary>Answer</summary>

No. At `fork` the kernel copies the **page tables** (the mapping from virtual to physical pages), not the pages, and marks the pages read-only in both processes. Nothing is copied until a process *writes*: that write faults, the kernel copies **that one 4 KiB page**, points the writer at the copy, and the write proceeds. The child's write to `box[0]` therefore copied the one page that holds that list slot, not 400 MiB (the other pages the child touches while it runs are copied too, a few at most). The measurement in Section 4 is consistent with this: a `fork` of a 400 MiB parent took 6 ms, and the cost that grows with size is the page-table copy. (A direct comparison with copying 400 MiB of data was not measured here.)

</details>

---

## 9. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Threaded Python program no faster (or slower) on 8 cores | CPU-bound work under the GIL | Run with 1 and N threads and compare, as in Section 8; `top` shows about 100% for the process rather than N × 100% | Use processes, a C extension that releases the GIL, or the free-threaded build |
| Output from a child process appears twice | `fork` copied an unflushed stdout buffer | The duplicated line appears after the fork point | Flush before `fork`; use `os._exit` in children |
| Value written by one thread is not seen, or seen torn | Reading before `join`, or an unsynchronised read-modify-write | Reproduce with a `sleep(0)` between read and write (L04) | Join before reading; use a lock or queue |
| A forked child "loses" its parent's changes | `fork` gives a copy-on-write copy, not shared memory | Print `os.getpid()` next to the value | Use `mmap`, shared memory, a pipe or a queue to send results back |
| Program deadlocks or crashes after `fork` in a multithreaded process | Only the forking thread exists in the child; locks held by other threads at the moment of `fork` stay locked forever | Child hangs at its first lock | `fork` before creating threads, or `exec` immediately after `fork` |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A local variable is safe from other threads." | The stack is private only by convention; a handed-over address or reference reaches it (section 2). |
| "Threads are the better tool whenever work can be split." | They buy cheap sharing and pay with races and weak isolation (section 6). |
| "The GIL makes Python threads useless." | A blocked thread releases it, so waiting overlaps (section 8). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Thread** | a flow of execution with its own program counter, registers and stack |
| **Join** | waiting until a thread has finished |
| **Copy-on-write** | pages shared until one side writes; the writer gets a copy |
| **Thread-local storage** | one slot per thread behind one name |
| **Task** | the kernel's unit of scheduling |
| **GIL** | the lock a thread holds to run Python bytecode |
| **1:1 model** | one kernel task per program thread |

## 10. The lecture on one page

- Choose threads when the parts trust each other and share much state; choose processes when containment matters.
- Measured cost: a thread about 150 µs, a bare `fork` about 415 µs, and `fork` 6.2 ms from a 400 MiB parent while thread creation did not change.
- A thread's writes reach its siblings at once and are complete after `join`; a forked child's writes stay private.
- Measured under CPython 3.12: 8 waits of 0.5 s finish in 0.50 s with threads, and four CPU-bound threads reach 1.04 times against 2.75 times for four processes.
- Every shared object is a candidate for a race, and the GIL does not protect it: L04 enumerates the orderings.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in parentheses.

1. Creating a thread costs 154.7 µs and a fork from a 400 MiB parent 6,219.4 µs. How long do 2,000 workers take each way, and how many times longer is the fork? (4)
2. Two pool threads run four tasks, each doing `tls.n = getattr(tls, "n", 0) + 1` on a `threading.local()`. What do the two threads' `n` add up to, and can an update be lost? (5)
3. On Linux `vfork` is `clone(CLONE_VM | CLONE_VFORK | SIGCHLD)`. Is the child a thread or a process, and what does `getpid()` return in it? (7)

<details><summary>Answers with reasons</summary>

1. Threads: 2,000 × 154.7 µs = 309.4 ms. Forks: 2,000 × 6,219.4 µs = 12.44 s. The ratio is 6,219.4 / 154.7 = 40.2, assuming a constant cost per worker.
2. The sum is 4. Each task adds 1 to the slot of the thread that runs it, and no thread touches another's slot, so no update is lost whatever the split (2 and 2, or 1 and 3).
3. A process. `CLONE_VM` shares the address space as a thread does, but without `CLONE_THREAD` the child gets its own thread group and process ID, so `getpid()` differs from the parent's (Python's `subprocess`, which uses `vfork`, returned a different pid).

</details>

If all three are right, read [L04](L04_Mutual_Exclusion_And_Locks.md) next; [Lab 2](../labs/LAB2_Races_And_Locks.md) follows it.

**Next:** once threads share memory, two of them updating one variable can lose updates — [L04](L04_Mutual_Exclusion_And_Locks.md) enumerates the orderings and builds locks. Threads that must *wait for each other's results* — a producer and a consumer — need more than a lock; that is [L05](L05_Condition_Variables_Semaphores_And_Deadlock.md).

## Reading

- OSTEP Ch 26 *Concurrency and Threads* (before this lecture).
- OSTEP Ch 27 *Thread API* (before Lab 2).

Chapter numbers and titles were checked against the OSTEP page (version 1.10); the contents summaries in this lecture are this course's own, not the book's.
