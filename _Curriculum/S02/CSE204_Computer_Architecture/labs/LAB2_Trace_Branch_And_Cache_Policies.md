> [CSE204 syllabus](../README.md) · [Branch trace](../05_Branch_Prediction.md#section-challenge) · [Cache trace](../07_Cache_Replacement_Write_Policies.md#section-challenge)

# Lab 2. Check branch prediction and cache traffic

Allow two hours. Use Python 3.10 or later with the standard library. Start with the first challenge in Chapter 05 and the trace in Chapter 07. In the [B1 cache lab](../../../S01/CSE104_Computer_Systems/labs/LAB4_Derive_Cache_Hits.md), you tracked resident blocks in a direct-mapped cache. This lab adds replacement order and dirty-line traffic.

1. Trace the branch outcomes `TTNTTTNT` starting in state 1. Record the prediction before each update and the state after it. Copy [the starter](lab2/policy_trace.py). Implement `predict(outcomes, initial)` for one branch and initial state 0–3. Outcomes are a string of `T` and `N`. States 0 and 1 predict N. States 2 and 3 predict T. After a T, increment the state up to 3. After an N, decrement it down to 0. Return `(predictions, states_after, mispredictions)`, with two tuples and an integer count.
2. Trace the reads in Chapter 07, then a write to address 8 and reads from 40 and 72. Track when bytes cross the cache boundary. Implement `cache_trace(accesses, line_bytes, sets, ways, *, write_back, write_allocate)`. The input is a list or tuple of `("R", address)` and `("W", address)` pairs with nonnegative byte addresses. Each pair accesses one byte. Geometry values are positive integers. Policy flags are Booleans.
3. Start cold, with no prefetching or final flush. Compute the block as address divided by line size with integer division. Its set is the block number modulo the set count. A hit or a fill makes the block most recently used. A miss that installs a block fetches a full line. When a set is full, evict its least recently used block. A dirty eviction writes one full line under write-back. Write-through sends one byte per store. A store miss with no write-allocate sends one byte and leaves the cache unchanged.
4. Return `(hits, read_bytes, write_bytes)` with a tuple of Booleans and two integer byte counts. Preserve the input. From `labs/`, run `python lab2/check_lab.py PATH_TO_YOUR_COPY`. Expect seven tests and `OK`, including 3,524 generated comparisons across traces, cache geometries, and policies.
5. Make a new trace that changes the victim by touching a resident block before an eviction. Predict the victim and write traffic before running it.

**Assessment, 10 points.** Three for the hand traces, four for passing the checks, and three for the new trace and explanation.

<details><summary>Reference and expected results</summary>

Run `python lab2/check_lab.py lab2/reference/policy_trace.py` for the [reference](lab2/reference/policy_trace.py). The branch trace misses three times. The cache fills six lines in the extended trace, so it reads 48 bytes. Write-back with write-allocate writes eight bytes on the dirty eviction. Write-through with no write-allocate writes one byte on the store hit. The two policies give the same hit sequence for this trace because its only store hits.

</details>
