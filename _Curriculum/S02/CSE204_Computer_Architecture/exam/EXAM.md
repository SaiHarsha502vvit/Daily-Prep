> [Syllabus](../README.md) · [Sheet 1](../exercises/SHEET1_Pipeline_And_Cache_Budgets.md) · [Sheet 2](../exercises/SHEET2_Translation_And_IO_Budgets.md)

# B2-ARCHLAB final examination

Allow 90 minutes. The exam is worth 100 points. Work without the lab programs. Show units and intermediate calculations. Suggested pacing is 20 minutes per task with ten minutes for review.

## Questions

1. **Pipeline and direction prediction (25 points).** In the Lab 1 model, trace a load into x1, an ALU instruction reading x1 and writing x2, an ALU instruction reading x2 and writing x3, then a store reading x3. Give EX cycle numbers, the stall cycle, and the base total. Separately, trace a two-bit counter initialized in state 1 for the outcomes `NTT`. Add three cycles per miss to the base timing cost. Compute elapsed time at 250 ps per cycle and explain which physical assumption would make adding the penalties inaccurate.
2. **Cache traffic (25 points).** Use one set, two ways, eight-byte lines, and LRU from a cold start. Trace the one-byte accesses `R0 W8 R0 R16 R8` under write-back with write-allocate. Record hit/miss order, eviction addresses, and bytes read and written. Repeat under write-through with no write-allocate. Ignore any flush after the trace.
3. **Translation and I/O (25 points).** Start with a cold three-entry fully associative LRU TLB. Reference `A:0 A:1 B:0 A:0 B:1 A:1`. Only B:1 is nonpresent. Record outcomes for a tagged TLB and for a flush on each untagged switch. Charge 40 cycles per successful walk and 600 per fault. Separately, a device produces 800,000 completions/s. With four completions per interrupt, 400 cycles per interrupt, and one 3.2 GHz core, compute the interrupt cost as a fraction of the core.
4. **Performance (25 points).** A processor has all-L1-hit CPI one. Thirty percent of instructions access data once. An L1 miss occurs on 5% of those accesses. L2 lookup costs ten extra cycles and misses 20% of its accesses. L3 lookup costs 40 additional cycles and misses 50% of its accesses. DRAM adds 120 cycles after an L3 miss. Find the CPI assuming serial stalls. Separately, an optimization speeds up 75% of baseline runtime by three. Find overall speedup, then recompute when transfers add 25% of baseline runtime. Given 320 GFLOP/s peak, 32 GB/s bandwidth, and six floating-point operations per byte, give the roofline bound and identify its limiting resource.

<details><summary>Model answers and marking</summary>

1. EX cycles are 3, 5, 6, and 7, with a load-use bubble in cycle 4. The last WB slot is cycle 9 (10). Predictions are N, N, N, with post-outcome states 0, 1, 2. The last two predictions miss (6). Total cycles are 9 + 2 × 3 = 15 and time is 3,750 ps (5). Adding the costs assumes the two modeled stall sources do not overlap (4).
2. Write-back with allocation gives miss, miss, hit, miss, miss. R16 evicts the dirty line at 8 and the last R8 evicts the clean line at 0. Four fills read 32 bytes and the dirty eviction writes eight (5 for hit/miss order, 4 for eviction addresses and dirtiness, and 4 for byte totals). Write-through with no write-allocate gives miss, miss, hit, miss, miss. W8 bypasses the cache. The final R8 evicts line 0. Three fills read 24 bytes and W8 writes one byte (5 for hit/miss order, 3 for the bypass and final eviction, and 4 for byte totals).
3. Tagged outcomes are walk, walk, walk, hit, fault, hit (6). Untagged outcomes are walk, walk, walk, walk, fault, walk (6). Extra costs are 720 and 800 cycles, respectively (5). The interrupt rate is 200,000/s. Total interrupt cycles are 80 million/s, or 2.5% of the core (8).
4. Extra cost per L1 miss is 10 + 0.20 × (40 + 0.50 × 120) = 30 cycles. CPI is 1 + 0.30 × 0.05 × 30 = 1.45 (10). Normalized time is 0.25 + 0.75/3 = 0.5, for 2× speedup. With transfer overhead the time is 0.75, for 4/3× speedup (8). The bound is min(320, 32 × 6) = 192 GFLOP/s and it is limited by memory bandwidth (7).

</details>
