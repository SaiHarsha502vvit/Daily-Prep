> **Navigation**: [← B3-OS syllabus](../README.md) · Weeks 7–8 · Lectures: [L07](../lectures/L07_Address_Spaces_Paging_And_The_TLB.md), [L08](../lectures/L08_Page_Faults_Copy_On_Write_And_Memory_Pressure.md) · Lab: [Lab 5](../labs/LAB5_Page_Tables_And_Page_Faults.md)

# Exercise Sheet 4 — Virtual Memory

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (outcome 7 of the [syllabus](../README.md): *compute address translation through multi-level page tables, and explain page faults, copy-on-write, swapping and memory pressure*) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Every computed answer was checked by running [`sheet4_answers.py`](../labs/lab5/sheet4_answers.py) (in `labs/lab5/`; it prints each number below) and the simulators of [Lab 5](../labs/LAB5_Page_Tables_And_Page_Faults.md). Verified on WSL2 Ubuntu 24.04, Python 3.12.3.

---

## Exercise 1 ★ — Split an address (outcome 7)

A 32-bit machine translates `0x12345678`. Give the virtual page number and the offset (a) with 4 KiB pages and (b) with 64 KiB pages. How many offset bits does each page size need?

<details><summary>Solution</summary>

The offset width is log2 of the page size: 12 bits for 4 KiB, 16 bits for 64 KiB. (a) Offset = low 12 bits = `0x678`; page number = `0x12345678 >> 12` = `0x12345`. (b) Offset = low 16 bits = `0x5678`; page number = `0x12345678 >> 16` = `0x1234`. Both values were printed by `sheet4_answers.py`. The two splits are consistent: the 64 KiB page number `0x1234` is the 4 KiB page number `0x12345` without its last hexadecimal digit, because the larger page moves four more bits into the offset.

**Grading.** Full: both splits and both offset widths. Partial: correct method with one hexadecimal slip. None: dividing by 4 or by 1,000 instead of shifting.

</details>

## Exercise 2 ★ — Translate with a page table, including a fault (outcome 7)

A 16-bit virtual address space has 1 KiB pages (6-bit page number, 10-bit offset). The page table maps page 0 to frame 2, page 1 to frame 7, page 3 to frame 4; page 2 is not present. Translate `0x0C05`, `0x0805` and `0x03FF`.

<details><summary>Solution</summary>

`0x0C05`: page = `0x0C05 >> 10` = 3, offset = `0x0C05 & 0x3FF` = `0x005`; page 3 is in frame 4, so the physical address is `4 << 10 | 0x005` = **`0x1005`**. `0x0805`: page 2, offset `0x005`: **not present, page fault** (no translation exists). `0x03FF`: page 0, offset `0x3FF` (the last byte of the page); frame 2, so `2 << 10 | 0x3FF` = **`0x0BFF`**. The three results were checked by running the script.

**Grading.** Full: all three, with the fault named as a fault rather than a number. Partial: correct split but a wrong shift (using 12 offset bits). None: translating by adding the frame number to the address.

</details>

## Exercise 3 ★ — Classify the fault (outcome 7)

For each situation say whether the page fault is **minor**, **major** or **invalid**, and what the kernel does: (a) first write to a byte of a freshly `mmap`ed anonymous region; (b) read of a page of a mapped file that is in the page cache but not yet in this process's page table; (c) read of a page of a mapped file after the file's cached pages were dropped; (d) store through a `NULL`-plus-small-offset pointer; (e) the child's first write to a page it shares with its parent after `fork`; (f) touching an anonymous page that was written to swap.

<details><summary>Solution</summary>

(a) **Minor**: allocate a zero-filled frame and map it (L08 section 1: 16,384 such faults for 64 MiB). (b) **Minor**: map the cached page; no I/O. (c) **Major**: the page must be read from storage, with read-ahead (258 major faults for 8,192 pages in `major_fault.py`). (d) **Invalid**: no region covers the address, so the kernel sends `SIGSEGV` (`segv.py` showed `-11`). (e) **Minor** (copy-on-write): allocate a frame, copy 4 KiB, make the child's entry writable (2,049 faults for 2,048 pages written). (f) **Major**: read the page back from swap, sleeping until the I/O completes (the 869 major faults of the swap-allowed run).

**Grading.** Full: all six classes with the action. Partial: four or five right, or classes right with no actions. A common error is calling (e) invalid because the entry was read-only: the region allows writing, so the fault is repairable. None: fewer than four.

</details>

## Exercise 4 ★★ — Page-table size, flat and tree (outcome 7)

(a) A 39-bit virtual address space uses 4 KiB pages and 8-byte entries. How large is a flat page table? (b) On x86-64 (four levels of 9 bits, 4 KiB tables), a process has 1 MiB of code at `0x400000`, 3 MiB of data at `0x10000000` and a 512 KiB stack occupying `0x7FFFFFF80000` to `0x7FFFFFFFFFFF`. How many page-table pages are needed at each level, and how large is the tree compared with the 48-bit flat table?

<details><summary>Solution</summary>

(a) 2^(39−12) = 2^27 pages × 8 B = **1 GiB**. (b) Each leaf (L1) table maps 512 pages = 2 MiB, so: the code (1 MiB, within one 2 MiB span) needs 1 leaf table; the data (3 MiB starting on a 2 MiB boundary) needs 2; the stack needs 1: **4 leaf tables**. The code and the data are within the same 1 GiB (one L2 table) and the same 512 GiB (one L3 table); the stack is at the other end of the user half, so it needs its own L2 and L3 tables: **2 L2 and 2 L3 tables**, plus the root. Result `[1, 2, 2, 4]` = 9 tables = **36 KiB**. The flat table for 48 bits is 512 GiB, about 14.9 million times larger (output of `sheet4_answers.py`).

**Grading.** Full: 1 GiB and the correct counts per level, with the reason the stack costs extra tables. Partial: right method with one level miscounted (typically forgetting that the distant stack needs its own L2 and L3). None: multiplying the data sizes by 8 bytes.

</details>

## Exercise 5 ★★ — Effective access time (outcome 7)

A memory access takes 80 ns, a TLB lookup 2 ns, and a page-table walk reads 4 table entries from memory before the data access. (a) Compute the effective access time with a TLB hit rate of 95%. (b) By what percentage is that slower than an always-hit TLB? (c) What hit rate keeps the slowdown at or below 10%?

<details><summary>Solution</summary>

A hit costs 2 + 80 = 82 ns; a miss costs 2 + 4 × 80 + 80 = 402 ns. (a) EAT = 0.95 × 82 + 0.05 × 402 = 77.9 + 20.1 = **98.0 ns**. (b) 98.0 / 82 = 1.195, so **19.5%** slower. (c) Need 82 h + 402 (1 − h) ≤ 1.1 × 82 = 90.2, so 402 − 320 h ≤ 90.2 and h ≥ 311.8 / 320 = **97.44%**. A hit rate that sounds high (95%) still costs about a fifth of memory performance.

**Grading.** Full: all three with the miss cost correctly including the data access. Partial: forgetting the final data access on a miss (400 instead of 402) but with correct method. None: averaging 82 and 402 without weights.

</details>

## Exercise 6 ★★ — Hand-simulate a TLB; TLB reach (outcome 7)

A fully associative TLB with 3 entries and LRU replacement starts empty. The program touches virtual pages `1 2 3 1 4 1 2 3`. Mark each access hit or miss and give the hit rate. Then compute the reach of a 1,536-entry TLB with 4 KiB pages and with 2 MiB pages.

<details><summary>Solution</summary>

Access by access (resident set, oldest first): 1 miss `[1]`; 2 miss `[1,2]`; 3 miss `[1,2,3]`; 1 **hit** `[2,3,1]`; 4 miss, evict 2: `[3,1,4]`; 1 **hit** `[3,4,1]`; 2 miss, evict 3: `[4,1,2]`; 3 miss, evict 4: `[1,2,3]`. Result `M M M H M H M M`: **2 hits, 6 misses, hit rate 25%** (the simulator of `tlb_sim.py` produces the same marks). Reach = entries × page size: 1,536 × 4 KiB = **6 MiB**; 1,536 × 2 MiB = **3,072 MiB (3 GiB)**.

**Grading.** Full: correct marks with the state shown, and both reaches. Partial: right method with one eviction wrong (usually forgetting that a hit refreshes the page). None: counting distinct pages only.

</details>

## Exercise 7 ★★ — Page replacement (outcome 7)

For the reference string `7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1` and 3 frames, count the page faults of FIFO, LRU and the optimal policy OPT (evict the page whose next use is farthest in the future). Which of the three can a real kernel implement, and why?

<details><summary>Solution</summary>

FIFO **15**, LRU **12**, OPT **9** faults (the string has 6 distinct pages, so 6 compulsory faults are unavoidable; OPT's 9 is the minimum possible). Checked by running the simulators (the FIFO and LRU functions are Lab 5 Task B; the OPT helper is in `sheet4_answers.py`). A kernel cannot implement OPT because it requires knowing the future references; it is the yardstick against which real policies are measured. LRU is implementable in principle but costs a list update on every memory access; kernels approximate it with the hardware accessed bit (clock-style scans or active/inactive lists). FIFO is cheap but can behave badly (Belady's anomaly, [L08 section 5](../lectures/L08_Page_Faults_Copy_On_Write_And_Memory_Pressure.md)). FIFO with 1 to 7 frames on this string gives 20, 15, 15, 10, 9, 6, 6 faults: no anomaly happens on this particular string.

**Grading.** Full: the three counts and the argument about the future for OPT. Partial: two of three counts, or all counts with no reason. None: counting evictions instead of faults.

</details>

## Exercise 8 ★★★ — Copy-on-write accounting (outcome 7)

A server process has touched 2 GiB of anonymous memory (4 KiB pages). It forks four workers. Each worker writes to 15% of the pages (rounded down) and nothing else. (a) How many write faults does each worker take, and how much memory does each copy? (b) What is the total extra memory? (c) Immediately after the four forks, before any worker writes, what is each process's `Pss` for that 2 GiB, and why is the sum of the five `Rss` values misleading? (d) Which fault does the parent take if it later writes to a page that a worker copied, and is anything copied?

<details><summary>Solution</summary>

(a) 2 GiB / 4 KiB = 524,288 pages; 15% = 78,643 pages (rounded down). Each worker takes **78,643 write faults** and copies 78,643 × 4,096 B = **307.2 MiB**. (b) 4 × 78,643 = 314,572 faults and about **1.20 GiB** of extra memory (each worker copies into its own private frames, so the copies add up whichever pages they write). (c) Every page is mapped by five processes, so each gets 2 GiB / 5 = **409.6 MiB** of `Pss` for it, while each `Rss` shows 2 GiB: summing the `Rss` values claims 10 GiB for 2 GiB of RAM. `Pss` sums correctly. (d) A fault on a write-protected page; if the worker that copied has its own frame, the parent's original frame is now referenced by fewer processes, and when the **last** other sharer is gone the parent's fault finds an unshared page and **just makes the entry writable with no copy** (the +16,393 faults of `cow_fork.py` with nothing copied). While another worker still shares the original page, the parent's write copies the page. All numbers in (a)–(c) come from `sheet4_answers.py`; the mechanism in (d) was measured in `cow_fork.py` with one child.

**Grading.** Full: (a)–(c) numerically right plus a correct statement for (d) that a fault does not always imply a copy. Partial: (a)–(c) right, (d) missing or "always copies". None: assuming `fork` copies the whole 2 GiB.

</details>

## Exercise 9 ★★★ — Overcommit and a killed container (outcome 7)

(a) A machine has 16 GiB of RAM, 4 GiB of swap and `vm.overcommit_memory = 2` with `overcommit_ratio = 50`. What is `CommitLimit`? A process with 9 GiB of private writable memory calls `fork`. Predict whether `fork` succeeds and why, and what changes under mode 0. (b) A container with a 512 MiB cgroup limit exits with status 137 at random times; `free -m` inside it shows 14 GiB free; `memory.events` reads `max 4112, oom 3, oom_kill 3`. Explain each fact and give two fixes.

<details><summary>Solution</summary>

(a) CommitLimit = swap + ratio × RAM = 4 + 0.5 × 16 = **12 GiB** (the formula that matched this machine's reading in L08: 2,048 + 50% of 7,615 = 5,855 MiB). In strict mode the kernel charges the child's private writable memory as a new commitment: 9 + 9 = **18 GiB > 12 GiB**, so `fork` is predicted to **fail with ENOMEM** even though no page would be copied. Under mode 0 the heuristic only refuses requests that are obviously impossible, so the `fork` succeeds, and any shortage appears later, at write time, as an OOM kill. **The strict-mode failure of `fork` is not verified here**: it needs root to set `vm.overcommit_memory`, and the lecture only verified the mode-0 behaviour. (b) Status 137 = 128 + 9: `SIGKILL`. `oom_kill 3` confirms three kills by the OOM killer inside the cgroup; `max 4112` counts times the 512 MiB limit forced reclaim (the memory was under pressure long before the kill). `free` reads `/proc/meminfo`, which is the host view (L08 section 6 showed 7,615 MiB inside a 64 MiB cgroup), so 14 GiB free says nothing about this container's budget. Fixes: raise the memory limit or reduce the working set (find the leak or shrink caches); read `memory.max` and `memory.current` (not `free`) for sizing and alerts; or allow swap in the cgroup, which converts kills into slowness (the swap-allowed experiment held 200 MiB inside a 64 MiB limit).

**Grading.** Full: 12 GiB, the 18 GiB argument, the mode-0 contrast, and in (b) the three facts explained with two fixes. Partial: the numbers without the reasoning, or (b) fully right and (a) missing the doubled commitment. None: "137 means the process crashed" with no mention of SIGKILL, or reading `free` as the container's memory.

</details>
