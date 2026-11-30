> **Navigation**: [← B3-OS syllabus](../README.md) · Week 12 · Lecture: [L12 Isolation](../lectures/L12_Isolation_Virtual_Machines_And_Containers.md) · Lab: [Lab 7](../labs/LAB7_A_Container_By_Hand.md)

# Exercise Sheet 6 — Isolation: Virtual Machines and Containers

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md)) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit. Answers about user-ID mapping were checked by running the Lab 7 reference container on the reference machine.

---

## Exercise 1 ★ — Which namespace? (outcome 10)

For each observation inside a container, name the namespace responsible: (a) `ps` shows the application as PID 1; (b) `hostname` prints `web-7`; (c) `ip link` shows only `lo` and `eth0` with an address the host does not have; (d) `id -u` prints 0 but the process cannot read the host's `/etc/shadow`; (e) `mount` lists an overlay root file system the host does not see mounted.

<details><summary>Solution</summary>

(a) **PID** namespace. (b) **UTS** namespace. (c) **Network** namespace (the runtime created a virtual interface for it). (d) **User** namespace: uid 0 inside is mapped to an unprivileged uid outside, and the host's files are checked against the mapped ID. (e) **Mount** namespace.

**Grading.** Full: five correct. Partial: four. None: names "cgroup" for any of (a)–(e) — cgroups limit consumption; they do not change what is visible.

</details>

## Exercise 2 ★ — Where is the boundary? (outcome 10)

Fill in for a VM and for a container: (a) which kernel runs the tenant's system calls; (b) can the tenant run a different operating system; (c) what an attacker must break to reach other tenants; (d) typical start-up time order of magnitude (use L12's measurements).

<details><summary>Solution</summary>

| | Virtual machine | Container |
| --- | --- | --- |
| (a) Kernel | The tenant's own guest kernel | The one shared host kernel |
| (b) Different OS | Yes | No (same kernel; different user-space distribution is fine) |
| (c) To reach others | Escape the guest kernel **and** the hypervisor's virtual hardware | Exploit the shared kernel through its system-call interface (minus what seccomp and capabilities remove) |
| (d) Start-up | Booting a kernel: seconds for a general-purpose VM (much less for purpose-built microVMs; not measured here) | Like starting a process: five fresh namespaces added under 3 ms in L12 |

**Grading.** Full: all four rows right. Partial: three. None: says containers run their own kernel.

</details>

## Exercise 3 ★★ — Trap and emulate (outcome 10)

A guest kernel running under a classic trap-and-emulate hypervisor executes the instruction that disables interrupts, then a few thousand ordinary instructions, then the instruction that re-enables interrupts. Trace what the hardware and the hypervisor do at each step, and say what would go wrong if the disable instruction did not trap.

<details><summary>Solution</summary>

The guest kernel actually runs in user mode (or, with hardware virtualisation, in a guest mode that exits on such operations). (1) **Disable**: the privileged instruction traps to the hypervisor, which records "guest interrupts disabled" in the guest's *virtual* CPU state — real interrupts stay enabled so the hypervisor keeps control — and resumes the guest. (2) The **ordinary instructions** run directly at full speed; if a real interrupt arrives meanwhile, the hypervisor handles it and holds any interrupt destined for this guest until the guest's virtual flag allows it. (3) **Enable**: traps again; the hypervisor updates the virtual flag and delivers any pending virtual interrupts. If the disable instruction did *not* trap, it would either really disable interrupts — the hypervisor could lose control of the CPU — or silently do nothing, so the guest would believe interrupts were off while it is still being interrupted, breaking its critical sections.

**Grading.** Full: virtual versus real interrupt state, direct execution of ordinary instructions, the failure case. Partial: trap and emulate described, failure case missing. None: says the hypervisor interprets every instruction.

</details>

## Exercise 4 ★★ — The cost of two translations (outcome 10)

With nested paging, a TLB miss in a guest with *n* levels of page tables, on a host with *m* levels, needs in the worst case (n + 1)(m + 1) − 1 memory accesses. (a) Explain where the formula comes from. (b) Evaluate it for n = m = 4 and for n = 4, m = 5. (c) Why do huge pages help more inside a VM than outside?

<details><summary>Solution</summary>

(a) Each of the guest's *n* page-table entries lives at a guest-physical address, so reading it costs a host walk of *m* accesses plus the read itself: n(m + 1). After the guest walk, the data's own guest-physical address needs one more host walk of *m*: total n(m + 1) + m = (n + 1)(m + 1) − 1. (b) 4 and 4: 5 × 5 − 1 = **24** (against 4 natively). 4 and 5: 5 × 6 − 1 = **29**. (c) A huge page removes a level from the walk *and* lets one TLB entry cover much more memory; inside a VM every level removed saves a whole host walk, so the saving is multiplied.

**Grading.** Full: derivation, both values, the multiplication argument. Partial: values right, derivation missing. None: adds the levels (8) instead of multiplying.

</details>

## Exercise 5 ★★ — Who owns this file? (outcome 10)

A container runs with `uid_map` set to `0 1000 1` (uid 0 inside = uid 1000 outside; nothing else mapped). Predict, then explain: (a) how a host file owned by uid 1000 appears inside; (b) how the host's `/etc/shadow` (owned by uid 0) appears inside; (c) who owns, *on the host*, a file that the container's root creates in a shared directory.

<details><summary>Solution</summary>

Running the Lab 7 reference container gave exactly these results. (a) It appears owned by **0**: the mapping translates host uid 1000 to 0 inside. (b) It appears owned by **65534** (the "overflow" ID, shown as `nobody`): host uid 0 is not mapped into the namespace, so the kernel displays it with the overflow ID, and the container's root has no owner rights over it. (c) The file is owned on the host by **1000**: the kernel stores the real, mapped ID on disk. This is why a container's root can freely manage files that belong to the mapped user and cannot touch the host's root-owned files.

**Grading.** Full: 0, 65534 (or "nobody", unmapped), 1000, with the mapping explained. Partial: two of three. None: says the container's root owns everything it sees.

</details>

## Exercise 6 ★★ — Predicting behaviour at the limit (outcome 10)

(a) A container has `memory.max` = 64 MiB. Its process holds 50 MiB of heap and has read 30 MiB of files, which sit in the page cache charged to the same cgroup. Does the OOM killer act? (b) A container has `cpu.max` = `100000 100000` (one CPU's worth per 100 ms period) on a 4-core host, and its 4 threads each become busy at the start of a period. When do they run, and what latency does a request arriving just after they start see in the worst case?

<details><summary>Solution</summary>

(a) **No**, not as long as reclaim succeeds. Total use (80 MiB) is above the limit, but 30 MiB of it is clean page cache, which the kernel can drop. It reclaims from this cgroup first, bringing usage back under 64 MiB without killing anything. The OOM killer acts only if anonymous memory (the heap) alone would exceed what reclaim can free — for example if the heap grew past about 64 MiB with no swap allowed (L08, L12 Section 3.4).

(b) The 4 threads run in parallel on 4 cores and use up the 100 ms of quota in **25 ms** of wall time; the whole group is then throttled for the remaining **75 ms** of the period. A request that arrives just after the burst begins can wait up to about 75 ms before any thread of the group runs again, even though the container's *average* CPU use may be far below its limit. This is the throttling effect L06 discusses for Kubernetes CPU limits.

**Grading.** Full: reclaim of page cache before OOM; 25 ms run, 75 ms throttled, latency up to ~75 ms. Partial: one part right. None: (a) "yes, it is over the limit"; (b) "each thread gets 25%".

</details>

## Exercise 7 ★★★ — PID 1 inside a container (outcome 10; uses L02)

A container's PID 1 is a Python web server with no signal handlers. An orchestrator stops it by sending SIGTERM, waits 30 seconds, then sends SIGKILL. (a) What happens to the SIGTERM, and why is PID 1 special? (b) What exit status does the orchestrator see, and how long does the stop take? (c) Give two fixes.

<details><summary>Solution</summary>

(a) Inside its PID namespace the process is PID 1, and the kernel does **not** apply default "terminate" actions for signals sent to a namespace's init from within that namespace unless the process installed a handler — a protection so that init is not killed by accident. (Signals sent from the parent namespace get the same treatment except SIGKILL and SIGSTOP.) With no handler, SIGTERM is effectively ignored; L02 and I01 [§3.11](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#311-pid-1-the-process-the-kernel-treats-differently) show this behaviour. (b) Nothing happens for **30 seconds**; then SIGKILL, which cannot be ignored, ends it: status **137** (128 + 9), with no graceful shutdown — in-flight requests are dropped and every stop takes the full grace period. (c) Install a SIGTERM handler that drains requests and exits (then the orchestrator sees 143, or 0 if the handler exits cleanly), or run a minimal init as PID 1 that forwards signals to the server and reaps children.

**Grading.** Full: PID-1 signal rule, 30 s delay, 137, both fixes. Partial: knows it is ignored but not why, or one fix. None: says SIGTERM kills it immediately.

</details>

## Exercise 8 ★★★ — Choose the isolation (outcome 10)

Choose a VM, a container, or a microVM/sandboxed runtime for each case, and justify it in two sentences by **threat first**, then cost: (a) 60 internal microservices of one company, deployed many times a day; (b) a public service that runs code uploaded by anonymous users; (c) a legacy application that needs an older kernel module; (d) millions of short-lived functions per hour from many customers.

<details><summary>Solution</summary>

(a) **Containers** (with user namespaces, dropped capabilities, seccomp and cgroup limits). The workloads are cooperating code from one organisation, so the shared-kernel boundary is acceptable, and process-like start-up and density suit frequent deploys. (b) **A VM or a sandboxed runtime per tenant**: the code is actively hostile, so the full system-call interface of a shared kernel is too large an attack surface; accept the higher start-up cost or keep pools of ready sandboxes. (c) **A VM**: a container cannot load a different or older kernel module into the shared kernel, and doing so would affect every other container on the host. (d) **MicroVMs or a user-space-kernel sandbox**: the code is untrusted (many customers) *and* start-up time matters at that scale, which is exactly the trade these designs make — VM-strength isolation with start-up much closer to containers.

**Grading.** Full: four choices with a threat-based reason and a cost note. Partial: right choices, reasons only about speed. None: containers for (b) without additional sandboxing.

</details>

---

**Self-check before the exam.** You should be able to do Exercises 4, 5 and 6 in under 10 minutes each without looking at the solutions.
