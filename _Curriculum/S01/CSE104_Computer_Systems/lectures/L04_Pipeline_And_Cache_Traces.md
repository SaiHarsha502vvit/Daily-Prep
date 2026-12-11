> [B1-ARCH syllabus](../README.md) · [Lesson 3](L03_Decode_An_Instruction.md) · [Lab 4](../labs/LAB4_Derive_Cache_Hits.md)

# L04. Find the cycles and the misses

| | |
| --- | --- |
| **Why this matters** | A pipeline can overlap several instructions even when a dependent instruction must wait. A change in access order can turn cache hits into misses. |
| **Learning outcomes** | Identify a data hazard, derive a short pipeline schedule, and calculate the hits of a direct-mapped cache. |
| **Time and route** | Pipeline model 30 minutes · Cache trace 35 minutes · Lab 90 minutes. |
| **Tested with** | The Python cache checker exercises the address traces. Pipeline timings below are derived from the stated stage assumptions. |

## Before you start

In [Lesson 3](L03_Decode_An_Instruction.md), one step completes an instruction's architectural effects. A pipelined implementation overlaps steps from different instructions. A cache line holds a contiguous block of memory, so addresses close together can share a fill.

## The big picture

```mermaid
flowchart LR
  I["instruction stream"] --> P["pipelined execution"]
  R["operand becomes available"] --> P
  P --> A["data address"]
  A --> C["cache selects set and compares tag"]
  C -->|hit returns data| P
  C -->|miss requests a block| M["next memory level"]
  M -->|line fill| C
```

**How to read this diagram.** The pipeline makes progress as operands become available. A load supplies an address to the memory hierarchy, where the cache must identify its block. A miss can extend the time needed before the dependent instruction can use the data.

## Derive one pipeline schedule

Assume a scalar, in-order design with fetch, decode, execute, memory and writeback. Each stage takes one cycle. An add result is available for forwarding after execute. A cache-hit load result is available after memory. Both consumers use their operands in execute. The example has separate instruction and data paths and ignores branch costs.

| Scenario | Producer result ready | Earliest consumer EX | Consumer completion | Reason |
| --- | --- | --- | --- | --- |
| Independent instructions | No operand to wait for | Cycle 4 | End of cycle 6 | Second instruction enters one cycle later. |
| ADD followed by dependent ADD | End of cycle 3 | Cycle 4 | End of cycle 6 | Forward the producer's EX result. |
| Load followed by dependent ADD | End of cycle 4 | Cycle 5 | End of cycle 7 | The value is unavailable at the start of cycle 4. |

Predict whether placing an independent instruction between the load and its consumer can eliminate that bubble.

<details><summary>Worked answer</summary>

Yes in this model, if the independent instruction can use EX in cycle 4 and the consumer moves to cycle 5 without changing the programme's result. The load then provides its value in time for forwarding. Check both data dependencies and side effects before reordering. If the load misses, additional waiting can remain.

</details>

A single instruction still takes five cycles through this ideal pipeline. The no-hazard schedule finishes $n$ instructions in $n+4$ cycles. This separates the latency of one instruction from throughput after the pipeline fills. Cycle counts alone do not compare processors with different clock periods.

## Map the address

For a line size of 16 bytes and four sets, divide the byte address by 16 and discard its remainder to obtain the block number. Divide the block number by four. The remainder is the index and the quotient is the tag. With one line per set, a different tag at the same index replaces the old block.

| Address | Block | Index | Tag | Observation from a cold cache |
| ---: | ---: | ---: | ---: | --- |
| 0 | 0 | 0 | 0 | Miss. Fill block 0. |
| 4 | 0 | 0 | 0 | Hit. It lies in the same block. |
| 64 | 4 | 0 | 1 | Miss. Replace block 0 at index 0. |
| 0 | 0 | 0 | 0 | Miss. The current tag is one. |

Consider a row-major matrix with eight rows and four four-byte integers per row, aligned at address zero. A row fills one line. A walk across rows gives one miss and three hits per row. A walk down columns visits eight rows at a stride of 16 bytes, and rows 0 and 4 compete for set zero, rows 1 and 5 for set one, and so on. Every next column begins with the earlier rows evicted. The loop has 32 misses rather than eight under this cache model.

## Independent practice

Change the cache to eight sets. Compare the two traversals. Then suppose cache hits cost 2 cycles and misses add 18 cycles, with no overlap between accesses. For an observed 25% miss rate, find the mean latency per access.

<details><summary>Worked answer</summary>

Eight sets hold all eight distinct lines. Both traversals miss once per row and hit on the three later accesses to that row. The mean under the sequential model is $2+0.25\times18=6.5$ cycles. If a source reports total miss time instead of extra penalty, include the hit portion only where it belongs.

</details>

## Common misconceptions

A cache hit criterion requires both placement and identity. A set index alone identifies a possible place, so it can match many different blocks. A timing claim for real hardware needs measurements and context. Line counts from a simplified cache do not supply a wall-clock speedup.

## Key terms

| Term | Meaning |
| --- | --- |
| Data hazard | A consumer needs a value whose producer has yet to make it available. |
| Forwarding | A result reaches a consumer before its normal register writeback. |
| Tag | Part of a memory-block identity compared inside the selected cache set. |
| Miss penalty | Extra time required to service a miss in the stated model. |

## Self-test

1. When does the example load's value become ready? 2. When can its dependent add execute? 3. To which set does block five map with four sets? 4. Which bytes share a line with address 18 at a line size of 16? 5. What assumption makes all four-by-four matrix rows fit?

<details><summary>Worked answers</summary>

1. End of MEM in cycle 4. 2. Cycle 5. 3. Set one. 4. Addresses 16 through 31. 5. Each aligned 16-byte row occupies a distinct block and the four consecutive blocks map to four distinct sets.

</details>

## On one page

For a pipeline, trace when values become ready and when consumers need them. For a cache, compute block, index and tag, then update the set after each access. State the assumptions connecting these models before interpreting a real measurement.

**Next:** [Check the cache trace](../labs/LAB4_Derive_Cache_Hits.md).
