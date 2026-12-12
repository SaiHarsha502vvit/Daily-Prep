> **Navigation**: [← B3-OS syllabus](../README.md) · Week 1 · Next: [L02 Processes](L02_Processes_Fork_Exec_Wait_And_Signals.md) · Exercises: [Sheet 1](../exercises/SHEET1_The_OS_And_Processes.md)

# L01 — The Operating System and the System-Call Boundary

|                       |                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Why this matters** | Every file you read, every packet you send and every process you start passes through the one door a program opens on purpose to ask the kernel for a service, and that door has a price. Section 3 measures it at about 265 ns per system call, and section 6 shows two processes on different CPUs talking about 6 to 12 times slower than on one. This lecture derives the door, the timer that guards it, and what they cost. |
| **Learning outcomes** | After this lecture you can (1) state the three jobs of an operating system and name the abstraction it offers for each; (2) derive *limited direct execution*: why programs run directly on the CPU, and the two hardware features that keep the OS in control; (3) explain what happens on a system call, and estimate its cost from a measurement; (4) tell traps, exceptions and interrupts apart; (5) say what a context switch saves and why it costs microseconds; (6) compare monolithic and microkernel designs and what each risks. |
| **Prerequisites**     | B1-ARCH (registers, instructions, memory); B1-PROG (you can run Python scripts)                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| **Reading**           | OSTEP Ch 2 *Introduction*, Ch 6 *Direct Execution*                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| **Time and route** | About 5 hours: 2 hours lecture, 3 hours reading. Core path: sections 1 to 6. Deep dives: section 7 and [I01 §3.5](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#35-system-call-mechanics-what-the-kernel-does-it-means). Practice: four challenges, the self-test, then [Lab 1](../labs/LAB1_A_Mini_Shell.md). |
| **Verified on**       | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3, 12 logical CPUs. The scripts are in [`../labs/lab1/`](../labs/lab1/). Note that WSL2 runs Linux inside a virtual machine, which makes some costs (notably waking a process on another CPU) larger than on bare hardware.                                                                                                                                                                                                                                |

## Before you start

Two things from earlier are used all the time.

- **The program counter (B1-ARCH).** It holds the address of the next instruction; a jump overwrites it with another address.
- **Time units.** 1 µs = 1,000 ns, so 12 µs is 12,000 ns.

## The big picture

```mermaid
flowchart LR
    A["Many programs, one CPU and one memory"] --> B["Three jobs: virtualise, arbitrate, protect"]
    B --> C["Run programs directly, for speed"]
    C --> D["Problem 1: restricted operations"]
    C --> E["Problem 2: regaining control"]
    D --> F["User and kernel mode, system call"]
    E --> G["Timer interrupt, context switch"]
    F --> H["How to organise the kernel"]
    G --> H
```

**How to read this diagram.** Start at the left box. After "Run programs directly" it splits into the two problems of section 2: the upper branch is solved in section 3, the lower one in sections 4 to 6. Section 7 closes both.

**Three questions lead through the lecture.** What stops a program that runs directly on the CPU from misusing it? How does the kernel get the CPU back? What do these crossings cost?

**The whole lecture in a few sentences.** Programs run directly for speed. Privileged instructions fail in user mode, so a program can only ask through a system call, and a timer interrupt hands the CPU back so that the kernel can switch processes. Each crossing and switch has a measurable cost, and that cost shapes how kernels are built.

---

## 1. What problem does an operating system solve?

Picture a computer with no operating system. One program owns the processor, all of memory and every device. It can do anything — and so can every bug in it. Now ask for what we actually want from a computer and see what has to be invented:

| We want…                                                                                   | So someone must…                                                                        | The abstraction that results                                 |
| ------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| Many programs to run "at once" on a few CPUs                                               | Share the CPU by switching between programs fast enough that each seems to have its own | The **process** (a running program with its own virtual CPU) |
| Each program to think it has the memory to itself, and to be unable to touch anyone else's | Give each program a private range of addresses and translate them to real memory        | The **address space** (L07)                                  |
| Programs to store data that survives power-off, without knowing how a disk works           | Hide sectors, controllers and caches behind names                                       | The **file** (L09)                                           |
| One buggy or hostile program not to take the machine down                                  | Stop programs from doing dangerous things directly                                      | **Protection**: user mode versus kernel mode (Section 3)     |

So the operating system has three jobs. It **virtualises** physical resources into easier abstractions (CPU into processes, memory into address spaces, disks into files). It **arbitrates** between programs competing for those resources (who runs next, who gets memory). And it **protects** programs from one another and the machine from programs. The part of the operating system that does these jobs while holding full control of the hardware is the **kernel**; everything else (the shell, utilities, libraries) runs as ordinary programs.

## 2. The speed problem: why programs run directly on the CPU

The simplest way to keep control over a program would be to *interpret* it: the OS reads each instruction and decides whether to allow it. That is safe and hopelessly slow — interpretation costs tens to hundreds of times the speed of the hardware. So the opposite choice is made: the OS loads the program, jumps to its first instruction, and lets it run **directly on the processor at full speed**. That is called **direct execution**.

Direct execution creates two problems at once:

1. **Restricted operations.** If the program runs directly, what stops it from writing to the disk controller, reading another program's memory, or turning off interrupts?
2. **Regaining control.** If the program is running on the CPU, the OS is *not* running. How does the OS ever get the CPU back — to switch to another program, or to stop an infinite loop?

The solution has a name: **limited direct execution**. Programs run directly, but the hardware gives the OS two guarantees. The next two sections derive them.

## 3. Restricted operations: user mode, kernel mode and the trap

The processor itself enforces the limit. It runs in one of (at least) two **modes**:

- In **kernel mode** every instruction is allowed: programming devices, changing page tables, enabling and disabling interrupts.
- In **user mode** the dangerous, **privileged** instructions cause the hardware to stop the program and hand control to the kernel instead of executing them.

Ordinary programs run in user mode. But they still need to read files, send packets and start other programs, all of which require privileged operations. So the hardware provides one controlled door into the kernel: a special **trap instruction** (`syscall` on x86-64). Executing it does three things at once: it switches the CPU to kernel mode, saves enough of the program's state to resume it later, and jumps to an address the kernel chose — never an address the program chose. That last point is essential. At boot, while the kernel is the only thing running, it tells the hardware where its handlers are (the **trap table**; on x86-64 the `syscall` instruction itself takes its target from one special register that only kernel mode can write, and interrupts and exceptions use a table). A program can ask for a service by number, but it cannot choose where the kernel starts running, so it cannot jump into the middle of kernel code.

That door is the **system call**. A system call such as `read(fd, buf, n)` is: put the call number and arguments in registers, execute the trap, let the kernel check the arguments and do the work, return to user mode with a result. The detailed mechanics on Linux — the registers, the entry path, and the **vDSO**, a small piece of kernel-provided code mapped into every process so that a few calls (like reading the clock) need no kernel entry at all — are traced with real output in [I01 §3.5](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#35-system-call-mechanics-what-the-kernel-does-it-means). Read that section after this one.

```mermaid
sequenceDiagram
    participant P as Program (user mode)
    participant H as CPU hardware
    participant K as Kernel (kernel mode)
    Note over K: at boot: kernel installs its trap table
    P->>P: put call number and arguments in registers
    P->>H: execute the trap instruction (syscall)
    H->>H: switch to kernel mode, save user state
    H->>K: jump to the handler registered in the trap table
    K->>K: check arguments, do the privileged work
    K->>H: return-from-trap instruction
    H->>H: restore user state, switch to user mode
    H->>P: continue after the trap with the result in a register
```

**How to read this diagram.** Time runs downward. The note at the top is the part that makes everything safe: the kernel decides, once, where every trap will land. A program's request (left) goes through the hardware (middle), which changes the mode and jumps to the kernel's handler (right); the return path reverses both. The thing to notice is that the program never executes privileged code itself — it can only **ask**, and the hardware delivers the request to an address the kernel chose in advance.

### What a system call costs — measured

Crossing into the kernel and back is not free: the mode switch, saving and restoring state, and the kernel's own checks all take time. Compare three calls from Python ([`syscall_cost.py`](../labs/lab1/syscall_cost.py)): an empty Python function (never leaves user space), `os.getppid()` (a real system call), and reading the monotonic clock (served by the vDSO in user space).

**Predict before you read on.** Order the three from fastest to slowest, and guess whether the real system call costs closer to 10 times or to 1,000 times the empty function.


```text
python function call (no kernel):           33.0 ns per call
os.getppid()  (real system call):           298.8 ns per call
time.clock_gettime_ns (vDSO, user space):   129.8 ns per call
```

So the answer to the prediction is about 9 times the empty Python call, closer to 10 than to 1,000, because Python's own call overhead sits in both numbers. Subtract that overhead (the first line, about 33 ns, is roughly the price of making any call at all) and the real system call costs about **265 ns** more than staying in user space, while the vDSO clock read costs about 100 ns (part of which is the extra lambda wrapper in the benchmark) and never enters the kernel. A few hundred nanoseconds sounds small until you multiply: a program that makes a million tiny `read` calls spends a quarter of a second just crossing the boundary. This is why buffered I/O exists (one `read` of 64 KiB instead of 65,536 reads of one byte), and why the vDSO exists for the calls programs make most often.

---

🔬 **Section Challenge — The boundary**

**Challenge 1 (Reasoning):** A program in user mode executes an instruction that disables interrupts. What happens, and why must the hardware — not the operating system's code — enforce this?

<details><summary>Answer</summary>

Disabling interrupts is a privileged instruction, so in user mode the processor does not execute it; it raises an exception (a trap caused by the faulting instruction) and transfers control to the kernel, which typically kills the program. It must be the hardware because when the program is running directly on the CPU, **no operating-system code is running** to inspect its instructions — that is the whole point of direct execution. The only thing present at that moment is the processor, so the processor has to refuse.

</details>

**Challenge 2 (Calculation):** Using the measurement above, estimate how long a program spends crossing the user–kernel boundary if it reads a 100 MB file one byte at a time with `read(fd, buf, 1)`, and how long if it reads 64 KiB at a time.

<details><summary>Answer</summary>

One byte at a time is 100 × 10⁶ system calls; at roughly 265 ns of crossing overhead each, that is about **26.5 s** spent just on the boundary. With 64 KiB reads it is 100 × 10⁶ / 65,536 ≈ 1,526 calls, about **0.4 ms** of overhead. The data copied is the same; the difference is entirely the number of trips into the kernel. This is why the standard libraries buffer I/O and why "read in large blocks" is the first performance rule for file handling.

</details>

---

## 4. Regaining control: the timer interrupt

The trap solves the first problem only for programs that *want* the kernel. A program stuck in `while True: pass` never makes a system call, so the kernel never runs. Two designs are possible:

- **Cooperative**: trust programs to call the OS (or yield) regularly. Early personal-computer systems worked this way, and one misbehaving program could freeze the whole machine.
- **Preemptive**: a hardware **timer** raises an **interrupt** at regular intervals (typically every few milliseconds). An interrupt, like a trap, switches to kernel mode and jumps to a handler the kernel registered at boot. The kernel then decides: let the program continue, or switch to another one. The kernel starts the timer at boot, and only kernel mode can stop it.

All modern general-purpose systems are preemptive. You can see it happen. A busy loop pinned to one CPU counts how many times the kernel took the CPU away from it (*involuntary* context switches, read from `/proc/self/status`), first alone and then sharing the CPU with a second busy loop ([`preempt.py`](../labs/lab1/preempt.py)):

```text
  alone: voluntary    0, involuntary    1  (2 s busy loop on CPU 3)
 shared: voluntary    0, involuntary  247  (2 s busy loop on CPU 3)
```

Alone, the loop was interrupted by timer ticks but almost never *switched out*: there was nobody else to run, so the kernel let it continue. Sharing the CPU, it was switched out **247 times in two seconds** — about every 8 ms — so that its rival got its turn. Neither program asked; the timer interrupt and the scheduler (L06) did it. "Voluntary" stays at 0 because a busy loop never waits for anything; a program that blocks on I/O gives the CPU up voluntarily.

```mermaid
sequenceDiagram
    participant A as Process A (user mode)
    participant K as Kernel
    participant B as Process B (user mode)
    Note over K: boot: install trap table, start the timer
    A->>A: runs directly on the CPU
    Note over A,K: timer interrupt (A did not ask)
    A->>K: hardware saves A's registers, enters kernel mode
    K->>K: scheduler decides B should run
    K->>K: context switch: save A's state, load B's state
    K->>B: return-from-trap into B
    B->>B: runs directly on the CPU
    Note over B,K: next timer interrupt, and so on
```

**How to read this diagram.** Follow the CPU from top to bottom. Process A runs directly until the timer fires; the interrupt forces the CPU into the kernel no matter what A was doing. The kernel's scheduler picks B, swaps the saved state of A for the saved state of B, and returns from the interrupt — but into B, not A. The thing to notice is the line in the middle: **the return lands in a different process than the one that was interrupted**. That single trick, switching saved states while in the kernel, is how one CPU runs many programs.

## 5. Traps, exceptions and interrupts

Three kinds of event enter the kernel. They use the same mechanism (switch mode, save state, jump to a registered handler) but differ in who causes them:

| Event | Caused by | Synchronous with the program? | Examples |
| --- | --- | --- | --- |
| **Trap (system call)** | The program, on purpose | Yes | `read`, `write`, `fork`, `execve` |
| **Exception (fault)** | The program, by accident or because it needs help | Yes — a specific instruction caused it | Division by zero, an illegal or privileged instruction, a **page fault** (the page is not in memory yet — L08) |
| **Interrupt** | A device or the timer | No — it can arrive between any two instructions | Timer tick, a network packet arrived, a disk read finished |

The page fault is the interesting case of the middle row: it is not an error at all in most cases. The kernel uses it on purpose to load memory lazily, which L08 measures.

## 6. The context switch

To switch from A to B the kernel saves everything the CPU holds for A — the general-purpose registers, the program counter, the stack pointer, the processor status — into a kernel structure for A, and loads B's saved values. If B lives in a different address space (a different process rather than a thread of the same process), the kernel also switches the active page tables, which can make memory translations that were cached for A useless for B (L07).

How expensive is that? A direct measurement isolates it poorly from Python, but a standard trick estimates it: two processes bounce one byte back and forth through two pipes, so every round trip forces each process to block and the other to run ([`pingpong.py`](../labs/lab1/pingpong.py)):

```text
round trip: 12.22 us  (both on CPU 0)
round trip: 77.73 us  (CPUs 0-1)
round trip: 146.97 us  (no pinning)
```

With both processes forced onto one CPU, a round trip took about **12 µs**; it includes four system calls (two writes, two reads), two context switches and Python's own overhead, so a single switch here costs at most a few microseconds. The surprise is the other two lines: letting the processes run on *different* CPUs made the round trip **6 to 12 times slower** (the unpinned figure varies most: later reruns gave 73 to 82 µs, about 6 to 7 times). Waking a sleeping process on another CPU means sending an inter-processor interrupt and possibly waiting for that CPU to leave a low-power idle state, and inside WSL2's virtual machine each of those is more expensive still. (These cross-CPU numbers are specific to this virtualised machine and were not repeated on bare hardware.) The general lesson holds everywhere: **a context switch costs microseconds, over a hundred times a Python function call**, and its indirect costs (cold caches and translation caches) can exceed the direct ones. It is one reason threads (L03), event loops and careful scheduling matter.

---

🔬 **Section Challenge — Control and switching**

**Challenge 3 (Debug):** On an old cooperative system, one program with an infinite loop freezes the whole computer; on Linux the same program only makes its own window unresponsive. Explain the difference using the measurement in Section 4.

<details><summary>Answer</summary>

In a cooperative system the OS regains the CPU only when a program yields or makes a system call; an infinite loop does neither, so the OS never runs again and nothing else can be scheduled. Linux is preemptive: the hardware timer interrupts the loop every few milliseconds regardless of what it is doing, entering the kernel, whose scheduler can switch to other programs. The measurement shows exactly this: a busy loop that never asks for anything was switched out 247 times in two seconds when another program needed the CPU. The loop still burns its share of CPU, but it cannot keep the others from running.

</details>

**Challenge 4 (Reasoning):** Why does the kernel, and not the hardware alone, decide which process runs after a timer interrupt, and what would go wrong if a user program could reprogram the timer?

<details><summary>Answer</summary>

The hardware only guarantees that control *returns to the kernel*; the choice of what runs next is policy (fairness, priorities, response time), which belongs in software where it can be changed and tuned (L06). If a user program could reprogram or stop the timer, it could prevent the kernel from ever regaining the CPU, recreating the cooperative-system failure — which is why programming the timer is a privileged operation available only in kernel mode.

</details>

---

## 7. How the kernel is organised

Where does all this code live? Two classic designs trade speed against fault isolation:

| Design | What runs in kernel mode | Strength | Risk |
| --- | --- | --- | --- |
| **Monolithic kernel** | Scheduling, memory management, file systems, network stack, device drivers | Fast: subsystems call each other directly | A bug in any part, including a driver, can crash or compromise the whole system |
| **Microkernel** | Only the minimum: address spaces, threads, message passing; file systems and drivers run as user-mode servers | A crashed driver can be restarted; less code with full privilege | Every service request becomes messages between processes, which costs context switches (Section 6) |
| **Hybrid** | A monolithic core with some services moved out | A compromise chosen case by case | Inherits some of both |

Linux is monolithic, with **loadable modules** so that drivers can be added to the running kernel; once loaded they still run with full kernel privilege. That is why a faulty driver can bring a Linux machine down, and why some security-critical and embedded systems choose microkernels and pay the messaging cost.

```mermaid
flowchart TD
    subgraph Mono["Monolithic kernel (Linux)"]
        U1["Applications (user mode)"] -->|"system calls"| K1["One kernel: scheduler, memory, file systems, network, drivers (kernel mode)"]
    end
    subgraph Micro["Microkernel"]
        U2["Applications (user mode)"] -->|"messages"| S2["File server, network server, drivers (user mode)"]
        S2 -->|"messages"| K2["Small kernel: address spaces, threads, IPC (kernel mode)"]
        U2 -->|"messages"| K2
    end
```

**How to read this diagram.** On the left, an application makes one system call and the request is handled entirely inside one big privileged program. On the right, the same request travels as messages from the application to a user-mode server (say, the file system), which in turn asks the small kernel for what it needs. Count the boundary crossings: one on the left, several on the right. The thing to notice is what each design puts in the privileged box: everything (fast, but every bug is a kernel bug) or almost nothing (safer, but every service costs extra switches).

## 8. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| A program is slow although its algorithm is fine; CPU time is mostly "system" | Very many tiny system calls (one-byte reads and writes, a `stat` per file in a hot loop) | `strace -c` counts calls by type; `time` shows high `sys` | Buffer I/O; batch operations; cache results |
| Latency jumps when a service is moved to a bigger machine | Work and wake-ups bounce between CPUs | Measure with and without CPU pinning, as in Section 6 | Pin or co-locate tightly coupled processes; reduce cross-thread hand-offs |
| A busy program makes the whole machine feel slow | It competes for the CPU and is preempted constantly | `/proc/PID/status` shows rising involuntary switches; `top` shows 100% use | Lower its priority (L06), limit it with a cgroup (L12), or fix the busy wait |
| The machine crashes after installing a driver | Kernel-mode code fault in a module | Kernel log (`dmesg`) shows the module in the trace | Update or remove the module; prefer in-tree, well-tested drivers |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A system call is a function call into a library." | It changes the CPU's mode, which a library call does not (section 3). |
| "A program interrupted by the timer was stopped." | The kernel often returns straight to it (section 4). |
| "Processes on different CPUs answer each other faster." | The ping-pong of section 6 got slower. |
| "A loadable module runs outside the kernel, so its bugs are contained." | It runs with full kernel privilege (section 7). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Privileged instruction** | an instruction only kernel mode may execute |
| **Trap table** | the handler addresses the kernel installs at boot |
| **vDSO** | kernel code mapped into each process; a few calls need no kernel entry |
| **Preemptive** | the kernel can take the CPU without the program's consent |
| **Involuntary switch** | a switch forced on a running process |
| **Loadable module** | a driver added to a running kernel |

## 9. The lecture on one page

- The OS **virtualises**, **arbitrates** and **protects**.
- Programs run directly; the system call is the only door a program opens on purpose, about 265 ns here, so I/O is buffered.
- The timer gives the CPU back: 247 forced switches in 2 s for a busy loop with a rival.
- Traps, exceptions and interrupts differ in who causes them and in being synchronous or not.
- A context switch costs microseconds; monolithic kernels are fast and fragile, microkernels pay in messages.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in parentheses.

1. Label each event trap, exception or interrupt, and synchronous or not: (a) integer division by zero; (b) a packet arrives; (c) a call to `write`; (d) a disk finishes a read. (5)
2. A program calls `time.sleep(0.01)` 100 times. Predict the change in its voluntary and involuntary switch counts. (4)
3. A ping-pong round trip takes 12.22 µs on one CPU and has four system calls at 298.8 ns each plus two context switches. What is the most one switch can cost? (6)
4. A microkernel read goes application, file server, disk-driver server and back, with one switch per message on one CPU. How many switches is that, and how many on a monolithic kernel? (7)

<details><summary>Answers with reasons</summary>

1. (a) Exception, synchronous: that instruction caused it. (b) Interrupt, not synchronous. (c) Trap, synchronous: asked for on purpose. (d) Interrupt, not synchronous.
2. About 100 voluntary and about 0 involuntary (measured: 100 and 0 on three runs). Each sleep gives the CPU up by choice, so the timer has nothing to take.
3. 4 × 0.2988 = 1.195 µs for the calls, so two switches and Python's work share 11.025 µs, and one switch costs at most 5.51 µs.
4. Four: to the file server, to the driver server, back, back. A monolithic kernel makes none for these crossings: the file system and driver are function calls inside one system call. (A read that misses the page cache still blocks the process, which costs a switch away and back in both designs.)

</details>

If all four are right, do [Lab 1](../labs/LAB1_A_Mini_Shell.md).

**Next:** L02 follows one process from `fork` to `exit`, and builds the pieces you need for Lab 1's shell.

## Reading

- OSTEP Ch 2 *Introduction* and Ch 6 *Direct Execution* (chapter titles as listed on the OSTEP page, version 1.10).
- [I01 §3.5 — System-call mechanics](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#35-system-call-mechanics-what-the-kernel-does-it-means) for the Linux entry path, traced with real output.
