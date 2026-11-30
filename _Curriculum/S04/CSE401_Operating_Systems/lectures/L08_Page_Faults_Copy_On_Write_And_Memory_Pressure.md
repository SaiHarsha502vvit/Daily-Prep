> **Navigation**: [← B3-OS syllabus](../README.md) · Week 8 · Lab: [Lab 5](../labs/LAB5_Page_Tables_And_Page_Faults.md) · Exercises: [Sheet 4](../exercises/SHEET4_Virtual_Memory.md)

# L08 — Page Faults, Copy-on-Write and Memory Pressure

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) explain demand paging and classify a page fault as minor, major or invalid; (2) predict, then measure, how many faults a program causes and why resident memory grows only when pages are touched; (3) explain `fork` with copy-on-write and read its cost off `Pss` and fault counts; (4) explain overcommit, swap and the out-of-memory killer, and read the evidence in `memory.events`; (5) say which numbers (`free`, `/proc/meminfo`, `memory.current`) to trust inside a container. |
| **Prerequisites** | L07 (page tables, the TLB); L02 (`fork`) |
| **Reading** | OSTEP Ch 21 *Swapping: Mechanisms*, Ch 22 *Swapping: Policies*, Ch 23 *Complete VM Systems* |
| **Time** | 2 hours lecture, 3 hours reading |
| **Verified on** | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3, 12 logical CPUs, 7,615 MiB RAM, 2,048 MiB swap. The scripts are in [`../labs/lab5/`](../labs/lab5/). Fault counts vary by a few between runs; everything quoted as exact is arithmetic that held in every run. The cgroup limits use `systemd-run --user --scope`, which worked here without root. |

---

## 1. Pages arrive when they are touched

L07 ended with a page-table entry marked *not present* and a promise that the kernel would be asked what to do. This lecture is that decision. The question first: when you ask for 64 MiB of memory, does the kernel hand over 64 MiB of RAM?

It does not. `mmap` (and `malloc` for large requests, which calls it) only records a promise: "this range of virtual addresses is valid, and its content is zeros". No frame is assigned and no page-table entry is filled. When the program first touches a page, the MMU finds no usable entry and raises a **page fault**; the kernel's handler finds a free frame, fills it (with zeros, or with file content), writes the page-table entry and **restarts the instruction**, which now succeeds. The program never knows. This is **demand paging**, and it is why a process's memory use follows what it *touches*, not what it *asks for*.

**Predict, then run.** Mapping 64 MiB of anonymous memory and writing one byte per page, how many page faults? 64 MiB / 4,096 B = 16,384 pages, so predict **about 16,384 minor faults**, and a resident set (RSS) that is still small after `mmap` and grows by 64 MiB only after the writes. [`touch_faults.py`](../labs/lab5/touch_faults.py) reads the fault counters with `resource.getrusage` (`ru_minflt`, `ru_majflt`) and the sizes from `/proc/self/status` (`VmSize` is the virtual range, `VmRSS` the part resident in RAM):

```text
prediction: 64 MiB / 4096 B = 16384 pages -> about 16384 minor faults to write each page once
after mmap, nothing touched: VmSize    81088 kB  VmRSS  10112 kB
after reading every page:    VmSize    81088 kB  VmRSS  10112 kB  minor faults +16386  major +0
after writing every page:    VmSize    81088 kB  VmRSS  75648 kB  minor faults +16384  major +0
second write pass:                                       minor faults +0
```

Four facts, in order of surprise.

1. **`mmap` cost nothing.** `VmSize` includes the 64 MiB, `VmRSS` (about 10 MB, the interpreter itself) does not move. The range exists; no RAM backs it.
2. **The write pass cost exactly the prediction: +16,384 minor faults, and RSS grew by 65,536 kB.** One fault per page, one frame per fault.
3. **A second pass cost zero faults.** The entries exist now. A fault is paid once per page, not once per access.
4. **The *read* pass also caused 16,386 faults but RSS did not grow.** Reading a never-written anonymous page cannot reveal anything but zeros, so Linux maps one shared, read-only **zero page** into every such entry: no new frame, but still a fault to install the entry. The later *write* then faults again, because the entry is read-only, and this time allocates a real frame. (That the fault count is "reads + writes" and RSS grows only on the writes is the observed evidence; the zero-page mechanism is the standard explanation and is not shown in a kernel trace here.)

## 2. The page-fault path

Not every fault is the same, and the difference is the most useful distinction in this lecture.

| Kind | Situation | What the kernel does | Cost |
| --- | --- | --- | --- |
| **Minor** (soft) | The page can be provided without disk I/O: first touch of anonymous memory, a file page already in the page cache, a copy-on-write copy | Allocate or find a frame, fill the entry, restart | Microseconds or less |
| **Major** (hard) | The content must be read from storage: a file page not in the cache, or a page that was swapped out | Start I/O, put the process to sleep, wake it when the data arrive, fill the entry | Milliseconds for a disk, so thousands of times a minor fault |
| **Invalid** | The address is in no mapped region, or the access violates the region's permissions | Cannot repair; deliver **SIGSEGV** (or SIGBUS for a file mapped past its end) | The process usually dies |

Linux decides which case applies by consulting its own record of what each address range is supposed to be, the list of virtual memory areas (VMAs, visible in `/proc/PID/maps`). The page table says what the *hardware* knows; the VMA list says what the process is *allowed to have*.

```mermaid
flowchart TD
    A["Access to an address: MMU finds no usable page-table entry"] --> B{"Address inside a VMA?"}
    B -->|"no"| S["Invalid: send SIGSEGV to the process"]
    B -->|"yes"| C{"Access allowed by the VMA permissions?"}
    C -->|"no"| S
    C -->|"yes"| D{"Page content exists somewhere?"}
    D -->|"swapped out"| M["Major fault: read the page from swap, sleep until done"]
    D -->|"file page not cached"| M2["Major fault: read the file page from storage"]
    D -->|"file page in the page cache"| Mi["Minor fault: map the cached page"]
    D -->|"never touched, anonymous"| Z["Minor fault: allocate a zeroed frame"]
    D -->|"present but write-protected, copy-on-write"| CW["Minor fault: copy the page, or just make it writable if unshared"]
    M --> R["Fill the page-table entry, restart the instruction"]
    M2 --> R
    Mi --> R
    Z --> R
    CW --> R
```

**How to read this diagram.** Start at the top: the hardware could not translate, so the kernel was called. The first two diamonds are the *legality* test, answered from the VMA list; failing either ends in a signal. Only a legal fault reaches the third diamond, which asks where the content lives. Every legal branch ends at the same box: fill the entry and **retry the instruction**. The thing to notice is that "page fault" is not an error: four of the five outcomes are the machinery working as designed, and only the first branch is a bug in the program.

Watch the invalid branch happen. A child process reads address `0x1000`, which no region covers ([`segv.py`](../labs/lab5/segv.py)):

```text
returncode -11 = SIGSEGV (shell would show 139 )
```

Python's `subprocess` reports death by signal as a negative number; a shell shows 128 + 11 = 139. A **segmentation fault** is exactly an unrepairable page fault.

A **major** fault can be produced without root. [`major_fault.py`](../labs/lab5/major_fault.py) writes a 32 MiB file, calls `posix_fadvise(DONTNEED)` to drop its clean pages from the page cache, maps it and reads one byte per page:

```text
first pass, cache dropped: minor +256, major +258  (of 8192 pages)
second mapping, cache warm: minor +512, major +0
```

With the cache empty the faults are major, as the diagram says. There are only 258 of them for 8,192 pages: on a file-backed fault the kernel reads ahead and maps several neighbouring pages at once, so one major fault brings in about 32 pages (8,192 / 258 is 32 to within rounding; the 128 KiB read-ahead window is this course's reading of that ratio, not verified in the kernel source here). With the cache warm, the same touches are minor faults only, and 512 of them for 8,192 pages is the 16-page "fault-around" batch measured in [I02 section 3.7](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#37-mmap--the-page-cache-mapped-into-your-address-space). The cache is the difference between zero major faults and hundreds, which is why a "cold" program start is slower than a "warm" one.

---

🔬 **Section Challenge — Faults and residency**

**Challenge 1 (Calculation):** A program maps 1 GiB, writes one byte per page, and nothing else. Predict the number of minor faults, the growth of RSS, and the size of the leaf page tables the kernel must allocate (8-byte entries).

<details><summary>Answer</summary>

1 GiB / 4 KiB = **262,144 pages**, so about 262,144 minor faults and an RSS growth of 1 GiB (1,048,576 kB), as the 64 MiB experiment scaled by 16. Each page needs one 8-byte entry: 262,144 × 8 B = **2 MiB** of leaf tables, 512 tables of 4 KiB (the "fully mapped 1 GiB" line of L07 section 6 printed the same 2,060 KiB including the upper levels). The 1 GiB of data is about 0.2% larger in total because of the tables.

</details>

**Challenge 2 (Reasoning):** A process shows `VmSize` 8 GB and `VmRSS` 200 MB. Is it using 8 GB? Name two kinds of memory that make `VmSize` large without using RAM.

<details><summary>Answer</summary>

No: it uses about 200 MB of RAM (and a part of that may be shared with other processes). `VmSize` counts every mapped virtual range. Examples: **reserved but never-touched anonymous memory** (a language runtime reserving a large heap, as the experiment's 64 MiB before the writes), **file mappings not yet read** (shared libraries and memory-mapped files are mapped in full but only faulted in as used), and thread stacks (reserved at full size, touched only as deep as used). `VmRSS` counts only resident pages, and the proportional `Pss` (next section) divides shared pages among their users.

</details>

**Challenge 3 (Debug):** A benchmark reads a 10 GB file through `mmap` twice. The first run takes 40 s and the second 4 s on the same machine with 32 GB of RAM. Where did the difference come from, and which counter would show it?

<details><summary>Answer</summary>

The first run took **major** faults, reading from storage with read-ahead; afterwards the pages sat in the page cache, so the second run took only **minor** faults. `ru_majflt` (or `/usr/bin/time -v`, "major page faults") is high for the first run and near zero for the second. The remaining 4 s is the cost of minor faults and of the code touching 10 GB. The fix for benchmarking is to state whether the cache is warm, and to report both numbers; the fix for a service is to warm the cache before taking traffic.

</details>

---

## 3. `fork` and copy-on-write

`fork` promises a child with a private copy of the parent's memory. Copying a 64 MiB process just so the child can `exec` something else and discard the copy would be absurd, so the kernel does not copy the data. It copies the **page tables** and marks every private, writable page **read-only in both processes**, with the frame shared. As long as both only read, they use the same frames. The first *write* by either process hits a read-only entry: a page fault, the kernel allocates a new frame, copies the 4 KiB, points the writer's entry at the copy, marks it writable, and restarts the write. This is **copy-on-write** (CoW), and a process pays for exactly the pages it changes ([I01 section 3.6](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#36-why-fork-gets-slower-as-your-process-gets-bigger--measured) measures the remaining cost of `fork`: copying the page tables).

```mermaid
sequenceDiagram
    participant P as Parent
    participant K as Kernel
    participant C as Child
    participant F as Frames in RAM
    P->>F: owns 16,384 private writable pages
    P->>K: fork()
    K->>K: copy page tables, mark shared pages read-only in both
    K-->>C: child starts, pointing at the SAME frames
    C->>F: reads any page: no fault, shared frame
    C->>F: writes page 7: read-only entry, page fault
    K->>F: allocate a new frame, copy page 7 into it
    K-->>C: entry now points at the copy, writable
    C->>F: write completes on the private copy
    Note over P,C: only page 7 is now private to the child and 16,383 are still shared
    C->>K: exit
    P->>F: writes page 8: read-only entry, fault
    K-->>P: nobody else shares it: just make it writable, no copy
```

**How to read this diagram.** Time runs downward. `fork` itself copies no data, only entries; the child's reads are free; a write makes the kernel copy exactly one page for the writer. The thing to notice is the last two lines: after the child has exited, the parent's pages are still marked read-only, so the parent also takes a fault on its first write to each page, but the kernel sees that no one else shares the frame and simply flips the entry back to writable, with **no copy**. A fault does not always mean a copy.

[`cow_fork.py`](../labs/lab5/cow_fork.py) tests this. The parent touches 64 MiB (16,384 pages), forks, the child reads everything and then writes 2,048 pages (8 MiB). The columns come from `/proc/self/smaps_rollup`: `Rss` is resident memory, `Pss` the *proportional* set size (each shared page divided among the processes that map it), and `Private_Dirty` / `Shared_Dirty` split the modified pages into those only this process has and those more than one process maps.

```text
parent before fork                 Rss   74 MiB  Pss   70 MiB  Private_Dirty   67 MiB  Shared_Dirty    0 MiB
prediction: child reads fault 0 times (PTEs copied); child writes 2048 pages -> about 2048 faults
child just after fork              Rss   71 MiB  Pss   35 MiB  Private_Dirty    0 MiB  Shared_Dirty   67 MiB
child: read all 16384 pages: minor faults +78
child: wrote 2048 pages:  minor faults +2049
child after writing                Rss   72 MiB  Pss   39 MiB  Private_Dirty    8 MiB  Shared_Dirty   59 MiB
parent while child holds copies    Rss   74 MiB  Pss   39 MiB  Private_Dirty    8 MiB  Shared_Dirty   59 MiB
parent: wrote all 16384 pages after child exited: minor faults +16393
parent at the end                  Rss   74 MiB  Pss   69 MiB  Private_Dirty   67 MiB  Shared_Dirty    0 MiB
```

Read it against the diagram.

- **Right after the fork the child's `Rss` is 71 MiB but its `Pss` is 35 MiB.** It "has" every page, yet shares them with the parent, so each owns half. `Rss` over-counts shared memory; `Pss` is the number that adds up across processes.
- **Reading all 16,384 pages caused only 78 faults.** The page-table entries were copied at fork, so nothing needs to be faulted in for reads (the 78 are the interpreter's own pages).
- **Writing 2,048 pages caused 2,049 faults, and `Private_Dirty` rose from 0 to 8 MiB**: 2,048 × 4 KiB. The prediction held, one fault and one copy per written page, and the remaining 59 MiB are still shared.
- **The parent's own `Private_Dirty` is also 8 MiB while the child lives.** The 2,048 frames the child copied are no longer shared; the parent's original frames for those pages are now referenced only by the parent.
- **After the child exited, the parent took +16,393 faults to write all 16,384 pages**, although nothing was copied: every page needed the read-only entry flipped to writable. Fork leaves a **fault tax on the parent**, not only a copy bill on the child.

This is the cost model behind snapshotting servers that `fork` and let the child write the state to disk while the parent keeps serving: extra memory is proportional to the number of pages the parent *modifies* during the snapshot, so a write-heavy parent approaches 2× its size.

File mappings obey the same laws, with one more switch. A `MAP_SHARED` mapping of a file means "write through to the shared page"; `MAP_PRIVATE` means "copy on write". The two mappings of one 8 MiB file, the child writing through each ([`file_map_share.py`](../labs/lab5/file_map_share.py)):

```text
parent, MAP_SHARED  [0:8]      : b'SHAREnal' <- the child's write is visible
parent, MAP_PRIVATE [4096:4101]: b'\x00\x00\x00\x00\x00' <- the child's write is NOT visible
the file itself      [4096:4101]: b'\x00\x00\x00\x00\x00'
```

The shared write changed the one cached page everyone maps; the private write went to a copy in the child. (Why the stores by `mmap` reach the file at all, and what `msync` adds, is [I02 section 3.7](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#37-mmap--the-page-cache-mapped-into-your-address-space).)

---

🔬 **Section Challenge — Copy-on-write**

**Challenge 4 (Calculation):** A parent holds 1 GiB of touched anonymous memory and forks. The child writes to 10% of the pages and exits. How many pages are copied, how much extra memory does the system need at the peak, and how many write faults does the child take?

<details><summary>Answer</summary>

1 GiB has 262,144 pages; 10% is 26,214 pages (rounded down). Each written page is copied once: **26,214 faults** in the child and 26,214 × 4,096 B = 107,372,544 B ≈ **102 MiB** of extra memory at the peak (checked by running the arithmetic). The other 90% stay shared and cost nothing. The experiment's ratio was one fault per page written (2,048 writes, 2,049 faults).

</details>

**Challenge 5 (Scenario):** A key-value server holds 20 GB in memory and snapshots by `fork`: the child writes the data to disk for two minutes while the parent keeps updating random keys. What bounds the extra memory, and what setting could make the `fork` itself fail on a machine with 24 GB of RAM?

<details><summary>Answer</summary>

The extra memory is bounded by the number of distinct pages the parent modifies during the two minutes, at most the whole 20 GB (random updates spread over the whole table touch many pages for few bytes each, which is why they are costly under CoW). The `fork` can fail under **strict overcommit** (`vm.overcommit_memory = 2`, Section 4) because the kernel must account for a potential second copy of 20 GB against the commit limit, even though the memory will never be used if the child does not write. The standard remedies: allow overcommit (mode 0 or 1), size the machine for the worst case, or snapshot in a way that does not duplicate.

</details>

---

## 4. Overcommit

The kernel hands out address ranges without frames behind them. How much of such a promise should it allow? Linux's policy is `vm.overcommit_memory`:

| Mode | Value | Behaviour |
| --- | --- | --- |
| Heuristic | 0 (default) | Refuse a single request that is obviously more than the machine could ever provide; otherwise allow |
| Always | 1 | Never refuse; the program may be killed later when memory actually runs out |
| Strict | 2 | Keep the total promised below a limit, `CommitLimit` (swap plus `overcommit_ratio` percent of RAM); refuse requests that would exceed it |

[`overcommit.py`](../labs/lab5/overcommit.py) reads the settings and asks for 2 GiB and for 64 GiB on a 7.6 GiB machine, **without touching either** (touching 64 GiB would be refused anyway, and touching 2 GiB is what this lecture avoids):

```text
vm.overcommit_memory = 0 (0 heuristic, 1 always, 2 strict)   vm.overcommit_ratio = 50
{'MemTotal': '7615 MiB', 'SwapTotal': '2048 MiB', 'CommitLimit': '5855 MiB', 'Committed_AS': '485 MiB'}
mmap  2 GiB: succeeded, VmSize   2063 MiB, VmRSS  10 MiB (never touched)
mmap 64 GiB: refused: [Errno 12] Cannot allocate memory
```

Mode 0 allowed 2 GiB (the process now has a 2 GiB range and 10 MiB of RAM, the demand-paging lesson once more) and refused 64 GiB as hopeless. `CommitLimit` = swap + 50% of RAM = 2,048 + 3,807 = 5,855 MiB, the number that **only mode 2 enforces**; in mode 0 it is displayed but is not a limit. `Committed_AS` (485 MiB) is the sum of everything promised so far.

Overcommit exists because programs ask for more than they use (reserved heaps, `fork` doing a CoW duplication that is never realised) and refusing every promise wastes memory. The price is that the failure moves: instead of `malloc` returning an error at a convenient moment, the **kernel discovers it is out of memory in the middle of someone's write**, when it can no longer say "no". That is the subject of the next section.

## 5. When memory runs out

Physical memory fills with anonymous pages (heaps, stacks) and file pages (the page cache of L09). When free frames get scarce the kernel **reclaims**: the cheapest first. A clean file page can simply be dropped, since it can be re-read from its file (the next access is a major fault). A dirty file page must be written back first. An anonymous page has no file to return to, so its only way out is **swap**: write it to a swap area and free the frame; touching it later is a major fault that reads it back. Which pages should go? OSTEP Ch 22 *Swapping: Policies* is about exactly that question. Two policies you will implement in Lab 5 (Task B) show why the answer is not obvious. Run on the classic reference string `1 2 3 4 1 2 5 1 2 3 4 5` (checked by running the simulator of the lab):

```text
frames   FIFO faults   LRU faults
     1            12           12
     2            12           12
     3             9           10
     4            10            8
     5             5            5
```

**FIFO** evicts the page that has been resident longest; **LRU** evicts the page unused for longest. With FIFO, going from 3 to 4 frames makes the faults go *up* from 9 to 10: **Belady's anomaly**, a more-memory-is-worse effect that LRU cannot have (its faults fall from 10 to 8). The reason is that LRU's resident set with *n* frames is always contained in its set with *n + 1* frames, while FIFO's is not. Real kernels cannot afford exact LRU, since it would mean updating a list on every memory access, so they approximate it with hardware **accessed bits** in the page-table entry (the hardware sets the bit on any access, the kernel clears and rereads it). Linux keeps pages on active and inactive lists and moves them using that bit; the textbook "clock" algorithm is the simplest member of that family. This paragraph describes the design; it is the course's summary, not verified in the kernel here.

**Swap on this machine.** `swappiness` is a knob that tilts reclaim between dropping file cache and swapping anonymous pages:

```text
vm.swappiness = 60    SwapTotal: 2048 MiB    SwapFree: 2048 MiB (before the experiments)
```

To watch swap work **without risking the machine**, put a program in a small cgroup, where the memory limit is 64 MiB instead of 7.6 GiB. `systemd-run --user --scope -p MemoryMax=64M` creates a scope with a memory limit as an ordinary user (the memory controller is delegated to the user manager here). [`oom_demo.py`](../labs/lab5/oom_demo.py) runs inside the scope and starts [`eat_memory.py`](../labs/lab5/eat_memory.py), which allocates and touches 200 MiB in 8 MiB steps. First with swap allowed:

```text
$ systemd-run --user --scope -q -p MemoryMax=64M python3 oom_demo.py
last line of the eater: finished without being killed
eater returncode: 0 (shell status 0 )
memory.events: low 0, high 0, max 814, oom 0, oom_kill 0, oom_group_kill 0
memory.peak = 64 MiB
memory.swap.peak = 150 MiB
memory.stat pgmajfault = 869
```

The program held **200 MiB inside a 64 MiB limit**: the cgroup hit its limit 814 times (`max` counts the times the limit forced reclaim), and the kernel pushed the excess to swap (peak 150 MiB of swap), after which re-touching swapped pages caused 869 major faults. Nothing was killed, and everything was slow. This is **memory pressure**: the machine works, but pays for storage on memory accesses. Now forbid swap with `-p MemorySwapMax=0`:

```text
$ systemd-run --user --scope -q -p MemoryMax=64M -p MemorySwapMax=0 -p OOMPolicy=continue python3 oom_demo.py
last line of the eater: holding 48 MiB
eater returncode: -9 (shell status 137 )
memory.events: low 0, high 0, max 42, oom 1, oom_kill 1, oom_group_kill 0
memory.peak = 64 MiB
memory.swap.peak = 0 MiB
memory.stat pgmajfault = 0
```

With nowhere to put pages, reclaim failed and the kernel's **OOM killer** chose a victim and sent it `SIGKILL`: the eater died while allocating beyond 48 MiB, return code −9, **shell status 137 = 128 + 9**, and `memory.events` records `oom_kill 1`. The kernel log (`dmesg`, readable by an ordinary user here) says the same in prose: `Memory cgroup out of memory: Killed process … (python3) total-vm:72732kB, anon-rss:60160kB`. Two notes about reproducing it. The first run of this command without `OOMPolicy=continue` printed only `Terminated` and exited with status 143 (128 + 15, SIGTERM): `systemd` stops the whole scope after one of its processes is OOM-killed, taking the report script with it; the setting keeps the scope alive so the counters can be read. (That systemd's default policy caused it is inferred from the effect of the setting, not from `systemd` source read here.) And the unit that was killed counts as "failed" in `systemctl --user`.

**Choosing the victim.** The global OOM killer ranks processes by a score derived mostly from memory use, shifted by `/proc/PID/oom_score_adj` (−1000 never kill, +1000 first). On this WSL2 kernel every process reads `oom_score` 666 or 667 regardless of size, which does not match that description and is **not explained here**; rely on `oom_score_adj` and the `dmesg` report.

**Exit status 137 in a container** is therefore the standard sign: a process killed by `SIGKILL`, and in a memory-limited container almost always this event; `memory.events` in the container's cgroup (`oom_kill`) confirms it.

---

🔬 **Section Challenge — Overcommit and pressure**

**Challenge 6 (Reasoning):** A service in a container with a 512 MiB limit exits with status 137 at random times, though `free -m` inside the container shows several GB free. Explain both facts, and name the file that gives the evidence.

<details><summary>Answer</summary>

137 = 128 + 9: the process received `SIGKILL`, here from the OOM killer acting on the container's **cgroup**, which has a 512 MiB limit. `free` reads `/proc/meminfo`, which describes the **whole machine**, so it shows free memory the container is not allowed to use (the next section shows it on this system). The evidence is `memory.events` in the container's cgroup (`oom_kill` greater than 0), plus the kernel log. The fix is to raise the limit or reduce memory use; adding swap inside the limit would turn kills into slowness (the experiment above).

</details>

---

## 6. Which memory number is true? Containers and cgroups

The machine view and the limit view differ. [`meminfo_vs_cgroup.py`](../labs/lab5/meminfo_vs_cgroup.py) prints both, first in an ordinary shell and then inside a scope limited to 64 MiB:

```text
cgroup of this process: /init.scope
/proc/meminfo  MemTotal  = 7615 MiB    SwapTotal = 2048 MiB   (the whole machine, whatever the limit)
cgroup memory.current = 28 MiB    memory.max = max
vm.swappiness = 60   oom_score = 667   oom_score_adj = 0

cgroup of this process: /user.slice/user-1000.slice/user@1000.service/app.slice/run-rfa7506a4a7ef403994e369fe20718042.scope
/proc/meminfo  MemTotal  = 7615 MiB    SwapTotal = 2048 MiB   (the whole machine, whatever the limit)
cgroup memory.current = 4 MiB    memory.max = 64 MiB
vm.swappiness = 60   oom_score = 667   oom_score_adj = 0
```

Inside the 64 MiB scope, `/proc/meminfo` (and therefore `free`, `top` and any program reading `MemTotal` to size its caches) **still says 7,615 MiB**. The limit lives in the cgroup files: `memory.max` says 64 MiB, `memory.current` says what is charged now. A Java virtual machine, a database or a build tool that sizes itself from `MemTotal` inside a container will plan for memory it cannot have, and be killed. (Modern runtimes read the cgroup files for this reason; whether a given tool does is something to check, not to assume.) The sizes the kernel charges to a cgroup also include **page cache**, which is reclaimable, so `memory.current` approaching `memory.max` does not by itself mean trouble: `memory.stat` splits it into anonymous and file memory, and `memory.events` counts the real trouble (`max`, `oom_kill`).

```mermaid
flowchart TD
    V["Virtual size (VmSize): every mapped range, touched or not"]
    V --> R["Resident set (VmRSS): pages in RAM now"]
    R --> A["Anonymous: heap, stack, CoW copies"]
    R --> FP["File-backed: mapped pages of files and libraries (page cache)"]
    A --> PSS["Pss: each shared page divided among its users; adds up across processes"]
    FP --> PSS
    A --> CG["cgroup memory.current: anonymous plus page cache charged to the group"]
    FP --> CG
    CG --> LIM{"memory.current reaches memory.max?"}
    LIM -->|"reclaim possible"| RE["Drop clean cache, swap anonymous pages if allowed"]
    LIM -->|"nothing to reclaim"| OK["OOM killer: SIGKILL, memory.events oom_kill increases"]
```

**How to read this diagram.** Read it top to bottom as a funnel. Virtual size is the largest and least meaningful number; resident size is the part in RAM; that splits into anonymous memory (lost if the process dies) and file-backed memory (re-readable). `Pss` re-weights those for sharing, so the totals of many processes add up; the cgroup charges the same pages to the group and enforces the limit at the bottom. The thing to notice is that **the enforcement point is `memory.max`, not `MemTotal`**, and that reclaim comes before the kill.

## 7. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Process dies with exit status 137 | OOM kill (SIGKILL), usually by a cgroup limit | `memory.events` (`oom_kill`), `dmesg`, container runtime's "OOMKilled" flag | Raise the limit, reduce memory use, find the leak |
| Segmentation fault | Invalid fault: no VMA, or a permission violation | Core dump, `gdb`, `dmesg` line with the faulting address | Fix the pointer or lifetime |
| Server pauses after `fork` for a snapshot | Page-table copy plus CoW faults on the parent | Fault counts (`ru_minflt`), `Pss` of the child | Fewer, smaller forks; huge pages make CoW copies bigger, not smaller |
| Machine is slow, disk busy, nothing killed | Swapping (major faults): working set larger than RAM | `vmstat` `si`/`so` columns, `ru_majflt`, `memory.events` `max` | Add memory, shrink the working set, limit the offender |
| `free` shows free memory but the container dies | Reading the host view instead of the cgroup | Compare `/proc/meminfo` with `memory.max` | Size from cgroup files |
| `malloc` succeeds, the crash comes much later | Overcommit: the promise was accepted, the page was refused at first touch | `vm.overcommit_memory`, `Committed_AS` against `CommitLimit` | Touch/allocate eagerly at start-up, or use strict mode where predictable failure matters |
| RSS "double counts" across forked workers | Shared CoW pages counted in every process's RSS | Compare `Rss` with `Pss` in `smaps_rollup` | Judge capacity by `Pss` or by the cgroup |

## 8. Summary

- **Demand paging**: `mmap` and `malloc` make promises; pages get frames at first touch. `VmSize` is what was asked for, `VmRSS` what is resident, and 64 MiB of writes cost exactly 16,384 minor faults.
- A page fault is **minor** (no I/O), **major** (storage I/O, thousands of times slower) or **invalid** (SIGSEGV). The VMA list decides legality; the page table only says what the hardware knows.
- `fork` copies page tables, not data; **copy-on-write** copies a page when someone writes it. Read the effect off fault counts and `Pss`; the parent also pays faults, but without copies.
- **Overcommit** lets the sum of promises exceed memory; mode 0 refuses only the hopeless. The failure surfaces later, as the **OOM killer** (`SIGKILL`, status 137, `oom_kill` in `memory.events`).
- **Swap** turns kills into slowness (major faults); **FIFO** can get worse with more frames (Belady), **LRU** cannot, and real kernels approximate LRU with accessed bits.
- Inside a container `/proc/meminfo` and `free` describe the host; **`memory.max` and `memory.current`** describe the limit.

**Next:** L09 turns from anonymous memory to files: descriptors, the VFS and the page cache that this lecture has already used.

## Reading

- OSTEP Ch 21 *Swapping: Mechanisms* and Ch 22 *Swapping: Policies* (before Lab 5, Task B).
- OSTEP Ch 23 *Complete VM Systems* (after the lecture, to see how the pieces fit in whole systems).

Chapter numbers and titles were checked against the OSTEP page (version 1.10); the contents summaries in this lecture are this course's own, not the book's.
