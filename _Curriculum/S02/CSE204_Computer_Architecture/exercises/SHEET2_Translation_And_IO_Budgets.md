> [Syllabus](../README.md) · [TLB lab](../labs/LAB3_Trace_TLB_Refills.md) · [I/O and DMA](../09_IO_Subsystems_DMA.md)

# Sheet 2. Translation, I/O, and speedup

Allow 60 minutes. Distinguish CPU time, elapsed time, and bytes transferred. This sheet is worth 30 points.

1. **Translation (10 points).** A two-entry fully associative LRU TLB starts cold. The access sequence is `A:2 B:2 A:2 A:3 B:2`. Only A:3 is nonpresent. Trace hits, successful walks, and faults with tags. Repeat with a flush on every untagged address-space switch. Count extra cycles at 30 per walk and 500 per fault, with no overlap.
2. **DMA (10 points).** Move 2 MiB at 4 GB/s (decimal). Compute payload time. Setup costs 200 core cycles and completion costs 600. At 250 copies per second on a 2.5 GHz core, compute the CPU share of those overheads. A programmed copy uses one cycle to read each eight-byte word from the device and one more to write it to memory. Compare CPU times for one DMA and one programmed copy.
3. **Offload (10 points).** A program takes four seconds. A kernel accounts for 60% of that time and an accelerator runs the kernel three times as fast. The transfer adds 0.2 s per run. Compute the end-to-end speedup. Give the threshold transfer time above which the offload is slower. State which part of this model assumes serialization.

<details><summary>Worked answers and marking</summary>

1. Tagged outcomes are walk, walk, hit, fault, hit. The fault does not fill a translation (4). Untagged outcomes are walk, walk, walk, fault, walk because each switch flushes the prior address space's translation (4). Extra cycles are 560 tagged and 620 untagged (2).
2. The payload takes 2,097,152 / 4,000,000,000 seconds = 524.288 μs (3). The overhead is 800 cycles per copy and 200,000 cycles/s, or 0.008% of one 2.5 GHz core (3). DMA overhead alone takes 0.32 μs of CPU time per copy. The programmed copy executes 524,288 modeled read/store cycles, or about 209.72 μs of CPU time. Device waits are outside the model (4).
3. Original kernel time is 2.4 s and the remaining work takes 1.6 s. The new total is 2.4/3 + 1.6 + 0.2 = 2.6 s, so speedup is 4/2.6 = 20/13 (5). The break-even transfer time is 4 − (0.8 + 1.6) = 1.6 s (3). Adding the times assumes the transfer, accelerated kernel, and remaining work cannot overlap (2).

</details>
