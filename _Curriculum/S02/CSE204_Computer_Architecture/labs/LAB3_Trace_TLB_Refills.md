> [CSE204 syllabus](../README.md) · [Virtual memory challenge](../08_Virtual_Memory_Quantitative.md#section-challenge) · [B1 address lab](../../../S01/CSE104_Computer_Systems/labs/LAB5_Translate_An_Address.md)

# Lab 3. Separate TLB hits, page walks, and faults

Allow two hours. Use Python 3.10 or later with the standard library. The B1 lab walks one page table. This lab checks which accesses actually need a walk as the working set and address space change.

1. For the existing 256-page cyclic trace, predict the miss count with 64 entries. Repeat the first two passes with 256 entries. Assume a cold fully associative TLB and least-recently-used (LRU) replacement.
2. Copy [the starter](lab3/translation_trace.py). Implement `trace_translations(accesses, resident_pages, entries, *, tagged)`. Each access is a pair of nonnegative integers `(address_space, virtual_page)`. `resident_pages` is a set of pairs with present mappings. Mappings stay fixed. `entries` is a positive integer. Return a tuple with one `"hit"`, `"walk"`, or `"fault"` per access, in input order.
3. On a TLB hit, update recency. On a resident miss, report `"walk"` and install the entry, evicting the least recently used entry if full. On a nonpresent page, report `"fault"` and leave TLB contents alone. A context switch flushes an untagged TLB before the access, even if that access faults. With tags, contexts share capacity and each entry belongs to its own address space. The model excludes permission faults, mappings updated by a fault handler, and hardware page-walk caching.
4. From `labs/` run `python lab3/check_lab.py PATH_TO_YOUR_COPY`. Expect five tests and `OK`. The checker compares against a reuse-distance model on 8,190 generated trace/configuration pairs.
5. Construct a two-context trace where tagged entries help. Give one additional prefix that causes the tagged TLB to evict the entry anyway. Predict the difference before running the checker or your own driver.

**Assessment, 10 points.** Three for the hand trace, four for the implementation and checker, and three for the transfer example and explanation.

<details><summary>Reference and expected result</summary>

Run `python lab3/check_lab.py lab3/reference/translation_trace.py`. With 64 entries, all 25,600 references walk the page table and none faults. With 256 entries, the first pass fills the TLB and all 256 references in the next pass hit.

</details>
