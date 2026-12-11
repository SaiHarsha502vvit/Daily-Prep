> [B1-ARCH syllabus](../README.md) · [Lesson 4](../lectures/L04_Pipeline_And_Cache_Traces.md)

# Lab 4. Derive cache hits from addresses

Allow 90 minutes. Use Python 3.10 or later. Work from `labs/`. The model is a cold direct-mapped cache. It has one line per set, no prefetcher and a fill on every load miss. Addresses are nonnegative byte addresses, each access reads one byte, and line size and set count are positive powers of two.

1. For `[0, 4, 15, 16, 64, 1, 16]`, work out the block, index and tag at each step. Use 16 bytes per line and four sets. Keep the tags currently in the cache next to the trace.
2. Copy [cache_trace.py](lab4/cache_trace.py). Implement `classify(addresses, line_bytes, sets)`. Return a list of Booleans, one for each address. A hit requires the addressed block to be present in its assigned set. On a miss place the block there so the next entry can hit.
3. Run `python lab4/check_lab.py PATH_TO_YOUR_COPY`. Expect four tests and `OK`. The cases include matrices that fit and matrices whose rows conflict. Explain why the same column traversal gives different results for four rows and eight.
4. Change the eight-row example to eight sets for one added test. Predict the number of misses for column traversal. Identify the model assumption you would need to check before using the same reasoning to predict a real cache's hit count.

**Assessment, 10 points.** Three for the tag trace, four for the tests, and three for the new scenario and justification.

<details><summary>Reference and check</summary>

Run `python lab4/check_lab.py lab4/reference/cache_trace.py` for the [reference](lab4/reference/cache_trace.py). The first trace gives miss, hit, hit, miss, miss, miss, hit. With eight sets, the eight distinct row lines have distinct indices. The first column brings in eight lines and later columns hit. A real cache might prefetch, map addresses differently or share space with other accesses.

</details>
