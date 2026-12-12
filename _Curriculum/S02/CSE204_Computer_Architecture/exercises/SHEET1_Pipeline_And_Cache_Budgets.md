> [Syllabus](../README.md) · [Pipeline lab](../labs/LAB1_Trace_Pipeline_Hazards.md) · [Branch and cache lab](../labs/LAB2_Trace_Branch_And_Cache_Policies.md)

# Sheet 1. Pipeline, predictor, and cache budgets

Allow 60 minutes. Show timing and traffic calculations. This sheet is worth 30 points.

1. **Timing (10 points).** In the Lab 1 model, execute a load to x1, an ALU instruction reading x1 and writing x2, then a store reading x2. Give the EX cycles and base total. A separate direction predictor starts in state 1 and sees `TNTN`. For each miss add three cycles to the base schedule. What is the modeled elapsed time at 250 ps per cycle?
2. **Traffic (10 points).** A cold cache has one set, two ways, 8-byte lines, and LRU. Trace one-byte accesses `W0 R8 R7 R16 R8`. Give hit/miss order and bytes read and written under write-back with write-allocate. Repeat under write-through with no write-allocate. Count dirty evictions during the trace.
3. **Nested cost (10 points).** L1 data lookup costs two cycles and misses 10% of the time. L2 lookup costs 12 additional cycles and misses 25% of its accesses. DRAM adds 80 cycles after an L2 miss. Compute AMAT. Data instructions are 40% of all instructions, with one access each. The all-L1-hit base CPI is one. Branches are 20% of instructions, and 5% of branches miss at eight cycles each. Compute CPI if stalls do not overlap.

<details><summary>Worked answers and marking</summary>

1. EX times are 3, 5, 6. The load-use bubble is in cycle 4 and the last WB slot is cycle 8 (4). The branch predictions are N, T, N, T. The counter alternates between states 1 and 2, so each prediction misses (3). Total cycles are 8 + 4 × 3 = 20. Time is 20 × 250 = 5,000 ps (3).
2. Write-back with allocation gives miss, miss, hit, miss, miss. Access R7 refreshes the dirty line installed by W0. R16 evicts clean line 8, then the last R8 evicts dirty line 0. Four fills read 32 bytes and the dirty eviction writes eight (2 for hit/miss order, 1 for identifying the dirty eviction, and 2 for byte totals). Write-through without allocation bypasses on W0 and writes one byte. All five requests miss, with four fills and 32 bytes read (2 for hit/miss order, 1 for explaining the bypass, and 2 for byte totals).
3. Extra cost per L1 miss is 12 + 0.25 × 80 = 32 cycles, so AMAT is 2 + 0.10 × 32 = 5.2 (4). L1-hit lookup is already represented in base CPI. The data stall adds 0.40 × 0.10 × 32 = 1.28 (3). The branch contribution is 0.20 × 0.05 × 8 = 0.08, giving CPI 1 + 1.28 + 0.08 = 2.36 (3).

</details>
