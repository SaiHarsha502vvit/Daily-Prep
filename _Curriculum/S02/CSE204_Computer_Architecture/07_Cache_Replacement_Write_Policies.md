# Chapter 07 — Cache Replacement and Write Policies

> [← 06 Cache Design and AMAT](06_Cache_Design_AMAT.md) | [Course Index](README.md) | [Next → 08 Virtual Memory Quantitative](08_Virtual_Memory_Quantitative.md)

---

## The Problem: When the Cache Is Full, What Gets Evicted?

Cache has 4 ways per set. A fifth block needs to go in. Which of the four existing blocks do you throw out?

And when a processor writes to a memory location — does it write to the cache only, or immediately to DRAM too? If someone else reads that DRAM location, do they see the new value?

These two questions — **replacement policy** and **write policy** — complete the cache design. They determine correctness (memory consistency) and performance (hit rates under real workloads).

---

## Replacement Policies

When all ways in a set are valid and a new block must be loaded, the cache must evict one existing block. Which one?

### Random Replacement

**Rule:** Evict a randomly selected line.

**Advantage:** Zero hardware overhead (just a random number generator). No need to track access history.

**Performance:** Surprisingly good in practice — only slightly worse than LRU on most workloads. When the working set fits comfortably in the cache, all policies work equally well. When it doesn't, the differences matter.

**Used in:** ARM Cortex-A series (configurable), some L3 implementations.

---

### LRU — Least Recently Used

**Rule:** Evict the line that was accessed LEAST recently.

**Intuition:** Temporal locality means recently-used data is more likely to be needed again. Evict the "coldest" cache line.

**Implementation for 2-way:** One bit per set. Bit = 0 means "way 0 was used more recently." On access to way 0: bit → 1. On access to way 1: bit → 0. On eviction: evict way with the "oldest" access.

**Implementation for 4-way:** 6 bits of LRU state per set (full permutation needs log2(4!) = 4.6 bits → rounded to 6). Track ordering among 4 ways.

**For 16-way:** Full LRU requires log2(16!) ≈ 44 bits per set → impractical. Use **pseudo-LRU (PLRU)**:

```
Tree-PLRU for 4-way (3 bits, not 6):
       B
      / \
    B0   B1        Each bit points toward LRU direction
   / \   / \
  0   1 2   3     (ways)

Access way 2: B → right, B1 → right (way 2 was recently used)
Evict: follow bits toward "not recently used"
```

**LRU thrashing:** For a direct-mapped or 2-way cache with a working set just larger than cache size:
```
Access pattern: A, B, C, A, B, C, ... (A, B, C all in same set, 2-way cache)
LRU evicts the line not recently used:
  Access A: miss, load A (evict nothing)
  Access B: miss, load B
  Access C: miss, load C — evicts A (LRU)
  Access A: miss (A was evicted) — evicts B
  Access B: miss — evicts C
  Access C: miss — evicts A
→ 100% miss rate! (Belady's anomaly does NOT apply to LRU, but LRU still thrashes)
```

This is why 2-way often has the same performance as direct-mapped on stride-n patterns — LRU can't help when you're working with more unique blocks than cache ways.

---

### LFU — Least Frequently Used

**Rule:** Evict the line with the lowest access count.

**Problem:** A block accessed 1000 times yesterday and 0 times today stays forever (its count is 1000), blocking new data.

**Fix: Aging.** Periodically right-shift all counts (halve them) — old accesses lose influence over time.

**Used in:** TLBs, OS page replacement (approximated). Rarely in hardware cache due to counter maintenance overhead.

---

### NMRU — Not Most Recently Used

**Rule:** Randomly evict any line EXCEPT the most recently used one.

**One bit per set:** Tracks only "which line was accessed most recently." Evict any other.

**Approximates LRU with minimal hardware.** Used widely in L2/L3 caches as a practical compromise.

---

### Belady's Algorithm (Optimal, Not Implementable)

**Rule:** Evict the block whose NEXT USE is furthest in the future.

**Requires future knowledge** — not implementable in hardware, but used as a benchmark to evaluate real policies.

**Gap between LRU and Optimal:** For random access patterns, LRU achieves ~90-95% of Belady's optimal hit rate. For streaming (no reuse) patterns, both perform identically (both get 100% misses — no reuse regardless of policy).

---

## Write Policies

When the CPU writes to a cached memory location, what happens?

### Write-Through

**Rule:** Write simultaneously to the cache AND to the next level of memory (L2/DRAM).

```
CPU writes 42 to address 0x100:
  Cache[set][way].data[offset] ← 42
  DRAM[0x100] ← 42              (also written immediately)
```

**Advantage:** Memory is always up to date. No need to write dirty lines back on eviction — just drop the cache line.

**Disadvantage:** Every write goes all the way to DRAM (or next cache level) — high write bandwidth usage.

**Optimization: Write buffer.** A small queue (16-32 entries) between cache and next level. CPU writes go into the write buffer (fast — 1 cycle); the write buffer drains to memory asynchronously. CPU doesn't stall unless the write buffer is full.

**Used in:** L1 caches of many processors (because write-through simplifies cache coherence in multi-core systems).

---

### Write-Back

**Rule:** Write ONLY to the cache. The modified line is marked **dirty**. The write to memory is deferred until the dirty line is evicted.

```
CPU writes 42 to address 0x100:
  Cache[set][way].data[offset] ← 42
  Cache[set][way].dirty ← 1     (mark as modified)
  // DRAM not updated yet

Later, when this line is evicted:
  DRAM[0x100] ← cache_line.data  // write back dirty data
```

**Advantage:** Multiple writes to the same cache line → only ONE write to memory (when evicted). Dramatically reduces write traffic.

**Disadvantage:** Memory is NOT always up to date. On cache miss/eviction, must write dirty line back before loading new line → write-back overhead on eviction.

**Dirty bit:** One additional bit per cache line to track whether the line has been modified. If dirty = 1, must write back on eviction. If dirty = 0 (clean), just discard.

**Used in:** L2 and L3 caches universally. Many L1 data caches (especially in high-performance designs).

---

### Write Policy on Cache Miss

What happens when you write to a location NOT in the cache?

**Write-allocate (fetch on write):**
1. Load the cache line from memory into the cache.
2. Write the new value to the cache line.
3. Mark dirty (if write-back).

**Justification:** Spatial locality — you'll probably write to adjacent bytes soon. Load the whole 64-byte line now.

**No-write-allocate (write around):**
1. Write directly to the next memory level (bypass cache).
2. Cache stays unchanged.

**Justification:** Some workloads write data they'll never read again (streaming writes). Loading the line into cache just wastes cache space.

**Standard pairings:**
- Write-back + write-allocate (most common for L2/L3)
- Write-through + no-write-allocate (common for write-through caches — no point loading a line you'll immediately write through anyway)

---

## Write Policy Impact on Performance

**Write-back with write-allocate (typical L2/L3):**

```
Write scenario: CPU writes to 10,000 different addresses, never re-reads:
  - Each write: 1 cache miss → load line (miss penalty)
  - 10,000 evictions: each dirty line must be written back
  - 2 memory accesses per write (load + eventual write-back) ← wasteful!

For write-streaming (never re-read): no-write-allocate is better.
Use: memset(), filling write-only output buffers
```

**Write-through with write buffer:**

```
Write scenario: CPU writes to same 10 addresses 1000 times each:
  - Write-through: every write → write buffer → memory
  - 10,000 writes to memory (assuming write buffer absorbs temporal bursts)
  - vs write-back: 10 evictions (one per dirty line) = 10 writes to memory
  → write-back wins dramatically for repeated writes to same location
```

---

## Cache Coherence (Multi-Core Preview)

In a multi-core system, each core has its own L1/L2 cache. What if Core 0 writes to address X (marks it dirty in its L1) and Core 1 reads address X from its cache?

```
Core 0: write X = 99  → Core 0's L1 cache: X = 99 (dirty)
Core 1: read X         → Core 1's L1 cache: X = 0  (stale!)
```

This is a **cache coherence problem**. Without a coherence protocol, different cores see different values for the same memory location.

**MESI Protocol** (Modified-Exclusive-Shared-Invalid):
- Each cache line has a state: M (modified/dirty), E (exclusive/clean), S (shared/read-only), I (invalid)
- Hardware snooping: every write broadcast on the bus; other caches invalidate or update their copies
- Write-invalidate: when a core writes, all other copies → I (invalid). Next read → cache miss → refetch the new value.

**False sharing:** Two cores access DIFFERENT variables that happen to be in the SAME 64-byte cache line. Core 0 writes variable A, invalidates Core 1's copy of the line (which contains variable B that Core 1 needs). Core 1 must re-fetch the line — even though A and B are logically independent.

```java
// False sharing example:
class Counter {
    long a;  // Core 0 writes a
    long b;  // Core 1 writes b
}
// a and b are in the same 128-bit region → same cache line!
// Fix: pad between them
class Counter {
    long a;
    long padding1, padding2, padding3, padding4, padding5, padding6, padding7;
    long b;
}
// Now a and b are on separate 64-byte cache lines → no false sharing.
```

---

Use [Lab 2](labs/LAB2_Trace_Branch_And_Cache_Policies.md) to check this trace and count bytes under each policy.

## Section Challenge

> ### Write Policy and Replacement Trace
>
> A 2-way set-associative cache with LRU replacement has 4 sets and 8-byte blocks. The cache uses write-back with write-allocate.
>
> **Q1:** A program accesses the following addresses in order (all reads): 0, 8, 16, 0, 8, 24, 0. For each access, determine: (a) set index, (b) hit or miss, (c) which way the block occupies. Start cold. Fill the lowest-numbered free way first. Identify each line by its set and tag, and track LRU per set.
>
> **Q2:** Now the program WRITES to address 8 (after the sequence above). Then read addresses 40 and 72. Which read fills a free way, which evicts a line, and how many bytes are read and written? Treat the write as a one-byte access.
>
> **Q3:** Repeat Q2 with write-through and no write-allocate. Compare the bytes transferred across the cache boundary.
>
> **Q4:** A multi-core system has 2 cores sharing a write-back L2 cache. Core 0 has variable `counter_a` at address 0x100. Core 1 has variable `counter_b` at address 0x108. Both are in the same 64-byte cache line. Core 0 increments counter_a 1000 times; Core 1 increments counter_b 1000 times. Can the total number of ownership handoffs be determined from the per-core write counts? Compare strict alternation from a cold start with a grouped schedule. Explain how to avoid false sharing.
>
> **Q5 (Stretch):** A database does sequential scan writes: it writes to 1 million different 8-byte records, in order, never reading them back before the scan is complete (a sort's write phase). Compare write-back+write-allocate vs write-through+no-write-allocate for this workload. Assume the scan starts at a line boundary in a cold cache with 64-byte lines, and the eight stores to a line complete before its eviction. Compare read and write traffic, including eventual write-back. Can byte counts alone predict execution time?

<details>
<summary>Full answers</summary>

```
Q1: Cache access trace

Block = address / 8 rounded down. Set = block mod 4. Tag = block / 4
rounded down. Addresses 0, 8, 16, and 24 use sets 0, 1, 2, and 3,
all with tag 0. A line's identity uses its set and tag together.

Read address     0   8   16   0   8   24   0
Set              0   1    2   0   1    3   0
Result         miss miss miss hit hit miss hit
Way              0   0    0   0   0    0   0

Each set has at most one resident line, so the second way stays empty.
Four line fills read 32 bytes. There are three hits.

Q2: Write-back with write-allocate

The write to address 8 hits and marks its line dirty. No bytes cross
to the next level on that write. Reading 40 maps to set 1 and fills
its empty second way. Reading 72 maps to the same set and evicts
address 8, the least recently used line. The two reads fetch 16 bytes
and the dirty eviction writes eight bytes.

Q3: Write-through with no write-allocate

The write to address 8 hits and sends one byte to the next level.
Reading 40 and 72 still fetches 16 bytes, but eviction writes no extra
bytes. A write miss with this policy would bypass the cache. Counts
are modeled bytes across the cache boundary, not measured DRAM
transactions or transfer time.

Q4: False sharing

The addresses share the line 0x100–0x13F. With private coherent caches,
alternating writes can transfer ownership repeatedly. Counts depend on
the interleaving and the starting cache state. If both start with no
copy and ownership switches on every write after the first, 2,000
writes yield 1,999 handoffs. Grouping writes can reduce handoffs.
Place the counters on distinct cache-line-aligned allocations to
avoid false sharing between them.

Q5: Sequential write traffic

Eight adjacent 8-byte records occupy a 64-byte line, assuming a
line-aligned start. For write-back with write-allocate, the first store
to each line misses and the next seven hit while the line remains
resident. The 125,000 fills read 8,000,000 bytes. If every dirty line
is eventually written back, writes total another 8,000,000 bytes.
At the end of the loop, some dirty lines can still be resident.

With write-through and no write-allocate on a cold cache, the stores
bypass it. In this byte-count model, they write 8,000,000 bytes and
read none. This predicts traffic volume, not execution time. Real
memory systems can combine writes or use different transaction sizes.
```

</details>

---

## Common Misconceptions

**"Write-back is always better than write-through"**
Write-back reduces memory write bandwidth for repeated writes to the same location. But for write-once streaming patterns, write-back wastes bandwidth on unnecessary write-allocate reads. The right policy depends on the workload.

**"LRU replacement always beats random replacement"**
For working sets much smaller than cache: both achieve 100% hit rate (both are optimal). For working sets larger than cache with thrashing access patterns: LRU performs no better than random (both get 100% misses). LRU beats random only for intermediate cases with reuse patterns.

**"Dirty bits add significant overhead"**
Dirty bits are one extra bit per cache line. For a 4MB L2 with 64-byte lines: 4MB/64 = 65,536 lines → 65,536 dirty bits = 8KB overhead for 4MB cache = 0.2% storage overhead. Negligible.

---

## Connections

- **Chapter 06 — Cache Design:** Established the cache structure (sets, ways, tags). This chapter completes the design with eviction and write policies.
- **Chapter 08 — Virtual Memory:** Page tables and TLBs use similar set-associative structures. The TLB is a fully-associative cache of recent virtual-to-physical address translations — the same hit/miss/eviction logic applies.
- **Chapter 10 — Performance Analysis:** Write-back evictions add to memory stall cycles. The AMAT formula includes write-back penalty: `write_miss_penalty = miss_penalty + dirty_eviction_penalty`.

---

> [← 06 Cache Design and AMAT](06_Cache_Design_AMAT.md) | [Course Index](README.md) | [Next → 08 Virtual Memory Quantitative](08_Virtual_Memory_Quantitative.md)
