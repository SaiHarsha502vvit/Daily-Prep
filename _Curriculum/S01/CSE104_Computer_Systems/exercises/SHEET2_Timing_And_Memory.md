> [Syllabus](../README.md) · Lessons 4–5

# Sheet 2. Reason about time and memory

Allow 90 minutes. Each problem is worth five points. Show units, traces and model assumptions.

1. Estimate cycles for 12 independent instructions through a five-stage, single-issue pipeline with no bubbles. Estimate time at a 2 ns cycle. Compare to a single-cycle processor at 8 ns per instruction.
2. Explain why a load followed immediately by a dependent ADD stalls in Lesson 4's pipeline. Insert an independent operation and name the assumption under which the data stall disappears.
3. In a cold direct-mapped cache with four sets and 16-byte blocks, trace addresses `0, 12, 32, 64, 12, 32`. Give the block and index for every access. Draw the final four sets.
4. A load hit takes four cycles. A miss costs 24 additional cycles. Find the mean for ten hits and two misses, then show what happens if misses rise to four out of twelve.
5. For 1 KiB pages, translate virtual address `0xA52` if virtual page two maps to physical frame five. State the effect of replacing the mapping with one that is read-only in read and write cases.
6. A storage device transfers a buffer through DMA. State the jobs of the driver and device at submission, transfer and completion. Contrast polling with interrupts and give one concrete check of correct completion.

<details><summary>Worked solutions</summary>

1. $12+4=16$ cycles at 2 ns gives 32 ns. The single-cycle design completes in $12\times8=96$ ns. The estimated time speedup for this workload is three under the stated ideal timing assumptions.
2. The consumer wants the value at the start of EX in cycle four and the load will complete MEM at the end of that cycle. If an independent instruction fills EX in cycle four and the load hits, forwarding can supply the consumer in cycle five. Check that moving the independent operation preserves dependencies and side effects.
3. Blocks are 0, 0, 2, 4, 0 and 2. Indices are 0, 0, 2, 0, 0 and 2. Outcomes are miss, hit, miss, miss, miss and hit. Final set zero contains block zero, set two contains block two, and sets one and three are empty.
4. The mean is $4+(2/12)\times24=8$ cycles. Four misses yield $4+(4/12)\times24=12$ cycles. The baseline includes the lookup on every access.
5. Virtual page two starts at `0x800`. The offset is `0x252`. Frame five starts at `0x1400`, so the physical address is `0x1652`. A permitted read still translates to that address. A write fails the permission check.
6. The driver prepares the buffer and submits the command. The device performs data movement and reports completion. The driver observes status, handles errors and returns the buffer to the next owner. Polling repeatedly checks status. An interrupt can notify the CPU and cause handler work. For a read command, verify successful status and the expected byte count and content after the driver hands back the completed buffer.

</details>
