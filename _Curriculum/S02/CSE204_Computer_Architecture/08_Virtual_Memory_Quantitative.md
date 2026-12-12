# Chapter 08 — Virtual Memory: Quantitative Analysis

> [← 07 Cache Replacement and Write Policies](07_Cache_Replacement_Write_Policies.md) | [Course Index](README.md) | [Next → 09 IO Subsystems DMA](09_IO_Subsystems_DMA.md)

---

## The Problem: Parallel Programs Need Address Isolation

Two programs run simultaneously. Both assume their code starts at address 0x400000. Both have stacks at 0x7FFF0000. They can't share physical memory at these addresses — they'd overwrite each other.

**Virtual memory** gives each process its own private address space. The process sees virtual addresses (the illusion); the hardware and OS collaborate to translate them to physical addresses (the reality). This translation happens on every memory access — it must be fast.

CSE104 introduced the concept. This chapter derives the quantitative performance model: how TLB misses stall the pipeline, how to calculate AMAT with virtual memory, and how page table structures scale.

---

## Virtual-to-Physical Translation (Recap)

A virtual address (VA) is split into:

```
For 4KB pages (page size = 2^12 = 4096 bytes):
  VA = [ Virtual Page Number (VPN) | Page Offset ]
             [top bits]                [12 bits]

Translation:
  Physical Address = page_table[VPN] | page_offset
```

The page table maps VPN → PFN (Physical Frame Number). Each page table entry (PTE) is 8 bytes on x86-64.

**4-level page table (x86-64 with 48-bit VA space):**
```
VA[47:39] → PML4 table → entry points to PDPT
VA[38:30] → PDPT table → entry points to PD
VA[29:21] → PD table   → entry points to PT
VA[20:12] → PT table   → entry points to physical frame
VA[11:0]  → byte offset within page

Each level: 2^9 = 512 entries × 8 bytes = 4KB per table (fits in one page!)
Total to map 1 page: 4 page table entries (one per level) = 32 bytes overhead.
```

---

## The TLB: Cache for Address Translations

In a model with four uncached page-table levels, a walk reads four entries before the data access. Translation caches and page-walk caches can reduce that work. The ratio of memory accesses alone does not determine elapsed time.

**TLB (Translation Lookaside Buffer):** A small, fully-associative cache of recent VPN → PFN translations.

```
TLB hit:   VA → TLB lookup → PFN in 1 cycle → physical address → cache/DRAM
TLB miss:  VA → TLB lookup → MISS → page table walk (4 memory reads) → PFN → update TLB → cache/DRAM
```

**Typical TLB parameters:**
- L1 TLB (ITLB + DTLB): 64 entries, fully associative, 1-cycle lookup
- L2 TLB (shared): 1024-4096 entries, 4-way, 4-cycle lookup
- TLB entry: holds VPN, PFN, permission bits (R/W/X/U), valid bit, dirty bit

**TLB miss rate:** Depends on working set of pages. If you access 100 pages total and TLB has 64 entries: you'll miss 36 on first access (compulsory), then hit on re-access. If you access 1000 pages in random order with a 64-entry TLB: you miss frequently.

---

## AMAT with TLB: Full Formula

Every memory access now involves:
1. TLB lookup to get physical address
2. Cache lookup with physical address
3. Possible miss → DRAM

```
AMAT = TLB_hit_time + TLB_miss_rate × TLB_miss_penalty
       + Cache_hit_time + Cache_miss_rate × DRAM_penalty

More precisely (sequential):
AMAT = (TLB lookup) + (cache lookup) + possible misses...

Simplified with TLB assumed to happen in parallel with cache index:
AMAT = max(TLB_time, cache_index_time) 
       + TLB_miss_rate × TLB_miss_penalty
       + Cache_miss_rate × DRAM_penalty
```

When all index bits lie within the unchanged page offset, a virtually indexed, physically tagged cache can start the index lookup in parallel with translation.

```
VA[11:6] = cache set index (bottom bits are the same in VA and PA for page-indexed caches)
TLB translates VA[47:12] → PA[47:12] simultaneously
```

This is why L1 caches are designed to be **VIPT (Virtually Indexed, Physically Tagged)** — index with VA bits, tag with PA bits from TLB.

---

## Worked AMAT Calculation with TLB

**System parameters:**
- L1 TLB: 1 cycle, 1% miss rate
- L2 TLB: 10 cycles (for L1 TLB misses), 10% miss rate
- Page walk: 40 cycles (4 levels × 10 cycles each, L3 cache hit for page tables)
- L1 cache: 2 cycles, 5% miss rate
- DRAM: 150 cycles

```
TLB effective time per access:
= TLB_L1_hit_time + L1_miss_rate × (L2_time + L2_miss_rate × page_walk_time)
= 1 + 0.01 × (10 + 0.10 × 40)
= 1 + 0.01 × (10 + 4)
= 1 + 0.01 × 14
= 1 + 0.14
= 1.14 cycles average TLB overhead

Cache access time (physical address from TLB):
= L1_cache_time + L1_miss_rate × DRAM_penalty
= 2 + 0.05 × 150
= 2 + 7.5
= 9.5 cycles

Total AMAT = TLB_time + Cache_time = 1.14 + 9.5 = 10.64 cycles
```

Compare to without TLB (every access walks page table):
```
AMAT_no_TLB = 40 (page walk) + 2 + 0.05 × 150 = 49.5 cycles
```

**TLB provides 49.5 / 10.64 ≈ 4.65× speedup.** Without it, the translation alone would dominate.

---

## Page Table Walk: Memory Access Cascade

On a TLB miss, the hardware MMU (Memory Management Unit) walks the 4-level page table:

```
1. CR3 register → physical address of PML4 table
2. PML4[VA[47:39]] → physical address of PDPT  (1 memory access)
3. PDPT[VA[38:30]] → physical address of PD     (1 memory access)
4. PD[VA[29:21]]   → physical address of PT     (1 memory access)
5. PT[VA[20:12]]   → PFN (physical frame number) (1 memory access)
6. Physical address = PFN | VA[11:0]
7. Update TLB with this VPN→PFN mapping
```

**Page table entries are ALSO cached in L1/L2/L3!** The 4 memory reads for a page walk typically hit the cache (page tables are repeatedly accessed):

```
Page walk latency:
  4 accesses × L3 cache hit (if page tables in L3, 40 cycles each) = 160 cycles (worst case)
  4 accesses × L2 cache hit (common) = 4 × 15 = 60 cycles (typical)
  4 accesses × L1 cache hit (for hot page tables) = 4 × 2 = 8 cycles (best case)
```

For processes with small virtual memory footprints, all page table entries fit in L1/L2 and the TLB miss cost is just ~10-20 cycles, not 150.

---

## Huge Pages: Trading TLB Reach for Flexibility

**Standard 4KB pages:** A 64-entry TLB covers 64 × 4KB = 256KB of virtual address space.

**Huge pages (2MB = 2^21):** A 64-entry TLB covers 64 × 2MB = 128MB. A huge page removes one level of the page table (entries in PD map directly to physical 2MB frames, skipping the PT level).

```
Coverage comparison (64-entry TLB):
  4KB pages:    256KB — easily exhausted by any real application
  2MB pages:    128MB — covers most database buffer pools
  1GB pages:    64GB  — entire working set of many server apps
```

**When to use huge pages:**
- Database buffer pools (PostgreSQL, Oracle: 16GB+ buffer = 8192+ 2MB pages — still manageable)
- JVM heap (Java applications with -XX:+UseHugePages on Linux)
- HPC/ML workloads with large contiguous working sets

**Cost:** Less flexible memory allocation (must allocate 2MB-aligned chunks), harder to support sparse virtual address spaces.

**Linux transparent huge pages (THP):** The kernel automatically promotes 4KB regions to 2MB pages when a process's memory access patterns suggest it would benefit. Java applications often see 20-30% speedup from THP on TLB-heavy workloads.

---

## Page Faults and Their Cost

**Page fault.** Translation or an access-permission check traps to the operating system. A legal nonpresent page can be backed by a file or swap, or may need a fresh zero-filled frame. An illegal access can fail without being retried.

```
One possible handler for a legal page backed by storage:
1. Trap to the kernel and check the mapping and permissions.
2. Obtain a physical frame and read the page into it.
3. Update the page table and perform any required translation invalidation.
4. Resume the faulting instruction.
```

A fault that needs storage I/O can take much longer than a fault served entirely in memory. The comparison below uses illustrative timings.

**Compare to everything else:**
```
TLB hit:       1 cycle         (0.33 ns at 3 GHz)
TLB miss:     10-40 cycles    (3-13 ns)
L1 cache miss + L3 hit: 40 cycles (13 ns)
L1 cache miss + DRAM:  150 cycles  (50 ns)
Page fault:  5,000,000 cycles  (1.7 ms)
```

In this illustration the storage-backed fault takes roughly 33,000 times as long as the 150-cycle data access.

**Swap thrashing** occurs when demand repeatedly evicts pages shortly before they are needed again, so paging occupies much of the workload's time. Working-set size and locality determine whether this happens.

---

## Context Switch Cost: TLB Flush

When the OS switches from Process A to Process B:

**Problem:** TLB entries from Process A are still present. Process B's virtual addresses might map to different physical addresses — using A's TLB entries for B's accesses would be catastrophic (wrong physical addresses, security violation).

**Simple solution:** Flush the entire TLB on context switch (invalidate all entries).
- Cost: Every process restart has 100% TLB miss rate for first accesses.
- At 64-entry TLB, 1% miss rate normally: after flush, need 64 new misses to refill.

**Better solution: ASID (Address Space ID)**
Add an 8-bit ASID to each TLB entry. Only hit on TLB entry if both VPN AND ASID match.

```
TLB entry: { VPN, ASID, PFN, permissions, valid }
On context switch: load Process B's ASID into a CPU register
                   (no TLB flush needed!)
TLB lookup: match (VPN AND ASID) → coexistence of multiple processes' translations
```

**ASID is used in:** ARM (called ASID), RISC-V (ASID field in satp register), x86 (called PCID since Sandy Bridge 2011).

ASID tags let translations survive switches if the entries remain resident. In a model that flushes on each switch and then accesses 64 distinct pages with a 40-cycle refill penalty, the refill costs 2,560 cycles.

---

Use [Lab 3](labs/LAB3_Trace_TLB_Refills.md) to check the cold scan, repeated scan, and address-space switches.

## Section Challenge

> ### TLB and Virtual Memory Performance Analysis
>
> A system has: 4 KiB pages, a 64-entry fully associative L1 DTLB (1 cycle), a 512-entry L2 TLB (4 additional cycles), a page walk (20 additional cycles when needed), and an L1 data cache (2 cycles, 4% miss rate with 120 additional DRAM cycles). The timing model serializes these steps and excludes page faults.
>
> **Q1:** Calculate the effective AMAT assuming: L1 TLB miss rate = 2%, L2 TLB miss rate = 15% (of L1 misses).
>
> **Q2:** A process accesses 256 distinct resident pages in order, for 100 passes total. With a cold, fully associative 64-entry LRU TLB, how many misses occur?
>
> **Q3:** Use 2 MiB pages and 64 TLB entries. Find the reach for a contiguous, aligned 200 MiB working set. Compare the miss rate for a cyclic scan with the steady-state rate for independent uniform page accesses.
>
> **Q4:** A database has a 32 GiB working set and half of its pages are resident. Under independent uniform references and an offered rate of one million accesses per second, estimate the requested fault rate. If backing-store fetches take 1 ms and accesses are serialized, estimate the sustainable access rate ignoring hit time.
>
> **Q5 (Stretch):** A system WITHOUT ASID flushes the TLB on every context switch. It context-switches 10,000 times per second (a busy server). Each TLB refill requires 64 misses at 40 cycles each (page walk cost). At 3 GHz clock rate, what fraction of CPU time is spent on TLB refill after context switches? Explain what address-space tags can preserve when a process resumes.

<details>
<summary>Full answers</summary>

```
Q1: Full AMAT with TLB

TLB component:
AMAT_TLB = L1_TLB_time + L1_miss_rate × (L2_TLB_time + L2_miss_rate × page_walk)
         = 1 + 0.02 × (4 + 0.15 × 20)
         = 1 + 0.02 × (4 + 3)
         = 1 + 0.02 × 7
         = 1 + 0.14
         = 1.14 cycles

Cache component:
AMAT_cache = L1_cache_time + L1_miss_rate × DRAM_penalty
           = 2 + 0.04 × 120
           = 2 + 4.8
           = 6.8 cycles

Total AMAT ≈ TLB_overhead + AMAT_cache = 1.14 + 6.8 = 7.94 cycles

This is the result for the stated serial model. A design that overlaps parts of lookup needs a timing model for its actual critical paths.

──────────────────────────────────────────────────────

Q2: TLB misses for 256 pages, 100 rounds

The first pass has 256 cold misses. Between uses of a page, 255 other
distinct pages are accessed. A 64-entry fully associative LRU TLB has
already evicted that page by its next use. All 25,600 accesses miss.
These misses require page walks when all pages are present.

Q3: Huge pages and access order

64 entries cover 64 × 2 MiB = 128 MiB. The 200 MiB region needs 100
aligned huge pages and exceeds reach. A cold pass over the 100 pages
misses on all of them. A repeated cyclic pass still misses on every
access. Under independent uniform accesses after warm-up, the next
access hits with probability 64/100, so the miss rate is 36%. Reach
alone does not determine the miss rate.

Q4: Demand paging

If exactly half the pages are resident, independent uniform accesses
miss the resident set half the time. At an offered rate of one million
accesses per second, that would request 500,000 backing-store fetches
per second. A serial fetch at 1 ms per fault cannot sustain that load.
With serialized accesses and negligible hit time, each access takes
0.5 ms on average, for at most about 2,000 accesses per second. Actual
rates depend on locality, service time, and overlap.

Q5: ASID tags and context switches

Refill cost per switch is 64 × 40 = 2,560 cycles in the stated model.
At 10,000 switches per second, this is 25.6 million cycles per second,
about 0.85% of a 3 GHz core. ASID tags can keep translations across
switches, so resumed accesses can hit. Entries can still be evicted or
invalidated when mappings change.
```

</details>

---

## Common Misconceptions

**"Virtual memory makes programs slower"**
Virtual memory adds ~0.14 cycles overhead per memory access in the example above — about 2% overhead on AMAT. The TLB hit rate is >98% for most programs, making the overhead negligible. The benefits (isolation, overcommit, demand paging, mmap) far outweigh this.

**"A page fault is just a slow memory access"**
A page fault invokes operating-system handling. A fault may be resolved in memory, may need storage I/O, or may report an invalid access.

**"TLB flushing on every context switch is unavoidable"**
Address-space tags let different mappings coexist in the TLB. The OS still invalidates entries when required, for example when reusing a tag for a different address space.

---

## Connections

- **CSE104 Ch09 — Virtual Memory:** Introduced demand paging, COW, mmap, OOM killer. This chapter adds the quantitative model: AMAT with TLB, TLB miss rate analysis, page fault cost, huge pages.
- **Chapter 07 — Cache Replacement:** TLB is a fully-associative cache with LRU replacement — the same policies analyzed in Ch07 apply to TLB entries.
- **Chapter 10 — Performance Analysis:** Virtual memory overhead integrates into the full CPI model as TLB miss stall cycles.

---

> [← 07 Cache Replacement and Write Policies](07_Cache_Replacement_Write_Policies.md) | [Course Index](README.md) | [Next → 09 IO Subsystems DMA](09_IO_Subsystems_DMA.md)
