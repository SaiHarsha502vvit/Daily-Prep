> **Navigation**: [← B3-OS syllabus](../README.md) · Week 12 · Previous: [L11](L11_IO_Devices_Interrupts_And_Storage.md) · Lab: [Lab 7](../labs/LAB7_A_Container_By_Hand.md) · Exercises: [Sheet 6](../exercises/SHEET6_Isolation.md)

# L12 — Isolation: Virtual Machines and Containers

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) state the isolation problem and the three things a tenant must not be able to do to another; (2) explain how a hypervisor runs an unmodified operating system — trap-and-emulate, hardware virtualisation, nested page tables, paravirtual I/O; (3) build an isolated environment from Linux namespaces and show what each namespace changes; (4) limit its resources with cgroups and predict what happens at the limit; (5) explain why "root in a container" is not root on the host when user namespaces are used, and what is shared with the host either way; (6) choose between a virtual machine, a container and a sandboxed runtime for a given threat and workload. |
| **Prerequisites** | L01 (privileged instructions, traps), L02 (processes, `fork`/`exec`, PID 1), L07–L08 (page tables, memory limits), L09 (file systems) |
| **Reading** | OSTEP appendix *Virtual Machines* (unnumbered on the OSTEP page) |
| **Why this matters** | A process started in five fresh namespaces took 3.72 ms against 1.02 ms for a plain one, and inside it a shell saw PID 1, uid 0 and its own hostname while the host still saw uid 1000 (sections 3.1 and 3.6). The kernel was the same one. A 200 MiB allocation inside a 64 MiB group was killed with status 137 and nothing else was killed (section 3.4). This lecture shows what a container really is, what a virtual machine does differently, and which one fits which threat. |
| **Time and route** | 2 hours lecture, 3 hours reading. Core path: sections 1, 3 and 4. Deep dive: how a hypervisor works (section 2) and the layers and filters of section 3.5. Practice: five challenges, the self-test, then [Lab 7](../labs/LAB7_A_Container_By_Hand.md). |
| **Verified on** | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3, as an ordinary user (uid 1000, no `sudo`). WSL2 is itself a virtual machine (`systemd-detect-virt` prints `wsl`; the CPU flags include `hypervisor`), so this lecture's container experiments run inside a VM. The scripts are in [`../labs/lab7/`](../labs/lab7/); the container is the reference solution printed in [Lab 7](../labs/LAB7_A_Container_By_Hand.md). Process counts, namespace numbers, request counts and timings vary from run to run; the exit statuses, user IDs and kernel version do not. |

---

## Before you start

- **Privileged instructions and traps (L01).** Some instructions work only in kernel mode; in user mode they trap into the kernel.
- **`fork`, PID 1 and exit status (L02).** A process killed by signal n shows status 128 + n; PID 1 is the process that must reap orphans.
- **Page tables and the TLB (L07).** A TLB miss makes the hardware walk the page tables.
- **Memory limits (L08).** A cgroup has `memory.max`, and `memory.events` counts what happened at the limit: `max` the times it was hit, `oom_kill` the kills.

## The big picture

```mermaid
flowchart LR
    A["1. A tenant must not see, disturb or escape another"] --> B["2. VM: own kernel on virtual hardware"]
    A --> C["3. Container: one kernel, private views"]
    C --> D["Namespaces: what it sees"]
    C --> E["Cgroups: what it uses"]
    B --> F["4. Choose by threat first"]
    C --> F
```

**How to read this diagram.** Start at the left box. Sections 2 and 3 are the two designs, and section 3 has two halves: namespaces (what a process sees) and cgroups (what it uses). Section 4 chooses between the designs.

**Three questions lead through the lecture.** What must isolation stop? How does a hypervisor run an unmodified kernel? If the kernel has no "container" object, what is one, and when is it not enough?

**The whole lecture in a few sentences.** Isolation must stop a tenant from seeing, disturbing or escaping to another. A virtual machine gives each tenant its own kernel on virtual hardware: a narrow boundary, but start-up is a boot. A container is an ordinary process with private namespaces and a cgroup limit on the one shared kernel: it starts in milliseconds but exposes the whole system-call interface. Choose by threat first.

---

## 1. The problem: many tenants, one machine

A company runs a payments service and an untrusted batch job from a customer on the same server. Or a CI system runs builds from a thousand repositories on a shared fleet. In every such case we need each workload — each **tenant** — to be unable to:

1. **See** the others: their processes, files, network traffic, secrets.
2. **Interfere** with the others: kill them, change their files, take all the CPU or memory.
3. **Escape**: gain control of the machine itself, from which it could do 1 and 2 to everyone.

The process abstraction (L02) already gives some of this: separate address spaces (L07) and per-user permissions. It is not enough. Processes of one user see each other in `ps`, share one file-system tree, one network stack, one hostname, and one pool of CPU and memory; a single privilege bug turns one compromised process into a compromised machine. Two designs extend isolation further, and they draw the boundary in different places:

- A **virtual machine** gives each tenant its *own operating-system kernel*, running on virtual hardware provided by a **hypervisor** (the program that creates and runs virtual machines). The boundary is the virtual hardware.
- A **container** gives each tenant a *private view* of the one shared kernel — its own process list, file tree, network, hostname — plus limits on what it may consume. The boundary is the kernel's system-call interface.

```mermaid
flowchart TD
    subgraph VM["Virtual machines"]
        A1["App A"] --> GA["Guest kernel A"]
        B1["App B"] --> GB["Guest kernel B"]
        GA --> H["Hypervisor"]
        GB --> H
        H --> HW1["Hardware"]
    end
    subgraph CT["Containers"]
        A2["App A (own namespaces, cgroup)"] --> K["One shared host kernel"]
        B2["App B (own namespaces, cgroup)"] --> K
        K --> HW2["Hardware"]
    end
```

**How to read this diagram.** On the left each application talks to its *own* kernel, and the kernels talk to a hypervisor that owns the real hardware; a tenant who compromises its kernel still has to break out of the virtual hardware. On the right both applications make system calls into the *same* kernel, which keeps their views separate. The thing to notice is the line each design defends: on the left, the virtual hardware the hypervisor presents; on the right, the whole system-call interface of a full kernel. The first is usually the smaller **attack surface** (the part of a system an attacker can reach), which is the main reason the two are not interchangeable; emulated devices have had bugs of their own.

## 2. Virtual machines: running a kernel as a guest

### 2.1 Trap and emulate

A guest kernel expects to run in kernel mode: it disables interrupts, loads page tables, talks to devices. The hypervisor cannot let it really do those things. The classic solution follows directly from L01: run the guest kernel in **user mode**. Every privileged instruction it executes then traps (L01, Section 3), the trap lands in the hypervisor, and the hypervisor **emulates** the instruction's effect on the guest's *virtual* machine state — its virtual interrupt flag, its virtual page tables — and returns. Ordinary instructions still run directly on the CPU at full speed. This is limited direct execution one level up.

Trap-and-emulate works only if **every instruction that touches privileged state traps** when executed in user mode; Popek and Goldberg stated this requirement in 1974. The original x86 did not meet it: a few instructions behaved differently in user mode without trapping (silently ignoring part of their effect). Early x86 hypervisors worked around that with *binary translation* — rewriting the guest kernel's problematic instructions on the fly — and with *paravirtualisation*, modifying the guest kernel to call the hypervisor directly. From the mid-2000s, Intel and AMD added **hardware virtualisation** extensions (VT-x, AMD-V): a separate CPU mode for guests in which the privileged operations the hypervisor chooses exit to it cleanly (a *VM exit*) and the rest run directly, so the guest kernel no longer has to run in user mode. That made unmodified guests easy and fast.

### 2.2 Memory: two translations

A guest kernel manages its own page tables (L07), mapping guest-virtual to what it believes are physical addresses. Those "physical" addresses are really the hypervisor's to place. So every guest memory access needs **two** translations: guest-virtual → guest-physical (the guest's tables) → host-physical (the hypervisor's tables). Early hypervisors kept *shadow page tables* that combined both and had to trap whenever the guest changed its tables. Modern CPUs walk both levels in hardware (**nested** or **extended page tables**). The price is a longer page-table walk on every TLB miss — another reason the TLB (L07) matters even more inside a VM.

### 2.3 Devices: emulate, paravirtualise or pass through

| Approach | How | Cost and trade-off |
| --- | --- | --- |
| **Emulation** | The hypervisor pretends to be a real, well-known device; every register access traps | Works with unmodified guests; slow (many traps per operation) |
| **Paravirtual devices** (for example virtio) | The guest runs a driver that knows it is virtualised and exchanges batches of requests through shared memory | Fast; needs the guest driver |
| **Passthrough** | A real device (or a slice of one) is given directly to the guest | Near-native speed; the device is tied to one guest, which complicates migration |

### 2.4 What you are running right now

The machine these examples ran on is itself a guest. WSL2 runs a real Linux kernel in a lightweight virtual machine on Windows' hypervisor:

```text
virt=wsl
hypervisor flag lines: 12
host: 6.6.87.2-microsoft-standard-WSL2
```

Every one of the 12 logical CPUs reports the `hypervisor` flag, and the kernel version string is Microsoft's WSL2 build. This fits what L01 saw, that waking a process on another CPU cost more here than expected on bare hardware: some operations that are one instruction natively can become exits to the hypervisor (not traced here).

---

🔬 **Section Challenge — Virtual machines**

**Challenge 1 (Reasoning):** Explain why running a guest kernel in user mode is the starting point of virtualisation, using L01's two guarantees, and what goes wrong if one privileged instruction does not trap in user mode.

<details><summary>Answer</summary>

Limited direct execution gives the kernel control because privileged instructions trap in user mode and the timer interrupt returns control. If the hypervisor runs the guest kernel in user mode, the same two guarantees now work *for the hypervisor*: each privileged operation the guest attempts traps to the hypervisor, which emulates it on the guest's virtual state, and the timer lets the hypervisor share the CPU between guests. If some instruction that reads or changes privileged state does *not* trap, it executes against the real machine state (or silently does something different), so the guest sees the wrong result or affects the host, and the hypervisor never gets the chance to emulate it — the classic reason the original x86 needed binary translation until hardware virtualisation arrived.

</details>

**Challenge 2 (Calculation):** A TLB miss costs a walk of 4 page-table levels natively. Inside a VM with nested paging, each of the guest's 4 page-table accesses is itself a guest-physical address that must be translated through the host's 4 levels. Estimate the number of memory accesses for one guest TLB miss in the worst case, and say what this implies for workloads with poor locality.

<details><summary>Answer</summary>

Each of the guest's 4 page-table entries must be fetched, and each fetch first needs the host's 4-level walk to find where that entry lives: 4 × (4 + 1) = 20 accesses, plus a final host walk (4) for the data's own guest-physical address: about **24 memory accesses** in the worst case, against 4 natively. Real hardware caches parts of both walks, so it is usually much less, but workloads with poor locality (large random-access data sets) pay noticeably more for TLB misses inside a VM. Huge pages, which cut the number of levels and raise TLB reach (L07), help inside VMs even more than outside.

</details>

---

## 3. Containers: one kernel, private views

### 3.1 Derive it: what does a process need to stop seeing?

Start from an ordinary process and list everything it shares with every other process on the host, then ask the kernel for a private copy of each. Linux provides exactly such private copies, called **namespaces**; each one virtualises one kind of name:

| Namespace | What becomes private | What a process inside sees |
| --- | --- | --- |
| **PID** | Process IDs | Its own process tree, starting at PID 1 |
| **Mount** | The list of mounts | Its own file-system tree (with a private `/proc`, and typically a different root) |
| **Network** | Interfaces, addresses, routes, firewall rules, ports | Only its own interfaces — at first just `lo` |
| **UTS** | Hostname and domain name | Its own hostname |
| **IPC** | System V IPC and POSIX message queues | Its own |
| **User** | User and group IDs | Its own ID space, in which it can be uid 0 |
| **Cgroup** | The view of the cgroup tree | Its own cgroup as the root |
| **Time** | Some clocks (boot time, monotonic offsets) | Its own offsets |

A **container** is an ordinary process started in a fresh set of namespaces, usually with a different root file system and a resource limit. There is no "container" object in the kernel. You can prove it by building one with a few system calls — which is exactly what Lab 7 does. The lab's reference implementation calls `unshare` for user, mount, UTS, network and PID namespaces, writes a user-ID mapping, forks the first process of the new PID namespace, mounts a fresh `/proc` there and `exec`s the command. **Predict before you read on.** Inside the lab's container, which of these will differ from the host: the process count, the hostname, the user ID, the kernel version? Run it and look inside:

```text
pid inside: 1
hostname: box1
uid inside: 0
processes visible: 4
exit=0  | host: hostname Sai-Harsha, processes visible on host: 34, my uid 1000
```

The shell inside believes it is **PID 1** on a machine called `box1`, running as **root**, with only a handful of processes in existence (the shell and the commands it started: 4 as Lab 7's checker counts them, 3 for the plain one-liner of its Step 4). Outside, the host still has its own hostname, 34 processes and the same unprivileged user. Each namespace really is new — compare the namespace identifiers the kernel reports for the host and for the container:

```text
pid   host pid:[4026532222]  container pid:[4026532294]
net   host net:[4026531840]  container net:[4026532356]
uts   host uts:[4026532221]  container uts:[4026532266]
mnt   host mnt:[4026532220]  container mnt:[4026532232]
user  host user:[4026531837]  container user:[4026532227]
```

Of the four things you predicted, three differ, and the fourth, the kernel version, does not. It is the **same kernel**:

```text
host: 6.6.87.2-microsoft-standard-WSL2
container: 6.6.87.2-microsoft-standard-WSL2
```

That last line is the central difference from a VM in one fact. A container cannot run a different kernel, and a kernel vulnerability reachable through a system call is reachable from every container on the host.

```mermaid
sequenceDiagram
    participant P as Launcher (ordinary user)
    participant K as Kernel
    participant I as First process in the new PID namespace
    P->>K: fork (child will become the container)
    P->>K: unshare user, mount, UTS, network, PID namespaces
    P->>K: write uid_map and gid_map (0 inside = my uid outside)
    P->>K: sethostname("box1") in the new UTS namespace
    P->>K: fork again
    K-->>I: this child is PID 1 of the new PID namespace
    I->>K: mount a fresh proc on /proc
    I->>K: execve the command
    Note over I: the command sees PID 1, hostname box1, uid 0, only lo
```

**How to read this diagram.** Read it top to bottom; every arrow is an ordinary system call made by an unprivileged process. The launcher first asks for new namespaces and maps its own user ID to 0 inside them; that mapping is what lets it do the remaining steps without real root. Note the second `fork`: unsharing the PID namespace does not move the caller, it makes the caller's *next child* the first process — PID 1 — of the new namespace. That child mounts a `/proc` that reflects only the new namespace and `exec`s the command. The thing to notice is that **nothing here is a special container system call**; container runtimes perform the same steps, plus a root file system, cgroup limits and security filters.

### 3.2 What a namespace does not hide

The network namespace above shows only `lo` when asked through `ip`. But listing `/sys/class/net` inside the same container still showed the host's `eth0` — because `/sys` was mounted by the host, in the host's network namespace, and the container did not mount its own. A namespace changes what the kernel *answers* through the interfaces that consult it; any file system or device the container can still reach from the host's side may leak information. Real runtimes therefore give the container its own root file system and mount a fresh `/proc` and `/sys`, and hide or make read-only the paths that remain.

### 3.3 Root inside, but not root outside

The **user namespace** is what makes "root in a container" safe enough to allow for ordinary users. Inside, the process has user ID 0 and a full set of **capabilities** (root's power split into separate rights, such as creating network devices) — but only over objects that belong to its own namespaces. Outside, the kernel sees the mapped ID, here 1000:

```text
0
cannot read /etc/shadow (owned by real root)
created a network device in its own namespace
lo dummy0
```

As "root" the container could create a network device — in *its own* network namespace, which it owns. It could not read `/etc/shadow`, a host file owned by the real root, because for the host's files the kernel checks the real, mapped user ID. Containers started **without** a user namespace (still common) run their root as the host's real root, usually with a reduced set of capabilities and constrained by the other mechanisms below; a container escape there is a host-root compromise.

### 3.4 Limits: cgroups

Namespaces control what a process can *see*. **Control groups** (cgroups) control what it can *consume*: CPU, memory, I/O bandwidth, number of processes. A cgroup is a directory in `/sys/fs/cgroup` (this is cgroup version 2, whose file names are used throughout; version 1 has one hierarchy per resource and different names); writing a limit to a file there limits every process in the group. On this machine an ordinary user can create a limited group through systemd. Put the container inside one and give it a CPU quota of 50%:

```text
wall 2.00 s, CPU used 1.00 s
without quota: wall 2.00 s, CPU used 1.99 s
```

(An earlier run printed 2.18 s for the unlimited loop, more than the wall time, so read CPU times here as accurate to a few percent.) A busy loop that would use the whole CPU got half: over two seconds of wall time it was allowed one second of CPU (`cpu.max` read `50000 100000`, 50 ms per 100 ms period; L06 derives what throttling does to latency). Now a memory limit of 64 MiB with no swap, and a program that allocates 200 MiB:

```text
container exit status: 137
memory.events: low 0 high 0 max 22 oom 1 oom_kill 1 oom_group_kill 0
```

The program was killed by the kernel's out-of-memory killer inside the cgroup — exit status 137 is 128 + SIGKILL (L02) — and the cgroup's `memory.events` counts exactly one `oom_kill`. Nothing outside the group was affected. A Kubernetes memory limit uses the same mechanism (L08 measures it outside a container). Note one detail found while measuring: by default systemd *also* stopped the whole scope (the unit that holds the processes) after the kill (the outer status was 143, SIGTERM); the run above used `OOMPolicy=continue` to observe the container's own status. A runtime's policy at the limit is part of its behaviour and worth knowing.

```mermaid
flowchart LR
    App["Process in the container allocates memory"] --> Charge["Kernel charges pages to the container's cgroup"]
    Charge --> Q{"memory.current above memory.max?"}
    Q -->|"no"| Ok["Allocation succeeds"]
    Q -->|"yes"| Reclaim["Kernel reclaims: drops page cache, swaps if allowed"]
    Reclaim --> Q2{"Still above the limit?"}
    Q2 -->|"no"| Ok
    Q2 -->|"yes"| Kill["OOM killer picks a process in THIS cgroup, SIGKILL (exit 137), oom_kill counter +1"]
```

**How to read this diagram.** The memory controller accounts for memory including anonymous pages, page cache, and kernel allocations. Shared pages already charged elsewhere do not acquire a new charge on every access. When a charge would exceed `memory.max`, the kernel tries reclaim. If it invokes the cgroup OOM killer, the victim belongs to that cgroup or its descendants. [Linux cgroup v2 documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html) The thing to notice is the scope of the decision: the limit and the kill are local to the group, which is what stops one tenant's leak from killing its neighbours.

### 3.5 Layers, and the remaining defences

Two more pieces turn the namespaces-plus-cgroups recipe into what you use daily. **Layered root file systems** — a read-only image plus a thin writable layer, joined by **overlayfs** — let a hundred containers share one copy of an image; I02 measured overlayfs copy-up and whiteouts in [§4.2](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#42-which-file-system--at-the-level-an-architect-needs). And because every container shares the kernel, runtimes shrink the kernel surface each one can reach: dropping **capabilities** the workload does not need, a **seccomp** filter that rejects system calls it never makes, and a mandatory-access-control profile (AppArmor or SELinux). The everyday tools that package all of this are covered in [17 Docker](../../../../22_DevOps/17_Docker_Complete.md) (its [Part 2](../../../../22_DevOps/17_Docker_Complete.md#part-2-under-the-hood--namespaces--cgroups) shows the same namespaces and cgroups from the Docker side) and [18 Kubernetes](../../../../22_DevOps/18_Kubernetes_Complete.md). [I01](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md) covers the PID-1 behaviour of a PID namespace; the other namespaces and cgroups are derived here.

### 3.6 What starting one costs

**Predict before you read on.** How much do five new namespaces add to starting a process: under 1 ms, about 3 ms or about 30 ms? Measure three ways of starting the program `true` fifty times each ([`startup_cost.py`](../labs/lab7/startup_cost.py)):

```text
plain `true`:                                     1.02 ms per start
`true` in new user+pid+mount+uts+net namespaces:   3.72 ms per start
`true` in the lab's Python mini container:        35.96 ms per start
Python interpreter start alone (for comparison):  19.06 ms per start
```

Starting through `unshare` with five fresh namespaces added under **3 ms** to starting a process; a later run split it into about 1.6 ms for starting the `unshare` program and forking, and about 1.3 ms for the namespaces themselves. (The Python mini container is slower: about 19 ms of its 36 ms is starting the interpreter, and the other 17 ms, imports, two forks and the mounts, is not broken down here. A rerun gave 0.99, 3.44, 44.14 and 16.61 ms.) A virtual machine has to boot a kernel; the usual experience is that lightweight VMs take far longer than a few milliseconds and general-purpose VMs take seconds. Booting VMs was **not measured here** (`/dev/kvm` exists in this WSL2 guest, but this user cannot open it), so take the comparison as an order of magnitude: **containers start like processes, VMs start like computers.**

---

🔬 **Section Challenge — Containers**

**Challenge 3 (Debug):** Inside a container, `ps` shows only the container's processes, but `cat /proc/loadavg` and `free` report the whole host's load and memory. Explain how both can be true, and where a program should look for its real memory limit.

<details><summary>Answer</summary>

The PID namespace changes which processes the kernel lists in that container's `/proc`, but files such as `/proc/loadavg` and `/proc/meminfo` report host-wide counters, and no namespace virtualises them. So `ps` (which walks `/proc/<pid>` directories) is filtered, while `free` (which reads `/proc/meminfo`) shows the host. On cgroup v2, read `memory.max` and `memory.current` for the process's cgroup. Resolve its path relative to the visible cgroup mount using `/proc/self/cgroup`. Ancestor cgroups can impose tighter limits than the leaf shows, and siblings can compete for the ancestor's memory budget. [Linux cgroup v2 documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html) Runtimes that size heaps or worker pools from `/proc/meminfo` instead of the cgroup will overcommit and get OOM-killed (L08).

</details>

**Challenge 4 (Reasoning):** The lab's container runs a shell as "root" (uid 0) with all capabilities, yet the shell cannot read `/etc/shadow`. A colleague concludes the container is safe to give to an untrusted tenant. What is right and what is missing?

<details><summary>Answer</summary>

Right: with a **user namespace**, uid 0 inside maps to an unprivileged uid outside, so the kernel checks host objects (like `/etc/shadow`) against the real, unprivileged ID, and the capabilities apply only to objects the namespace owns. Missing: (1) the container **shares the host kernel**, so a kernel bug reachable through any system call it can make may still lead to an escape — a seccomp filter and dropped capabilities reduce that surface but do not remove it; (2) it needs **resource limits** (cgroups) or the tenant can exhaust CPU, memory or process IDs; (3) its view of the host file system (`/sys`, unmounted host paths) must be restricted. For truly untrusted code, a sandboxed runtime or a VM gives a smaller attack surface (Section 4).

</details>

**Challenge 5 (Calculation):** A CI system starts 40,000 short build steps per hour, each in a fresh isolated environment. Using the measured costs, estimate the isolation overhead per hour with namespaces, and compare with an environment that takes 1 s to start.

<details><summary>Answer</summary>

Starting through `unshare` added about 3.72 − 1.02 ≈ 2.7 ms per start, an upper bound for the namespaces (about 1.3 ms of it): 40,000 × 2.7 ms ≈ **108 s of overhead per hour**, spread across the fleet. An environment that takes 1 s to start costs 40,000 s ≈ **11 hours of start-up per hour** — it would need about 11 machines doing nothing but starting environments. This is why CI systems and serverless platforms either use containers or invest heavily in fast-starting VMs and keep pools of pre-started environments.

</details>

---

## 4. Choosing: VM, container, or something between

| Need | Choose | Because |
| --- | --- | --- |
| Run a different operating system or kernel version | **Virtual machine** | A container must use the host's kernel |
| Untrusted code from strangers (multi-tenant platform, code execution service) | **VM**, or a **sandboxed runtime** | The shared kernel is too large an attack surface |
| Many services of one organisation, fast deploys, high density | **Containers** | Process-like start-up and memory sharing; isolation is "good enough" between cooperating teams |
| Short-lived functions with untrusted code at large scale | **Lightweight VMs** (microVMs: VMs with very few emulated devices) or a user-space kernel | VM-strength boundary with start-up times much closer to containers |
| Strict, audited separation (regulated workloads) | **Separate VMs or machines** | The boundary is easier to argue and audit |

The middle ground has well-known examples: **gVisor** re-implements much of the Linux system-call interface in a user-space "kernel" so that containers reach the host kernel only through a small, filtered set of system calls; **Kata Containers** and **Firecracker** run each container or function inside a minimal virtual machine. They trade some performance and compatibility for a smaller attack surface. Their behaviour was **not tested here**; read each project's documentation before relying on a specific property.

```mermaid
flowchart TD
    Q1{"Must it run a different kernel or OS?"}
    Q1 -->|"yes"| VMx["Virtual machine"]
    Q1 -->|"no"| Q2{"Is the code untrusted (strangers, arbitrary input as code)?"}
    Q2 -->|"yes"| Q3{"Must start in milliseconds at large scale?"}
    Q3 -->|"yes"| Sand["MicroVM or user-space-kernel sandbox"]
    Q3 -->|"no"| VMy["Virtual machine per tenant"]
    Q2 -->|"no"| Ctr["Container: user namespace, cgroup limits, dropped capabilities, seccomp"]
```

**How to read this diagram.** Start at the top. A different kernel forces a VM. Otherwise the deciding question is **trust**: for cooperating workloads a well-configured container is the efficient default; for untrusted code you want a boundary smaller than the full system-call interface, and the remaining question is whether start-up time at scale makes a microVM or sandbox worth its extra cost over a plain VM. The thing to notice is that performance appears only in the *last* question: isolation choices are made by threat first.

## 5. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Container killed with exit 137 under load | The process received SIGKILL. A cgroup OOM kill is one possible cause. | Check for a rise in `oom_kill` and inspect orchestrator events | Raise the limit or reduce memory use; size runtimes from the cgroup limit (L08) |
| Latency spikes, CPU usage well below the limit | CPU quota throttling of bursts | `cpu.stat` `nr_throttled`, `throttled_usec` | Raise or remove the CPU limit, or smooth the burst (L06) |
| Application sizes itself to the host, not the container | Reads `/proc/meminfo` or CPU count from the host | Compare `/proc/meminfo` with `memory.max` inside | Read cgroup files; use runtime options aware of container limits |
| A process inside can reach host information | Host `/sys` or other paths visible; missing private mounts | List mounts inside; check `/sys/class/net` against `ip link` | Private root file system; fresh `/proc` and `/sys`; read-only or masked paths |
| Container "root" compromise becomes host compromise | No user namespace; capabilities and seccomp left wide open | Check whether uid 0 inside maps to 0 outside (`/proc/self/uid_map`) | User namespaces; drop capabilities; apply seccomp; or use a VM or sandbox |
| `<defunct>` processes pile up inside a container | PID 1 does not reap children (L02) | `ps` inside shows `Z` | A minimal init as PID 1 |
| VM feels slower on memory-heavy jobs | Two-level page walks on TLB misses | Compare with bare metal; check huge-page use | Huge pages; keep working sets small |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "A container is a small virtual machine." | It has no kernel of its own: it is a process in new namespaces, and `uname -r` printed the same version inside and outside (section 3.1). |
| "Hardware virtualisation emulates every guest instruction." | Ordinary instructions can run directly. Configured guest operations and virtualization events, such as a nested page-table fault, can cause a VM exit (section 2.1). |
| "A namespace hides everything outside it." | It changes only what the kernel answers through interfaces that consult it; `/sys/class/net` inside still listed the host's `eth0` (section 3.2). |
| "A cgroup memory limit makes `malloc` fail." | The kernel can reclaim memory and, for some allocations, invoke the cgroup OOM killer. This experiment received SIGKILL and recorded an `oom_kill` event (section 3.4). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Tenant** | one workload that shares a machine with others |
| **Hypervisor** | the program that runs guest kernels on virtual hardware |
| **Namespace** | a private copy of one kind of kernel name, such as PIDs or hostnames |
| **Cgroup** | a group of processes whose CPU, memory and I/O the kernel counts and limits together |
| **User namespace** | a namespace with its own user IDs, so uid 0 inside can be an ordinary user outside |
| **Attack surface** | the part of a system an attacker can reach |

## 6. The lecture on one page

- `systemd-detect-virt` printed `wsl` and all 12 CPUs carried the `hypervisor` flag.
- The lab container showed PID 1, hostname `box1` and uid 0 while the host showed uid 1000, and five namespace ids differed while the kernel version was identical.
- As "root" in its user namespace the process created a network device but could not read `/etc/shadow`.
- A 50% CPU quota gave 1.00 s of CPU in 2.00 s of wall time, and a 64 MiB limit with no swap killed a 200 MiB program with status 137 and `oom_kill 1`.
- Starting `true` took 1.02 ms plainly and 3.72 ms in five new namespaces.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in parentheses.

1. Inside a user namespace, `/proc/self/uid_map` reads `0 1000 1`. What owner does `ls -n` show there for a file owned by uid 1000 outside, and for a file owned by uid 0 outside (an unmapped ID shows as the overflow ID 65534)? Can the process change the second file? (3.3)
2. A cgroup has `cpu.max` of `150000 100000`, and four threads spin for 2 s of wall time. How much CPU time can they use in total? (3.4)

<details><summary>Answers with reasons</summary>

1. The file owned by 1000 shows owner 0, because the map sends outside 1000 to inside 0. The file owned by uid 0 has no mapping, so it shows the overflow ID 65534 (`nobody`), and the process cannot change it. A run here showed 0 for a file of its own and 65534 for `/etc/shadow`.
2. The quota is 150 ms of CPU per 100 ms period, which is 1.5 CPUs, so 1.5 × 2 s = 3.0 s in total, however many threads there are. A run here measured 3.13 s, a little over because of the period boundaries and the start-up.

</details>

If both are right, do [Lab 7](../labs/LAB7_A_Container_By_Hand.md).

**Next:** the course project and the exam bring the twelve lectures together.

## Reading

- OSTEP appendix *Virtual Machines* (listed without a chapter number on the OSTEP page).
- [17 Docker](../../../../22_DevOps/17_Docker_Complete.md) (Part 2) and [18 Kubernetes](../../../../22_DevOps/18_Kubernetes_Complete.md) for the tools built on these mechanisms.
