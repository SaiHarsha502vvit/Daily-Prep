> **Navigation**: [← B3-OS syllabus](../README.md) · Week 7 · Lab: [Lab 5](../labs/LAB5_Page_Tables_And_Page_Faults.md) · Exercises: [Sheet 4](../exercises/SHEET4_Virtual_Memory.md)

# L07 — Address Spaces, Paging and the TLB

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) explain what an address space gives a process (isolation, relocation, more addresses than RAM) and why a base register alone cannot give all three; (2) derive paging from base-and-bounds and segmentation by following external fragmentation; (3) split a virtual address into page number and offset and translate it through a page table by hand; (4) compute the size of a flat page table for a 48-bit address space and of a four-level tree for a sparse process; (5) compute hit rate, effective access time and TLB reach, and explain what huge pages change. |
| **Prerequisites** | B1-ARCH (addresses, memory, instructions); L02 (a process has its own memory) |
| **Reading** | OSTEP Ch 13 *Address Spaces*, Ch 15 *Address Translation*, Ch 18 *Introduction to Paging*, Ch 19 *Translation Lookaside Buffers*, Ch 20 *Advanced Page Tables* |
| **Why this matters** | Every pointer in your program is a virtual address, and the hardware translates each use of it. Section 1 shows one address holding two different values in two processes, section 6 shows a page table that would need 512 GiB shrink to 44 KiB, and section 8 shows a model of the translation cache going from a 99.80% hit rate to 0.00% when only the access stride changes. This lecture shows how an address is split and translated, why the tables are trees, and what the TLB and huge pages do about the cost. |
| **Time and route** | 2 hours lecture, 3 hours reading. Core path: sections 1 to 7. Deep dive: sections 8 and 9 (the simulator and huge pages; self-test task 2 needs them). Practice: six challenges, the self-test, then [Lab 5](../labs/LAB5_Page_Tables_And_Page_Faults.md). |
| **Verified on** | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3, 12 logical CPUs (AMD Ryzen 5 5600H). The scripts are in [`../labs/lab5/`](../labs/lab5/). The TLB sections are **simulations and arithmetic**: real TLB timing cannot be measured reliably from Python, so no measured TLB latency is claimed anywhere in this lecture. |

---

## Before you start

Three things from earlier are used all the time.

- **Hex and bits (B1-ARCH).** One hex digit is four bits, so `0xA7C` is 12 bits. Shifting left by 12 bits multiplies by 2^12 = 4,096.
- **Units.** 2^10 bytes is 1 KiB, 2^20 is 1 MiB, 2^30 is 1 GiB.
- **Weighted average.** If 3 of 4 trips take 10 minutes and 1 takes 50, the average is (3 × 10 + 1 × 50) / 4 = 20 minutes.

## The big picture

```mermaid
flowchart LR
    D["Isolation, relocation, more addresses than RAM"] --> B["Base and bounds, then segments: holes appear"]
    B --> P["Fixed-size pages: any frame fits any page"]
    P --> T["Translate: split, look up, check, glue"]
    T --> F["A flat table is far too big"]
    F --> R["A tree of tables: empty branches cost nothing"]
    R --> L["The TLB caches translations"]
    L --> H["Locality and reach set the hit rate; huge pages raise reach"]
```

**How to read this diagram.** Start at the left box and follow the arrows. Sections 1 to 3 build paging, section 4 does the arithmetic, sections 5 and 6 shrink the table, and sections 7 to 9 make translation fast.

**Three questions lead through the lecture.** What does an address space give a program, and how do pages deliver it? How can the tables be small? How does translation stay fast?

**The whole lecture in a few sentences.** Programs need isolation, relocation and more addresses than RAM, and an address space gives all three by translating every address. Fixed-size pages avoid the holes of segments, and a page number plus an offset make translation arithmetic. A flat table is far too big, so x86-64 uses a four-level tree whose empty branches cost nothing, and a TLB caches translations so that walks are rare. Locality and TLB reach decide how well that works, and huge pages raise the reach.

---

## 1. The problem: many programs, one memory

Early machines ran one program at a time and gave it all of memory; the program's addresses were physical addresses. The moment two programs share a machine, three demands appear at once.

| Demand | Meaning | What breaks without it |
| --- | --- | --- |
| **Isolation** | A program cannot read or write another program's memory (or the kernel's), except where the kernel maps a region into both on purpose | One bug or one attacker corrupts everything |
| **Relocation** | A program can be loaded wherever memory is free and still use the addresses it was compiled with | Programs must be linked for a fixed place, so two programs cannot both live at "address 0x400000" |
| **More addresses than RAM** | A program may use an address range larger than the memory that is physically free (L08 shows how) | The program must fit in whatever is left |

The idea that delivers all three is the **address space**: each process sees a private range of **virtual addresses**, and the hardware (the memory management unit, MMU) translates every address the program uses into a **physical address** on its way to RAM. A program does not normally see the physical address. Run [`same_address.py`](../labs/lab5/same_address.py): a process stores a string, forks, and the child overwrites the string through the same virtual address.

```text
parent pid 529: buffer at virtual address 0x737e17b1b430: b'parent says hello'
child  pid 530: buffer at virtual address 0x737e17b1b430: b'child wrote this!'
parent after child exits: address 0x737e17b1b430 still holds b'parent says hello'
```

One address, two values. The two processes use the same *number*, and the hardware sends it to two different places in RAM. That is isolation and relocation in one picture: the kernel may place the child's memory anywhere, and the program is none the wiser. (The address itself changes between runs, `0x7dbef3b1be30` in another run, because the kernel randomises where it places things in virtual memory: ASLR.)

Everything in this lecture answers one question: **how can the hardware translate every load, store and instruction fetch, billions of times a second, without making memory twice as slow?**

## 2. Base and bounds, then segments

The simplest translation uses two registers. **Base** holds where the process's memory starts in RAM; **bounds** holds its size. For every access: if `vaddr >= bounds`, raise a fault; otherwise the physical address is `base + vaddr`. Relocation is free (change `base`), isolation is a comparison, and the cost is one add and one compare in hardware.

It fails the third demand and wastes memory. The process must be **contiguous** in RAM, and the whole range between its code, its heap and its stack, mostly unused, is reserved because the heap grows up and the stack grows down inside one block. A process that touches 2 MiB of a 1 GiB range still holds 1 GiB.

**Segmentation** gives each part (code, heap, stack) its own base-and-bounds pair, so unused space between them costs nothing and parts can be placed independently. But segments have different sizes, and variable-sized pieces cause **external fragmentation**: free memory exists but is cut into holes none of which fits the request. Run [`hand_translate.py`](../labs/lab5/hand_translate.py), part 2: four 16 KiB processes fill 64 KiB of memory; the first and third exit.

```text
free after A and C exit: holes [(0, 16), (32, 16)] (start KiB, size KiB), total 32 KiB
new 24 KiB process, segments: FAILS although 32 KiB are free
same memory as 4 KiB pages: 24 KiB needs 6 frames, 8 frames are free -> fits
```

Thirty-two KiB are free, but not in one piece. The operating system could **compact** memory (copy processes together), which costs a great deal of copying. The last line of the output is the way out: **if every allocation unit has the same size, any free unit fits any request**, and the holes problem cannot arise. Cut physical memory into fixed-size **frames**, cut virtual memory into **pages** of the same size, and let any page live in any frame. That is paging.

## 3. Paging: fixed-size pieces

A page is 4 KiB on x86-64 and on most ARM Linux systems (check: `getconf PAGESIZE` prints `4096` here). A virtual address has two parts:

```text
virtual address (16 bits, as in the toy example below)
 15          12 11                     0
+--------------+------------------------+
| page number  |  offset in the page    |      4 KiB pages: 12 offset bits
+--------------+------------------------+
```

The **offset** is untouched by translation: byte 0xA7C of a page is byte 0xA7C of whatever frame holds it. Only the **virtual page number** (VPN) is looked up. The operating system keeps, per process, a **page table** that maps VPN to **physical frame number** (PFN), plus control bits: *present* (is the page in RAM at all?), *writable*, *user-accessible*. The hardware reads the entry, checks the bits and builds the physical address as `PFN << 12 | offset`. If the entry says "not present" or the access violates a permission bit, the hardware raises a **page fault**, and the kernel runs (L08).

Paging trades the problem. There is no external fragmentation, but there is **internal fragmentation**: a region of 5,000 bytes occupies two 4 KiB pages, and the second is mostly empty. A process with regions of 10,000, 20,000 and 5,000 bytes needs 3 + 5 + 2 = 10 pages = 40,960 bytes for 35,000 bytes of data, wasting 5,960 bytes. On average half a page per region is lost, a small, bounded price.

## 4. Translating by hand

The procedure for any page size is the same four steps: (1) split the address, (2) look up the VPN, (3) check the entry's bits, (4) glue the PFN to the offset. Take a 16-bit space with 4 KiB pages (4-bit VPN, 12-bit offset) and the page table `{0: 3, 1: 7, 2: 5, 3: unmapped, 4: 12}`. Translate `0x2A7C`: the VPN is the top four bits, `0x2`; the offset is `0xA7C`; entry 2 holds frame 5, so the physical address is `5 << 12 | 0xA7C = 0x5A7C`. Check by running part 1 of `hand_translate.py`:

```text
va 0x2a7c = page 2, offset 0xa7c -> frame 5 -> pa 0x05a7c
va 0x1000 = page 1, offset 0x000 -> frame 7 -> pa 0x07000
va 0x0fff = page 0, offset 0xfff -> frame 3 -> pa 0x03fff
va 0x3000 = page 3, offset 0x000 -> page 3 is not mapped: page fault
va 0x4004 = page 4, offset 0x004 -> frame 12 -> pa 0x0c004
```

Note the second and third lines: addresses `0x0FFF` and `0x1000` are *neighbours* in virtual memory and land in frames 3 and 7, far apart in RAM. A program sees one contiguous range; physical memory is a patchwork. Note also that the offset's width decides the page size: **offset bits = log2(page size)**, and every remaining high bit is page number.

```mermaid
sequenceDiagram
    participant CPU as CPU (running a load)
    participant MMU as MMU (hardware)
    participant PT as Page table (in RAM)
    participant RAM as Physical RAM
    CPU->>MMU: virtual address 0x2A7C
    MMU->>MMU: split: page 2, offset 0xA7C
    MMU->>PT: read entry 2
    PT-->>MMU: present, writable, frame 5
    MMU->>MMU: check bits, form 5 shifted left 12, OR offset = 0x5A7C
    MMU->>RAM: read physical address 0x5A7C
    RAM-->>CPU: the data
```

**How to read this diagram.** Time runs downward. The program issues a virtual address; the MMU splits it, fetches the page-table entry from memory, checks the permission bits and only then sends the physical address to RAM. The thing to notice is that **the page-table read is itself a memory access**: translation, done naively, doubles the cost of every load and store. Sections 5 to 7 are about that cost and the size of the table.

To practise with real 48-bit addresses the script [`split_address.py`](../labs/lab5/split_address.py) cuts an address into the four 9-bit indices of x86-64 (Section 6) and the offset:

```text
va=0x007ffd1c2a9f48  L4=255 L3=500 L2=225 L1=169  offset=0xf48 (3912)
va=0x00000000400000  L4=  0 L3=  0 L2=  2 L1=  0  offset=0x000 (0)
va=0x00000000001000  L4=  0 L3=  0 L2=  0 L1=  1  offset=0x000 (0)
```

---

🔬 **Section Challenge — Translation by hand**

**Challenge 1 (Calculation):** A 32-bit address space uses 4 KiB pages. Translate `0x00403A10` when virtual page `0x403` is mapped to frame `0x1F`. Give page number, offset and physical address.

<details><summary>Answer</summary>

The offset is the low 12 bits, `0xA10`; the page number is the remaining 20 bits, `0x00403A10 >> 12 = 0x403`. The entry gives frame `0x1F`, so the physical address is `0x1F << 12 | 0xA10 = 0x1FA10` (checked by running the arithmetic).

</details>

**Challenge 2 (Reasoning):** A process has regions of 10,000, 20,000 and 5,000 bytes. How much memory does it occupy with 4 KiB pages, how much is wasted, and why is that waste called *internal* fragmentation?

<details><summary>Answer</summary>

3, 5 and 2 pages, ten in total: 40,960 bytes for 35,000 bytes of data, so 5,960 bytes are wasted (checked by running the arithmetic). The waste is *inside* allocated units, in the unused tail of each region's last page, as opposed to external fragmentation, where the waste is *between* allocations. Each region wastes up to one page minus one byte and half a page on average, so the total is bounded by the number of regions times the page size.

</details>

---

## 5. Why a flat page table is too big

The simplest page table is an array with one entry per virtual page, indexed by VPN. How big is it for a 64-bit machine? Most x86-64 systems use 48 of the 64 address bits (newer processors can add a 57-bit mode, section 6; this machine's `/proc/cpuinfo` says `address sizes : 48 bits physical, 48 bits virtual`). With 4 KiB pages that is 2^36 pages; with 8-byte entries ([`pagetable_size.py`](../labs/lab5/pagetable_size.py)):

```text
virtual pages in a 48-bit space: 2^36 = 68,719,476,736
flat table: 68,719,476,736 entries x 8 B = 549,755,813,888 B = 512 GiB per process
```

**512 GiB of page table per process**, on a machine with 8 GiB of RAM, and one such table for every process. Even a 32-bit space with 4-byte entries needs 2^20 × 4 B = 4 MiB per process, 400 MiB for a hundred processes, before any of them has stored data. The flat table is also wasteful in a deeper way: a typical process uses a few megabytes spread over three small regions (code, heap, stack) and the entries for the other 2^36 pages are all "not present". We store a table that is almost entirely empty.

## 6. The fix: a tree of tables

Treat the page number as several smaller indices and let each index select an entry in a **smaller table**. The key trick: if an entry in an upper table is "not present", the whole subtree below it **does not exist** and costs nothing. x86-64 splits the 36-bit page number into four 9-bit indices. A table has 2^9 = 512 entries of 8 bytes = 4,096 bytes, exactly one page, so tables are allocated by the same page allocator as data.

```mermaid
flowchart TD
    VA["48-bit virtual address: L4 index (9 bits), L3 index (9), L2 index (9), L1 index (9), offset (12)"]
    CR3["Page-table base register (CR3) holds the frame of the L4 table"]
    L4["L4 table: entry [L4 index] gives frame of an L3 table"]
    L3["L3 table: entry [L3 index] gives frame of an L2 table"]
    L2["L2 table: entry [L2 index] gives frame of an L1 table"]
    L1["L1 table: entry [L1 index] gives frame of the data page"]
    PA["Physical address: data frame shifted left 12, OR offset"]
    VA --> CR3
    CR3 --> L4 --> L3 --> L2 --> L1 --> PA
    L4 -.->|"entry not present at any level: page fault"| Fault["Page fault: the kernel decides what happens"]
```

**How to read this diagram.** The register points at the root table; each level's entry points at the next table, and the last level's entry points at the data page. The walk is four dependent memory reads, then the data access itself. The thing to notice is the dotted exit: at **any** level a not-present entry stops the walk, which is how a huge unused range costs one empty entry instead of millions.

How much does the tree save? [`pagetable_size.py`](../labs/lab5/pagetable_size.py) counts the tables a sparse process really needs: 256 KiB of code near 4 MiB, an 8 MiB heap and a 2 MiB stack just below the top of the user half.

```text
sparse process: 256 KiB text + 8 MiB heap + 2 MiB stack
tables per level (root, L3, L2, L1 leaf): [1, 2, 2, 6]
tree size: 11 tables x 4096 B = 45,056 B = 44 KiB
flat/tree ratio: 12,201,612x
```

Eleven tables, **44 KiB instead of 512 GiB**. Read the count: one root; two L3 tables (code and heap share one; the stack, at the far end of the space, needs another); two L2 tables for the same reason; and six leaf tables (one for the code, four for the 8 MiB heap, one for the stack: each leaf table maps 512 pages = 2 MiB). The two distant regions cost a separate chain of tables each, a few KiB, which is what "sparse" costs.

The tree is not free when the space is dense. A fully mapped 1 GiB region:

```text
fully mapped 1 GiB: tables per level: [1, 1, 1, 512] -> 2060 KiB of tables for 1048576 KiB of data (0.20% overhead)
```

0.2% overhead: one 8-byte entry per 4 KiB page is 1/512 of the data. The costs the tree adds are different ones: **time** (four dependent reads per translation instead of one, so a cache for translations is no longer optional) and **complexity**. Other designs exist (inverted page tables indexed by frame, hashed tables); x86-64 chose the radix tree, and Linux also keeps its own software view of the address space, the list of mapped regions (VMAs) shown in `/proc/PID/maps`, which says what *should* be in a page when a fault arrives (L08).

Newer x86-64 processors can add a fifth level (57-bit addresses, 128 PiB); this machine reports 48 bits, so the five-level mode is **not verified here**.

---

🔬 **Section Challenge — Page-table size**

**Challenge 3 (Calculation):** A process on a 32-bit machine uses a flat page table with 4 KiB pages and 4-byte entries. How big is the table, and what is the cost for 100 processes? Then split the 20-bit page number into two equal levels: what is the size of one table, and why is that a convenient number?

<details><summary>Answer</summary>

2^20 pages × 4 B = 4 MiB per process, so 400 MiB for 100 processes (checked by running the arithmetic). Two levels of 10 bits give 1,024 entries × 4 B = 4,096 B per table, exactly one page, so each table is allocated and mapped like a data page. A process using one small region needs one root table and one leaf table, 8 KiB instead of 4 MiB.

</details>

**Challenge 4 (Reasoning):** How many memory accesses does one `load` need on x86-64 when nothing is cached, and which of them can the processor do in parallel?

<details><summary>Answer</summary>

Five: four page-table reads (L4, L3, L2, L1) and the data read. None can overlap with another, because each table's address comes from the previous entry (the walk is a chain of dependent reads). This is the cost the TLB exists to avoid; hardware also keeps small caches of the upper levels, so real walks are cheaper than five full memory trips, which is **not measured here**.

</details>

---

## 7. The TLB: a cache for translations

Five memory accesses per load would make a computer five times slower, so the MMU keeps a small, very fast cache of recent translations: the **translation lookaside buffer** (TLB). It maps a virtual page number straight to its frame and permissions. Before walking, the MMU checks the TLB; a **hit** in the first-level TLB returns the frame in about a clock cycle (a typical figure, not measured here), a **miss** triggers the table walk, and the result is stored in the TLB (evicting an old entry). On x86 the walk is done by hardware; on some architectures (older MIPS, for example) a miss traps to software.

```mermaid
flowchart TD
    A["Program issues virtual address"] --> B["Split into page number and offset"]
    B --> C{"Page number in the TLB?"}
    C -->|"hit"| D["Frame from the TLB: no table access"]
    C -->|"miss"| E["Walk the page table (4 dependent reads on x86-64)"]
    E --> F{"Entry present and permission ok?"}
    F -->|"yes"| G["Insert translation into the TLB, evicting the least recently used"]
    G --> D
    F -->|"no"| H["Page fault: the kernel takes over"]
    D --> I["Physical address: frame and offset, access RAM or cache"]
```

**How to read this diagram.** Follow one access from the top. The diamond at the TLB is the whole story: the left, "hit" path involves no table at all; the "miss" path is the walk of Section 6, after which the translation is remembered. The thing to notice is the exit at the bottom right: a not-present page is discovered only on a miss, because a translation enters the TLB only after the walk found it valid. A write to a page whose cached entry says read-only also faults, on a hit, because the permissions travel with the entry.

**Why it works: locality.** A program that touches an address tends to touch nearby addresses next (**spatial locality**) and the same addresses again soon (**temporal locality**). One TLB entry covers a whole 4 KiB page, 512 consecutive 8-byte values, so scanning an array misses once per page and hits 511 times.

**Effective access time.** If a TLB lookup costs `t_tlb`, a memory access costs `t_mem`, a walk costs `L` memory reads (L = 4), and the hit rate is `h`:

`EAT = h × (t_tlb + t_mem) + (1 − h) × (t_tlb + L × t_mem + t_mem)`

With the illustrative values `t_mem = 100 ns` and `t_tlb = 1 ns` (assumptions chosen for round numbers, not measurements of this machine), a hit rate of 98% gives 0.98 × 101 + 0.02 × 501 = **109 ns**: about 8% slower than the 101 ns ideal. At 90% the formula gives 0.9 × 101 + 0.1 × 501 = 141 ns, about 40% slower. The cost of a miss is so large that a hit rate that sounds excellent still matters.

## 8. A TLB simulator

Real TLB behaviour cannot be observed reliably from a Python program: the interpreter's own memory traffic, the CPU's data caches and the OS all add noise far larger than a TLB miss, so any "measured TLB latency" from Python would be fiction. Instead, **simulate**: feed a TLB model the address trace of a pattern and count hits and misses. [`tlb_sim.py`](../labs/lab5/tlb_sim.py) implements a fully associative TLB with least-recently-used (LRU) replacement:

```python
class TLB:
    def __init__(self, entries):
        self.entries, self.map = entries, OrderedDict()   # vpn -> True, oldest first
        self.hits = self.misses = 0
    def access(self, vpn):
        if vpn in self.map:
            self.map.move_to_end(vpn); self.hits += 1       # refresh: most recently used goes last
        else:
            self.misses += 1
            if len(self.map) >= self.entries:
                self.map.popitem(last=False)                # evict the least recently used
            self.map[vpn] = True
```

Real TLBs are set-associative and hardware replacement is only approximately LRU, so the model captures the *shape* of the behaviour, not its exact numbers. **Predict before you read on.** Which of the four patterns below will hit least on the 2,560-entry TLB, and why? The bullets after the table answer it.

Four patterns over a 64 MiB region (16,384 pages of 4 KiB), 1,000,000 accesses of 8-byte elements: *sequential* (a scan), *stride 64 B* (one access per cache line), *stride 4096 B* (one access per page) and *random*. Three TLBs: 64 entries (a typical small first-level TLB size), 2,560 entries (this machine's `/proc/cpuinfo` line reads `TLB size : 2560 4K pages`), and 4 KiB pages replaced by 2 MiB pages with 64 entries (Section 9).

```text
region 64 MiB, 1,000,000 accesses; hit rate in %
pattern             4 KiB pages,   64 entries |     4 KiB pages, 2560 entries |  2048 KiB pages,   64 entries |
sequential                          99.80 |                     99.80 |                    100.00 |
stride 64 B                         98.44 |                     98.44 |                    100.00 |
stride 4096 B                        0.00 |                      0.00 |                    100.00 |
random                               0.40 |                     15.51 |                    100.00 |
```

Read the table row by row, with the arithmetic that predicts each cell.

- **Sequential: 99.80%.** One miss per page, 512 accesses per page: 511/512 = 99.8%. Any TLB size gives this, because the scan never returns to an old page.
- **Stride 64 B: 98.44%.** 64 accesses per page, one miss each: 63/64 = 98.44%. A larger stride means fewer accesses per translation.
- **Stride 4096 B: 0.00%**, even with 2,560 entries. Every access touches a new page, and the loop returns to a page only after visiting all 16,384 others. With LRU, the entry for a page is evicted before it is needed again (16,384 > 2,560): the **cyclic-scan pathology** of LRU: a cyclic scan over more pages than the TLB holds (here 6.4 times more) gives a hit rate of zero. Region size and access pattern decide together.
- **Random: 0.40% and 15.51%.** Each access is a uniform guess among 16,384 pages, so the chance that the page is among the `N` cached is about `N / 16,384`: 64/16,384 = 0.39%, 2,560/16,384 = 15.6%. The simulation agrees. Random access over a region far larger than the TLB reach is the worst realistic case (hash tables, graph traversal, pointer chasing).

Feed the hit rates into the formula of Section 7:

```text
Effective access time (t_mem = 100 ns, t_TLB = 1 ns, 4-level walk), 4 KiB pages, 64 entries:
  sequential      h = 0.9980  EAT =   101.8 ns
  stride 64 B     h = 0.9844  EAT =   107.2 ns
  stride 4096 B   h = 0.0000  EAT =   501.0 ns
  random          h = 0.0040  EAT =   499.4 ns
```

The same program, with the same number of instructions, differs by up to **five times in modelled memory time** depending only on the access pattern. That is why loop order matters when traversing a 2-D array (row-major versus column-major access is the stride-8 versus stride-row-length case), and why data structures that keep related data on few pages are fast. The model also ignores the CPU's data caches, which hide part of a walk's memory reads, so real penalties are smaller than 5x; that effect is **not measured here**.

---

🔬 **Section Challenge — The TLB**

**Challenge 5 (Calculation):** With `t_mem = 100 ns`, `t_tlb = 1 ns` and a four-level walk, compute the effective access time at a hit rate of 98%, and the hit rate needed to keep the slowdown (compared with 101 ns for an always-hit) below 2%.

<details><summary>Answer</summary>

At 98%: 0.98 × 101 + 0.02 × 501 = 98.98 + 10.02 = **109.0 ns**, 7.9% above 101 ns (checked by running the arithmetic). For a 2% slowdown the budget is 2.02 ns above 101: each miss costs 501 − 101 = 400 ns extra, so the miss rate must be at most 2.02 / 400 ≈ 0.5%, a hit rate of **99.5%**.

</details>

**Challenge 6 (Reasoning):** The simulation gives 0% for stride 4096 B with 2,560 entries on a 64 MiB region. Would a 20,000-entry TLB fix it? Would changing LRU to random replacement change the result for the 2,560-entry TLB?

<details><summary>Answer</summary>

A TLB of 20,000 entries holds all 16,384 pages: after the first pass (16,384 compulsory misses) every access hits, so the rate approaches 100% over a long run. With random replacement the result changes from exactly 0% to a small positive number: a page survives the 16,384 accesses until its next use only if it is never chosen as the victim, with probability (1 − 1/2,560)^16,384 ≈ e^−6.4 ≈ 0.17%; `python3 tlb_sim.py random-replacement` prints `stride 4096 B, 2560 entries, random replacement: 0.16% hits (LRU: 0.00%)`. So random replacement avoids the *exact* zero but does not rescue the pattern: the working set (16,384 pages) is 6.4 times the TLB (2,560 entries). It is a known weakness of strict LRU on loops slightly larger than the cache, and one reason hardware replacement policies are not true LRU.

</details>

---

## 9. Huge pages and TLB reach

The number that tells you whether a TLB can cover your data is its **reach**: entries × page size. A larger page makes each entry cover more, so the reach grows without a bigger TLB. x86-64 offers 2 MiB pages (a leaf entry one level up, in the L2 table) and 1 GiB pages (one more level up); `/proc/cpuinfo` flags on this machine include `pse` and `pdpe1gb`, the hardware support for the two sizes. The reach, computed by `tlb_sim.py`:

```text
TLB reach = entries x page size:
     64 entries x         4 KiB =       0.25 MiB
   2560 entries x         4 KiB =      10.00 MiB
     64 entries x     2,048 KiB =     128.00 MiB
   1024 entries x     2,048 KiB =   2,048.00 MiB
      4 entries x 1,048,576 KiB =   4,096.00 MiB
```

(The entry counts for the huge-page rows are illustrative; real processors have separate, smaller structures per page size, which this machine's output does not reveal.) The last column of the Section 8 table already shows the effect: with 2 MiB pages the 64 MiB region is 32 pages, fewer than the 64 entries, so **every** pattern, even random, hits 100% after 32 compulsory misses. A database that randomly accesses a 64 GiB buffer pool is the real-world case: with 4 KiB pages, 2,560 entries reach 10 MiB, 0.015% of 64 GiB, so nearly every access misses; with 2 MiB pages, 1,024 entries reach 2 GiB, 3.1% of it, still a miss most of the time but a 200-fold improvement in coverage, and the walk is also one level shorter (L2 is the leaf).

Huge pages have costs. A 2 MiB page needs 2 MiB of *contiguous, aligned* physical memory, which fragmentation can make hard to find. A process that touches one byte of a huge page is charged 2 MiB (internal fragmentation grows 512-fold). Copy-on-write (L08) of an explicit hugetlbfs page copies the whole 2 MiB for a one-byte write; for a transparent huge page, recent kernels split the 2 MiB mapping into 4 KiB mappings and copy only the written 4 KiB (a one-off test on this kernel agreed: after one write in a forked child, `AnonHugePages` fell by 2 MiB and the child's private pages stayed under 1 MiB; that test is not in the lab folder). Linux offers **transparent huge pages** (the kernel promotes ranges automatically) and explicit **hugetlbfs**. This machine reads:

```text
$ cat /sys/kernel/mm/transparent_hugepage/enabled
always [madvise] never
$ grep -E 'Hugepagesize|AnonHugePages' /proc/meminfo
AnonHugePages:         0 kB
Hugepagesize:       2048 kB
```

`[madvise]` means huge pages are used only for ranges a program has asked for with `madvise(MADV_HUGEPAGE)`.

## 10. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Same code several times slower on large random data than on small data | Working set far larger than TLB reach; nearly every access walks the table | Hardware counters for dTLB misses (`perf stat -e dTLB-load-misses`; needs `perf` and permissions, **not verified here**); the simulation of Section 8 | Better locality (sort, block, pack); huge pages; smaller working set |
| Column-wise loop over a 2-D array much slower than row-wise | Stride equals row length: new page (and new cache line) per access | Swap loop order and compare | Traverse in memory order |
| Pointer to freed memory "works" in a test | The page is still mapped and holds old data; the MMU only checks page granularity | Run under a memory checker that unmaps or poisons freed memory | Fix the lifetime bug; do not rely on faults to find it |
| Memory use jumps after enabling huge pages | Each touched 2 MiB region is charged in full | Compare `RSS` before and after | Restrict huge pages to big, dense regions with `madvise` |
| A huge-page allocation fails with plenty of "free" RAM | No contiguous, aligned 2 MiB block is free (external fragmentation returns, one level up) | `/proc/meminfo`, `/proc/buddyinfo` | Reserve huge pages at boot; compaction settings |
| "Segmentation fault" at a plausible address | Access to a virtual page with no mapping, or a permission violation | `dmesg`, core file, `gdb` backtrace (L08) | Fix the pointer |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "Virtual memory means memory backed by disk." | It means translated addresses; every access is translated, whether or not anything is ever swapped (section 1). |
| "A TLB miss means the page is not in memory." | A miss costs a table walk, and the walk usually finds the page (section 7). |
| "A tree of tables must be bigger than one flat table." | Absent branches are never built, so only a fully mapped range pays for every table (section 6). |
| "Huge pages are always a win." | They need contiguous, aligned memory and charge 2 MiB per region touched (section 9). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Virtual address** | the number a program uses, translated by the MMU before it reaches RAM |
| **Page and frame** | a fixed-size piece of virtual memory, and the same-sized piece of RAM that can hold it |
| **Page table** | the per-process map from page number to frame, with permission bits |
| **TLB** | a small, fast cache of recent translations |
| **TLB reach** | entries times page size: how much memory the TLB can cover |
| **Internal fragmentation** | space wasted inside an allocated unit |

## 11. The lecture on one page

- One virtual address held two different strings, one in the parent and one in the child, so each process has its own mapping.
- Four 16 KiB processes in 64 KiB: after two exit, 32 KiB are free but a 24 KiB segment fails, while 4 KiB pages need 6 of the 8 free frames.
- Address `0x2A7C` is page 2, offset `0xA7C`; frame 5 gives `0x5A7C`.
- A flat table is 512 GiB for a 48-bit space, the sparse example needed 11 tables (44 KiB), and a fully mapped 1 GiB costs 0.2% extra.
- In the model, a scan hit 99.80%, stride 4096 B hit 0.00% on 2,560 entries and 100% with 2 MiB pages; modelled access time ran from 101.8 ns to 501.0 ns.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in parentheses.

1. With 4 KiB pages, a process maps exactly 3 MiB starting at the 2 MiB-aligned address `0x200000`. How many page tables does x86-64 need for it, and how many if it starts at `0x1FF000`? (6)
2. A TLB has 1,536 entries. A program makes random accesses over a 100 MiB array. Estimate the hit rate with 4 KiB pages and with 2 MiB pages. (8, 9)
3. Memory has free holes of 12, 8 and 4 KiB. Can a 16 KiB request be satisfied by a segment? By 4 KiB pages? (2)

<details><summary>Answers with reasons</summary>

1. 3 MiB is 768 pages. From `0x200000` they fall in two leaf tables (512 + 256 pages), under one table each at the three upper levels: 5 tables = 20 KiB. From `0x1FF000` the run starts at the last entry of one leaf table, so it needs three leaf tables: 6 tables = 24 KiB.
2. The array has 25,600 pages of 4 KiB. A random access finds its page cached with probability about 1,536 / 25,600 = 6%. With 2 MiB pages the array is 50 pages, which fit in 1,536 entries (reach 3,072 MiB), so after 50 misses almost every access hits.
3. No for a segment: the largest hole is 12 KiB, although 24 KiB are free. Yes for pages: 16 KiB needs 4 frames and 6 are free, and they need not be adjacent.

</details>

If all three are right, do [Lab 5](../labs/LAB5_Page_Tables_And_Page_Faults.md).

**Next:** L08 asks what happens when the entry says "not present": demand paging, minor and major page faults, copy-on-write after `fork`, swapping and the out-of-memory killer, all measured on this machine.

## Reading

- OSTEP Ch 13 *Address Spaces* and Ch 15 *Address Translation* (before this lecture).
- OSTEP Ch 18 *Introduction to Paging* and Ch 19 *Translation Lookaside Buffers* (before Lab 5, Task A).
- OSTEP Ch 20 *Advanced Page Tables* (for Section 6).

Chapter numbers and titles were checked against the OSTEP page (version 1.10); the contents summaries in this lecture are this course's own, not the book's. For how `mmap` maps cached file pages into an address space, see [I02 section 3.7](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#37-mmap--the-page-cache-mapped-into-your-address-space); for the cost of copying page tables in `fork`, see [I01 section 3.6](../../../../22_DevOps/internals/I01_What_Really_Happens_When_You_Type_ls.md#36-why-fork-gets-slower-as-your-process-gets-bigger--measured).
