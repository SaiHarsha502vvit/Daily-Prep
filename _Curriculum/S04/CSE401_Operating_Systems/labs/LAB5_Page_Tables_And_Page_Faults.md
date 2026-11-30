> **Navigation**: [← B3-OS syllabus](../README.md) · Weeks 7–8 · Lectures: [L07 Address spaces, paging and the TLB](../lectures/L07_Address_Spaces_Paging_And_The_TLB.md), [L08 Page faults, copy-on-write and memory pressure](../lectures/L08_Page_Faults_Copy_On_Write_And_Memory_Pressure.md) · Exercises: [Sheet 4](../exercises/SHEET4_Virtual_Memory.md)

# Lab 5 — Page Tables and Page Faults

| | |
| --- | --- |
| **Goal** | Split addresses and walk page tables by hand, then in code; watch the TLB model reward locality; count real page faults on your machine, predict first; implement the translation walk and two page-replacement policies and have a checker grade them. |
| **Outcomes tested** | B3-OS outcome 7 |
| **Time** | about 4 hours |
| **Environment** | Linux or WSL2 Ubuntu 24.04, Python 3.12 (3.10 or newer works). Nothing to install or download. Step 6 additionally needs `systemd-run --user` (present on Ubuntu 24.04 under WSL2 with systemd); if yours refuses, skip it and say so in your notes. |
| **Files** | Everything is in [`lab5/`](lab5/): the measurement scripts `split_address.py`, `hand_translate.py`, `pagetable_size.py`, `tlb_sim.py`, `same_address.py`, `touch_faults.py`, `cow_fork.py`, `file_map_share.py`, `major_fault.py`, `overcommit.py`, `segv.py`, `eat_memory.py`, `oom_demo.py`, `meminfo_vs_cgroup.py`, the helper `memlib.py`; the page-table format `vm_format.py` (read it, do not edit it); your starter `lab5_student.py`; and the checker `check_lab5.py` |
| **Graded by** | `python3 check_lab5.py lab5_student.py` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | WSL2 Ubuntu 24.04, kernel 6.6.87, Python 3.12.3, 12 logical CPUs, 7,615 MiB RAM, 2,048 MiB swap. Fault counts differ by a few between runs and machines; the graded checks are exact and deterministic. |

## Setup

From this course's `labs/` folder (in WSL the repository is under `/mnt/<drive>/...`):

```bash
cp -r lab5 ~/os-lab5 && cd ~/os-lab5
python3 --version        # expected: Python 3.12.x
getconf PAGESIZE         # expected: 4096
```

## Step 1 — Split and translate by hand

```bash
python3 split_address.py 0x7ffd1c2a9f48 0x400000 0x1000
python3 hand_translate.py
```

**Expected output (first command, then the first five lines of the second):**

```text
va=0x007ffd1c2a9f48  L4=255 L3=500 L2=225 L1=169  offset=0xf48 (3912)
va=0x00000000400000  L4=  0 L3=  0 L2=  2 L1=  0  offset=0x000 (0)
va=0x00000000001000  L4=  0 L3=  0 L2=  0 L1=  1  offset=0x000 (0)
va 0x2a7c = page 2, offset 0xa7c -> frame 5 -> pa 0x05a7c
va 0x1000 = page 1, offset 0x000 -> frame 7 -> pa 0x07000
va 0x0fff = page 0, offset 0xfff -> frame 3 -> pa 0x03fff
va 0x3000 = page 3, offset 0x000 -> page 3 is not mapped: page fault
va 0x4004 = page 4, offset 0x004 -> frame 12 -> pa 0x0c004
```

**Do:** before running, split `0x7ffd1c2a9f48` on paper (four 9-bit indices above a 12-bit offset: shift right by 39, 30, 21, 12 and mask with `0x1FF`). **Check:** your four indices must be 255, 500, 225, 169.

The rest of `hand_translate.py` shows why paging beat segments: with 32 KiB free in two 16 KiB holes, a 24 KiB segment fails and six 4 KiB pages fit.

## Step 2 — How big is a page table?

**Predict:** the flat table for 48-bit addresses, 4 KiB pages and 8-byte entries; then the tree for a process with 256 KiB of code, an 8 MiB heap and a 2 MiB stack at the top of the user half. Run:

```bash
python3 pagetable_size.py
```

**Expected output:**

```text
virtual pages in a 48-bit space: 2^36 = 68,719,476,736
flat table: 68,719,476,736 entries x 8 B = 549,755,813,888 B = 512 GiB per process

sparse process: 256 KiB text + 8 MiB heap + 2 MiB stack
tables per level (root, L3, L2, L1 leaf): [1, 2, 2, 6]
tree size: 11 tables x 4096 B = 45,056 B = 44 KiB
flat/tree ratio: 12,201,612x

fully mapped 1 GiB: tables per level: [1, 1, 1, 512] -> 2060 KiB of tables for 1048576 KiB of data (0.20% overhead)
```

**Check:** explain the `6` in `[1, 2, 2, 6]` (how many 2 MiB leaf-table spans do the three regions touch?) and why a *dense* process pays only 0.2%.

## Step 3 — The TLB model

```bash
python3 tlb_sim.py
python3 tlb_sim.py random-replacement
```

**Expected output (the hit-rate table; the EAT and reach tables follow it):**

```text
region 64 MiB, 1,000,000 accesses; hit rate in %
pattern             4 KiB pages,   64 entries |     4 KiB pages, 2560 entries |  2048 KiB pages,   64 entries |
sequential                          99.80 |                     99.80 |                    100.00 |
stride 64 B                         98.44 |                     98.44 |                    100.00 |
stride 4096 B                        0.00 |                      0.00 |                    100.00 |
random                               0.40 |                     15.51 |                    100.00 |
...
stride 4096 B, 2560 entries, random replacement: 0.16% hits (LRU: 0.00%)
```

**Do:** before running, predict the `sequential` and `random` cells from "accesses per page" and "entries / pages". **Check:** 511/512 = 99.80%; 64/16,384 = 0.39%. This is a model: it says nothing about the speed of a real TLB, which cannot be timed reliably from Python.

## Step 4 — Predict, then run: faults when touching memory

Mapping 64 MiB and writing one byte per page: write your prediction for the number of faults and for the change in `VmRSS` **before** you run.

```bash
python3 same_address.py
python3 touch_faults.py
```

**Expected output (`touch_faults.py`; the interpreter's own few hundred faults and addresses differ):**

```text
prediction: 64 MiB / 4096 B = 16384 pages -> about 16384 minor faults to write each page once
after mmap, nothing touched: VmSize    81088 kB  VmRSS  10112 kB
after reading every page:    VmSize    81088 kB  VmRSS  10112 kB  minor faults +16386  major +0
after writing every page:    VmSize    81088 kB  VmRSS  75648 kB  minor faults +16384  major +0
second write pass:                                       minor faults +0
```

**Check:** the write pass must show +16,384 (within a few) and RSS growth of 65,536 kB. `same_address.py` must print the same virtual address in parent and child with different contents. Then run `python3 major_fault.py` (expected: about 256 major faults on a cold cache, 0 when warm) and `python3 segv.py` (expected: `returncode -11 = SIGSEGV`).

## Step 5 — Predict, then run: copy-on-write after fork

The parent owns 64 MiB, forks; the child writes 2,048 pages. **Predict** the child's faults and the growth of its `Private_Dirty`.

```bash
python3 cow_fork.py
python3 file_map_share.py
```

**Expected output (`cow_fork.py`):**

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

**Check:** child writes 2,048 pages gives about 2,048 faults and exactly 8 MiB of `Private_Dirty`; `Pss` right after the fork is about half of `Rss`. `file_map_share.py` must show the child's `MAP_SHARED` write visible in the parent and its `MAP_PRIVATE` write invisible.

## Step 6 — Overcommit, memory pressure and the OOM killer

```bash
python3 overcommit.py
python3 meminfo_vs_cgroup.py
systemd-run --user --scope -q -p MemoryMax=64M python3 oom_demo.py
systemd-run --user --scope -q -p MemoryMax=64M -p MemorySwapMax=0 -p OOMPolicy=continue python3 oom_demo.py
```

The two limited runs are safe: the memory eater is confined to 64 MiB by the cgroup. **Expected shape:** `mmap 2 GiB` succeeds with `VmRSS` about 10 MiB, `mmap 64 GiB` is refused (exact `CommitLimit` depends on your RAM); run 1 finishes ("finished without being killed") with `memory.swap.peak` above 0 and `oom_kill 0`; run 2 ends with `eater returncode: -9 (shell status 137 )` and `oom_kill 1`. **Check:** run 1 held 200 MiB inside a 64 MiB limit; say where the other 136 MiB or so went. If `systemd-run` is refused on your machine, record the exact message in your notes and mark this step **not verified**.

## Step 7 — Graded Task A: the page-table walk

Read [`vm_format.py`](lab5/vm_format.py): a 24-bit virtual address (6-bit top index, 6-bit second index, 12-bit offset), 64-entry tables, entries with a present bit (bit 0), a writable bit (bit 1) and a frame number from bit 12 up. Open `lab5_student.py` and implement `translate(vaddr, page_table_root, write=False)`:

- return the physical address;
- raise `PageFault(vaddr, 1, "not_present")` if the top-level entry is not present, `PageFault(vaddr, 2, "not_present")` if the second-level entry is not present, and `PageFault(vaddr, 2, "protection")` for a store (`write=True`) to a page whose W bit is 0;
- raise `ValueError` if `vaddr` is outside `range(0, VA_LIMIT)`;
- never modify the tables.

The checker tries hand-picked boundaries (offsets `0x000` and `0xFFF`, the last page of one second-level table and the first of the next, the last page of the space), 2,000 random addresses in random page tables, every fault kind, an entry whose present bit is clear but which still holds a frame number, and out-of-range addresses.

## Step 8 — Graded Task B: page replacement

Implement `count_faults(refs, frames, policy)` for `"FIFO"` and `"LRU"`. First **predict by hand** the faults for the reference string `1 2 3 4 1 2 5 1 2 3 4 5` with FIFO and 3 frames and with 4 frames; most people expect the second number to be smaller. Then run the checker.

```bash
python3 check_lab5.py lab5_student.py ; echo "exit=$?"
```

**Expected when done:**

```text
[PASS] A translates mapped addresses (offsets 0 and 0xFFF, table boundary 63/64, last page): all 8 hand-picked addresses correct
[PASS] A matches an independent model on random page tables: 2000 random addresses in 300 random pages correct
...
[PASS] B FIFO, 3 frames, Belady string: got 9, expected 9
[PASS] B FIFO, 4 frames, Belady string (more frames, MORE faults): got 10, expected 10
[PASS] B LRU, 3 frames, Belady string: got 10, expected 10
[PASS] B LRU, 4 frames, Belady string: got 8, expected 8
...
RESULT: ALL PASS
exit=0
```

The checker prints 20 `[PASS]`/`[FAIL]` lines (9 for Task A, 11 for Task B). **How the checker was tested** (all three ways, on the machine above):

| Implementation | Result |
| --- | --- |
| The empty starter `lab5_student.py` | 20 of 20 checks fail (`NotImplementedError`); `RESULT: SOME FAILED`, exit 1 |
| Wrong: offset mask one bit too narrow (`PAGE_SHIFT - 1` bits) | fails the hand-picked and the random translation checks (for example `0xfff` gives `0x57ff`, wanted `0x5fff`); the fault checks and Task B pass; `SOME FAILED`, exit 1 |
| Wrong: LRU that does not refresh a page on a hit (so it is FIFO) | fails 4 checks (LRU 3 and 4 frames on the Belady string, LRU on the short string, and the random comparison: for example "LRU, 5 frames ... got 7, wanted 6"); FIFO checks and Task A pass; `SOME FAILED`, exit 1 |
| The reference solution below | 20 of 20 pass; `ALL PASS`, exit 0, also under `taskset -c 0,1` |

The checker contains no timing thresholds, so the two-core rule of the course guide is satisfied trivially.

<details><summary>Reference solution (open only after your checker passes or after a real attempt)</summary>

```python
from collections import OrderedDict, deque
from vm_format import PageFault, PAGE_SHIFT, INDEX_BITS, ENTRIES, VA_LIMIT, PRESENT, WRITABLE


def translate(vaddr, page_table_root, write=False):
    if not 0 <= vaddr < VA_LIMIT:
        raise ValueError(f"address {vaddr:#x} outside the {VA_LIMIT >> 20} MiB address space")
    offset = vaddr & ((1 << PAGE_SHIFT) - 1)
    low = (vaddr >> PAGE_SHIFT) & (ENTRIES - 1)
    top = vaddr >> (PAGE_SHIFT + INDEX_BITS)
    mem = page_table_root.mem
    e1 = mem.tables[page_table_root.frame][top]
    if not e1 & PRESENT:
        raise PageFault(vaddr, 1, "not_present")
    e2 = mem.tables[e1 >> PAGE_SHIFT][low]
    if not e2 & PRESENT:
        raise PageFault(vaddr, 2, "not_present")
    if write and not e2 & WRITABLE:
        raise PageFault(vaddr, 2, "protection")
    return ((e2 >> PAGE_SHIFT) << PAGE_SHIFT) | offset


def count_faults(refs, frames, policy):
    if policy == "FIFO":
        resident, order, faults = set(), deque(), 0
        for page in refs:
            if page in resident:
                continue
            faults += 1
            if len(resident) == frames:
                resident.discard(order.popleft())      # evict the oldest arrival
            resident.add(page)
            order.append(page)
        return faults
    if policy == "LRU":
        recent, faults = OrderedDict(), 0               # oldest use first
        for page in refs:
            if page in recent:
                recent.move_to_end(page)                # a hit refreshes the page
                continue
            faults += 1
            if len(recent) == frames:
                recent.popitem(last=False)              # evict the least recently used
            recent[page] = True
        return faults
    raise ValueError(f"unknown policy {policy!r}")
```

Why `translate` is correct: it splits the address with shifts and masks exactly as the format defines (the offset keeps the low 12 bits; the second index is the next 6; the top index is what remains), checks the present bit **before** trusting the frame number (a cleared present bit with leftover frame bits must fault), checks the W bit only in the leaf entry and only for stores, and builds the physical address from the frame and the untouched offset. Why the replacement code is correct: FIFO remembers arrival order and never reorders on a hit; LRU moves a page to the "newest" end on every hit, so the front of the `OrderedDict` is always the page unused for longest. The difference between the two is the single line `recent.move_to_end(page)`, and deleting it is exactly the second wrong implementation above.

</details>

## Questions to answer in your lab notes

1. In Step 4 the read pass caused about 16,386 faults but `VmRSS` did not move. What was mapped, and why did the write pass fault again?
2. In Step 5 the parent took 16,393 faults writing pages after the child had exited, although nothing was copied. What did each fault do?
3. Step 6, run 1 survived a 200 MiB program in a 64 MiB limit and run 2 did not. Which counters in `memory.events` differ, and what is the cost of the surviving run?
4. Using your Task B function, find a reference string and frame counts where adding a frame makes LRU worse. (You should not find one: explain why LRU cannot show the anomaly.)
5. In Task A the permission bit is checked only in the second-level entry. Name one hardware check that real x86-64 does at higher levels, or say what you would need to read to find out.

## Clean-up

```bash
cd ~ && rm -rf ~/os-lab5
```
