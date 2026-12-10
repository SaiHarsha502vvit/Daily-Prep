> **Navigation**: [← B3-DB syllabus](../README.md) · Weeks 7–8 · Lectures: [L07](../lectures/L07_Storage_Pages_Rows_And_The_Buffer_Manager.md), [L08](../lectures/L08_Indexes_B_Plus_Trees_And_Their_Use.md) · Labs: [Lab 4](../labs/LAB4_Pages_And_Buffer_Manager.md), [Lab 5](../labs/LAB5_B_Plus_Trees_And_Index_Choice.md)

# Sheet 3 — Storage and Indexes

| | |
| --- | --- |
| **Covers** | L07 (pages, rows, buffer manager) and L08 (B+ trees, index choice) |
| **Outcomes** | 6 = explain how rows lie on pages and how the buffer manager works, and compute page reads; 7 = choose and build indexes and say what they cost (the numbering of the [syllabus](../README.md)) |
| **Time** | about 5 hours |
| **How to work** | Solve each exercise on paper first. Then check your computed answers with `python sheet3_check.py <n>` in [`labs/lab5/`](../labs/lab5/sheet3_check.py), which reproduces every number below (exercises 1 and 8 to 10 also run on the course's private PostgreSQL server, `python ../pgcourse.py start`). Difficulty: ★ warm-up, ★★ core, ★★★ exam level |
| **Conventions** | Page 8,192 bytes; heap page header 24 bytes, slot 4 bytes, row header 24 bytes, rows rounded up to a multiple of 8 bytes; index page: 8,152 usable bytes, entry = 8-byte header + key rounded up to a multiple of 8 + 4-byte slot, leaves filled to 90 %, internal pages to 70 % |

---

## Exercise 1 ★ — Rows per page and column order (outcome 6)

A table `t(a smallint, b bigint, c boolean, d integer, e bigint, f boolean)` in this order. Sizes and alignments: smallint 2/2, bigint 8/8, boolean 1/1, integer 4/4.

(a) Give the offset of every column in the row data and the row length (`lp_len`, header included). (b) How many rows fit on a page, and how many pages do 1,000,000 rows take? (c) Reorder the columns so that the row is as short as possible; give the new `lp_len`, rows per page and pages. (d) By what percentage does the reorder shrink the table?

<details><summary>Solution</summary>

(a) `a` at 0–1; `b` needs a multiple of 8: padding 2–7, `b` at 8–15; `c` at 16; `d` needs a multiple of 4: padding 17–19, `d` at 20–23; `e` at 24–31; `f` at 32. Data = 33 bytes, `lp_len` = 24 + 33 = **57**.

(b) The row takes 57 rounded up to 64, plus a 4-byte slot = 68 bytes; floor(8,168 / 68) = **120 rows per page**; ceil(1,000,000 / 120) = **8,334 pages**.

(c) Widest first: `b, e` (0–15), `d` (16–19), `a` (20–21), `c` (22), `f` (23): data 24, `lp_len` = **48**, a multiple of 8, so no rounding; 48 + 4 = 52; floor(8,168 / 52) = **157 rows per page**; ceil(1,000,000 / 157) = **6,370 pages**.

(d) (8,334 − 6,370) / 8,334 = **23.6 %** fewer pages. `sheet3_check.py 1` also builds both tables and reads `lp_len` from `heap_page_items`: `m_given` has `lp_len` 57 and 120 rows on page 0, `m_better` has `lp_len` 48 and 157 rows.

</details>

**Grading.** Full: all offsets, 57, 120, 8,334, 48, 157, 6,370, 23.6 % (±0.1). Partial: the method is right with one slip: forgets the 4-byte slot (127 rows, 7,875 pages for the original order), or forgets the rounding of 57 to 64 (133 rows, 7,519 pages). None: sums the column sizes (27 bytes) and ignores alignment.

## Exercise 2 ★ — A slotted-page trace (outcome 6)

A page of **64 bytes** with the layout of Lab 4: header 8 bytes (`slot_count`, `free_end`, 4 zero bytes), slot *i* at byte 8 + 4*i* with (offset, length), a free slot is (0, 0), `free_end` starts at 64, a new record goes directly below `free_end`, `insert` takes the lowest free slot and compacts the page if the record fits only after compaction (compaction packs the live records back to back from the end of the page *in slot order*), `update` to a longer record relocates inside the page. Apply, in order: `insert 8 bytes A`, `insert 20 bytes B`, `insert 8 bytes C`, `delete slot 0`, `insert 12 bytes D`, `update slot 1 to 26 bytes`, `update slot 2 to 3 bytes`, `update slot 1 to 24 bytes`, `insert 1 byte H`, `insert 2 bytes I`. For each step give the return value, `free_end`, the slot array and `free_space()`.

<details><summary>Solution</summary>

| Operation | Returns | `free_end` | Slots (offset, length) | `free_space()` |
| --- | --- | --- | --- | --- |
| insert 8 | slot 0 | 56 | (56, 8) | 44 |
| insert 20 | slot 1 | 36 | (56, 8) (36, 20) | 20 |
| insert 8 | slot 2 | 28 | (56, 8) (36, 20) (28, 8) | 8 |
| delete slot 0 | True | 28 | (0, 0) (36, 20) (28, 8) | 8 |
| insert 12 | slot 0 | 24 | (24, 12) (44, 20) (36, 8) | 4 |
| update slot 1 to 26 | False | 24 | unchanged | 4 |
| update slot 2 to 3 | True | 24 | (24, 12) (44, 20) (36, 3) | 4 |
| update slot 1 to 24 | True | 25 | (52, 12) (25, 24) (49, 3) | 5 |
| insert 1 | slot 3 | 24 | (52, 12) (25, 24) (49, 3) (24, 1) | 0 |
| insert 2 | None | 24 | unchanged | 0 |

Step by step. After the delete the page has 8 free bytes in the gap, and 8 more are dead at offset 56. Inserting 12 bytes into slot 0 (a free slot, so no new slot is needed) does not fit in the gap (8 < 12), but the total free space is 16: so the page compacts (B to 44, C to 36, `free_end` 36) and D goes to 24. Updating slot 1 to 26 bytes needs 6 more bytes than it has, and only 4 bytes are free in total: refused, page unchanged. The update of slot 2 to 3 bytes is in place (offset 36, length 3, the other 5 bytes become dead). Updating slot 1 to 24 needs 24 bytes: total free = 64 − 8 − 12 − (12 + 20 + 3) = 9, plus the 20 bytes of the old record = 29 ≥ 24, but the gap is only 4: compact (slot 0 to 52, slot 2 to 49), then the new record goes to 25. Insert H needs 1 + 4 (a new slot) = 5, and the gap is 25 − 20 = 5: it fits exactly. Insert I needs 6 and nothing is left. `sheet3_check.py 2` reproduces the table.

</details>

**Grading.** Full: every return value and every slot array right. Partial: right method but the compaction order differs from the rule (accept any order that is a valid compaction if the values are consistent), or one arithmetic slip that is carried through consistently (at most half marks). None: the answer does not distinguish the gap from the total free space, so that the 12-byte insert is refused or the 26-byte update is accepted.

## Exercise 3 ★★ — LRU and clock on the same trace (outcome 6)

A pool of 3 frames, initially empty; accesses `1 2 3 4 1 2 5 1 2 3 4 5` (every page is unpinned after use). Clock: frames are filled in order 0, 1, 2; the reference bit is set when a page is loaded and at every hit; the hand starts at frame 0, skips (and clears) frames with bit 1 and stops at a frame with bit 0; after a load the hand points to the next frame. (a) List the hits of LRU and the pool contents after each access. (b) Do the same for clock. (c) The two policies disagree: say where and why. (d) Which one is closer to the optimal policy on this trace?

<details><summary>Solution</summary>

(a) LRU (least recently used first): 1 miss [1]; 2 miss [1 2]; 3 miss [1 2 3]; 4 miss, evict 1 [2 3 4]; 1 miss, evict 2 [3 4 1]; 2 miss, evict 3 [4 1 2]; 5 miss, evict 4 [1 2 5]; 1 **hit** [2 5 1]; 2 **hit** [5 1 2]; 3 miss, evict 5 [1 2 3]; 4 miss, evict 1 [2 3 4]; 5 miss, evict 2 [3 4 5]. **2 hits, 10 misses.**

(b) Clock: accesses 1–3 load frames 0, 1, 2 (all bits 1, hand back at frame 0). 4: all bits cleared by the sweep, frame 0 (page 1) is the victim: [4 2 3], bits [1 0 0], hand 1. 1: frame 1 (bit 0) evicted: [4 1 3], bits [1 1 0], hand 2. 2: frame 2 evicted: [4 1 2], bits [1 1 1], hand 0. 5: sweep clears all, frame 0 evicted: [5 1 2], bits [1 0 0], hand 1. 1 **hit**, 2 **hit** (bits set to [1 1 1]). 3: sweep clears all three bits, frame 1 (page 1) evicted: [5 3 2], bits [0 1 0], hand 2. 4: frame 2 (bit 0) evicted: [5 3 4], bits [0 1 1], hand 0. 5: **hit**. **3 hits, 9 misses.**

(c) They differ at access 10. LRU evicts 5, the least recently used. Clock has cleared all reference bits during the sweep, so the choice falls on wherever the hand stands, and it evicts page 1; the bit of page 5 was cleared earlier, but 5 is not at the hand. The result at access 12 is a hit for clock and a miss for LRU. This is luck, not quality: clock only *approximates* LRU, and the sweep position can favour either side.

(d) Neither is optimal. The optimal policy (evict the page whose next use is furthest away) gets 5 hits here; both are 2 to 3 hits short, and the loop `1 2 3 4` is longer than the pool, the kind of access pattern on which no recency rule can do well (Exercise 4).

</details>

**Grading.** Full: both traces with the right pool contents, 2 and 3 hits, and a correct explanation of access 10. Partial: one trace right; or both counts right with wrong intermediate states. None: counts the first loads as hits, or applies the clock rule without clearing bits. (`sheet3_check.py 3` prints the optimal count and both traces.)

## Exercise 4 ★★ — Sequential flooding and the ring (outcome 6)

(a) A pool of 4 frames reads the loop `1 2 3 4 5` twenty times (100 accesses). How many hits do LRU, clock and MRU (evict the most recently used page) get? (b) A hot set of 3 pages is read ten times each (`10 11 12` ten times), then a scan reads 60 pages (100, ..., 159) once, then the hot set is read ten times again; the pool has 4 frames and LRU. How many of the last 30 accesses miss? (c) What would a ring of one frame for the scan, with the other 3 frames for the hot set, give? Relate it to PostgreSQL.

<details><summary>Solution</summary>

(a) LRU: **0 hits**. When page *p* is read, the page evicted is the one used longest ago, which is the page that the loop reads next after *p*: 5 evicts 1, 1 evicts 2, and so on; every access misses (100 misses). Clock: the same, **0 hits**. MRU keeps the oldest pages in the pool and sacrifices the newest: **72 hits** (28 misses: five in the first round, then 0 to 2 per round, a round looking like `hhhMh`, `hhMhh`, `hMhhh`, `MhhhM`, ...). The policy nobody would choose for general use is best for this one pattern.

(b) The first hot access loads 3 pages (3 misses), then 27 hits. The scan loads 60 pages through 4 frames; after the first 4 scan pages all hot pages are gone. When the hot set returns, it misses on each of its 3 pages: **3 misses** in the last 30 accesses, and 27 hits.

(c) With the scan confined to its own frame the hot pages never leave: **0 misses**. PostgreSQL does this with a ring of 32 buffers (256 kB) for sequential scans of tables larger than a quarter of the pool (L07 §23). The price is that the scan itself gets no benefit from the pool beyond its ring, which it would not have gotten anyway.

</details>

**Grading.** Full: (a) 0 / 0 / 72, (b) 3, (c) 0 with the reasoning. Partial: (a) right for LRU and clock, MRU wrong; or (b) right without the explanation that the scan evicts every hot page. None: says that LRU keeps the "most of the loop" in the pool.

## Exercise 5 ★★ — Fan-out, height and index size (outcome 7)

An index over 10,000,000 rows, built in bulk (leaves 90 %, internal pages 70 % full, no duplicates; ignore that PostgreSQL shortens keys in internal pages). Compare a `bigint` key with a `text` key of 24 characters (1 length byte + 24 characters). For each: entry size, entries per leaf, entries per internal page, pages per level, number of levels, index size in MB, and the pages read by a point lookup (index levels plus one heap page).

<details><summary>Solution</summary>

| | `bigint` | `text`, 24 characters |
| --- | --- | --- |
| Key bytes | 8 | 25 |
| Entry: 8 + key, rounded to a multiple of 8, + 4 | 16 + 4 = **20** | 33 → 40, + 4 = **44** |
| Per leaf: floor(0.9 × 8152 / entry) | floor(7336 / 20) = **366** | floor(7336 / 44) = **166** |
| Per internal page: floor(0.7 × 8152 / entry) | floor(5706 / 20) = **285** | floor(5706 / 44) = **129** |
| Leaves: ceil(10⁷ / leaf) | 27,323 | 60,241 |
| Next level: ceil(leaves / internal) | 96 | 467 |
| Next | root (1) | 4, then root (1) |
| **Levels** | **3** | **4** |
| Size (all pages × 8 kB) | about 214 MB | about 474 MB |
| Point lookup (levels + 1) | **4 pages** | **5 pages** |

A key 3 times as wide gives an index 2.2 times as large and one more level. `sheet3_check.py 5` prints the arithmetic.

</details>

**Grading.** Full: all rows right (±1 page per level). Partial: right method with the wrong entry size (for instance omitting the 4-byte slot, or not rounding to 8), carried through consistently. None: uses the heap row size, or treats the fan-out as the number of keys per page of the whole table.

## Exercise 6 ★★ — Insertion with splits (outcome 7)

A B+ tree with capacity 3 (at most 3 keys per node), initially empty. A leaf split gives the left half the larger part when the number of keys is odd and **copies** the first key of the right half into the parent; an internal split **moves** the middle key up (left part gets the smaller half of the remaining keys when the count is even: with 4 keys, 1 moves up, the left keeps 2 and the right 1). Insert `5 15 25 35 45 20 30 40 10 50`. (a) Draw the tree after every insert that splits. (b) How many leaf splits and internal splits happen? (c) What is the height at the end, and which insert made the tree taller?

<details><summary>Solution</summary>

Inserts 5, 15, 25 fill one leaf `[5 15 25]`; no split.

- **35:** the leaf would be `[5 15 25 35]`: split into `[5 15]` and `[25 35]`, 25 copied up. Root `[25]` (the tree is taller: height 2).
- 45 goes to the right leaf: `[25 35 45]`. 20 goes to the left: `[5 15 20]`. No split.
- **30:** the right leaf would be `[25 30 35 45]`: split into `[25 30]` and `[35 45]`, 35 copied up: root `[25 35]`.
- 40 goes to `[35 40 45]`.
- **10:** the left leaf `[5 10 15 20]` splits into `[5 10]` and `[15 20]`, 15 copied up: root `[15 25 35]`, four leaves `[5 10] [15 20] [25 30] [35 40 45]`.
- **50:** the last leaf `[35 40 45 50]` splits into `[35 40]` and `[45 50]`, 45 is copied up; the root would be `[15 25 35 45]` (4 keys): **internal split**, the middle key 35 moves up, left `[15 25]`, right `[45]`; a new root `[35]` is created (height 3).

(b) **4 leaf splits** (at inserts 35, 30, 10, 50) and **1 internal split** (at 50). (c) The final height is **3**: the first growth (to 2) happened at 35, the second (to 3) at 50, the root split. Final tree: root `[35]`; internal `[15 25]` and `[45]`; leaves `[5 10] [15 20] [25 30] [35 40] [45 50]`. `sheet3_check.py 6` prints the tree after every insert, and `python show_tree.py lab5_student.py 3 5 15 25 35 45 20 30 40 10 50` shows what your own Lab 5 tree does.

</details>

**Grading.** Full: the final tree, 4 and 1, and the heights at 35 and 50. Partial: the right rules with one wrong split (for example moving instead of copying a leaf key). None: draws a B-tree where keys sit in internal nodes without being in the leaves.

## Exercise 7 ★★ — Deletion with borrowing and merging (outcome 7)

Capacity 4 (minimum 2 keys per non-root node). Insert `10 20 30 ... 120` in this order into an empty tree (the result is root `[40 70 100]` over leaves `[10 20 30] [40 50 60] [70 80 90] [100 110 120]`; check it). Then delete `20, 30, 40, 10, 50, 60, 70, 80, 90` in this order. For each delete say whether it only removes a key, borrows (from which side) or merges, what the parent separator becomes, and when the height shrinks. Give the final tree.

<details><summary>Solution</summary>

| Delete | Leaf afterwards | Event | Tree after |
| --- | --- | --- | --- |
| 20 | `[10 30]` | still has 2 keys: nothing else | root `[40 70 100]` |
| 30 | `[10]` (1 < 2) | **borrow** from the right sibling `[40 50 60]`: the leaves become `[10 40]` and `[50 60]`, separator 40 becomes **50** | root `[50 70 100]` |
| 40 | `[10]` | no left sibling; the right sibling `[50 60]` has exactly 2: **merge** into `[10 50 60]`, the separator 50 is dropped | root `[70 100]` |
| 10 | `[50 60]` | removed only | root `[70 100]` |
| 50 | `[60]` | **borrow** from the right sibling `[70 80 90]`: leaves `[60 70]` and `[80 90]`, separator 70 becomes **80** | root `[80 100]` |
| 60 | `[70]` | right sibling `[80 90]` at minimum: **merge** into `[70 80 90]`, separator 80 dropped | root `[100]` |
| 70 | `[80 90]` | removed only | root `[100]` |
| 80 | `[90]` | **borrow** from `[100 110 120]`: leaves `[90 100]` and `[110 120]`, separator becomes **110** | root `[110]` |
| 90 | `[100]` | right sibling `[110 120]` at minimum: **merge** into `[100 110 120]`; the root loses its only key | root empty: **the tree shrinks to one leaf** `[100 110 120]` |

Two points worth noting. A borrow changes the parent's separator to the first key of the right-hand leaf; a leaf merge drops the separator (the key still lives in the leaves), whereas an *internal* merge would pull it down. And the height shrinks only when a merge takes the last key out of the root. `sheet3_check.py 7` prints every intermediate tree.

</details>

**Grading.** Full: every event and separator right, shrink at the last delete. Partial: one wrong choice between borrowing and merging that is carried through consistently (half marks), or wrong separators after a borrow (they must be the first key of the right-hand leaf). None: merges every time, or rebalances nothing.

## Exercise 8 ★★★ — Column order of a multicolumn index (outcome 7)

`events(tenant, kind, ts, pad)`: 400,000 rows, 50 tenants (0–49), 10 kinds (0–9), `ts` increasing with the row number, 4,124 heap pages. Three queries: (i) `where tenant = 7 and ts > 399000` (very frequent), (ii) `where tenant = 7 and kind = 3 order by ts desc limit 20` (frequent), (iii) `where kind = 3 and ts > 399000` (rare). Three candidate indexes: `(tenant, kind, ts)`, `(kind, tenant, ts)`, `(tenant, ts, kind)`.

(a) For every pair (index, query) say with the rule of L08 §13 whether the index can *search* (descend to a start and read a contiguous run) or only *filter*. (b) Predict which index is best for the frequent pair (i) and (ii). (c) Compare with the measured pages below. (d) One result contradicts the rule "equality columns first, range or sort column last". Explain it.

Measured with `python sheet3_check.py 8` (pages = shared hit + read of the plan):

| Index (pages) | (i) | (ii) | (iii) |
| --- | --- | --- | --- |
| `(tenant, kind, ts)` (1,543) | 43, bitmap scan | 21, index scan | 4,124, sequential scan |
| `(kind, tenant, ts)` (1,543) | 4,124, sequential scan | 21, index scan | 166, bitmap scan |
| `(tenant, ts, kind)` (1,541) | 13, bitmap scan | 22, index scan | 4,124, sequential scan |

<details><summary>Solution</summary>

(a) (i): on `(tenant, kind, ts)` only the prefix `tenant` can search; `ts` comes after the unbound `kind`, so the run for tenant 7 is read and `ts` is a filter. On `(kind, tenant, ts)` nothing of (i) is a prefix: no search. On `(tenant, ts, kind)` the prefix is `tenant` then a range on `ts`: a contiguous run, search. (ii): `(tenant, kind, ts)` has two equalities and then the sort column: search, rows already in order. `(kind, tenant, ts)` has the same two equalities, in the other order, which is just as good; the rows of (kind 3, tenant 7) come out in `ts` order. `(tenant, ts, kind)`: equality on `tenant`, rows come out newest first, `kind = 3` is checked inside the index (filter). (iii): only `(kind, tenant, ts)` starts with `kind`.

(b) The rule suggests `(tenant, kind, ts)` for (ii); for (i) it suggests `(tenant, ts, ...)`. The pair is the question: one index serves both only if `kind` does not stand between `tenant` and `ts` for (i).

(c) `(tenant, ts, kind)` costs 13 + 22 = **35** pages for the pair against 43 + 21 = 64 for `(tenant, kind, ts)`, and `(kind, tenant, ts)` fails (i) with a table scan.

(d) For (ii) the rule predicts `(tenant, kind, ts)` is best and it is, but only by a page (21 against 22). Reason: `kind = 3` holds 10 % of a tenant's rows. On `(tenant, ts, kind)` the scan walks the tenant's newest entries and tests `kind` inside the index, without visiting the heap; to find 20 matches it reads about 200 entries, one leaf page. A middle column with few distinct values costs little as a filter, and costs a lot in the way of a range (i): on `(tenant, kind, ts)`, the range on `ts` is cut into 10 slices, one per kind, and the scan has to go through the tenant's whole run of about 8,000 entries (400,000 / 50), tested entry by entry (the exact index pages read are not broken down here). So the better rule is: **equality columns first, then the range or sort column, and put a low-selectivity equality column after the range column if the range query is much more frequent.** Query (iii) is rare: accept a table scan, or give it its own index if it matters.

</details>

**Grading.** Full: (a) correct for all nine pairs, (b) a reasoned prediction, (c) the sums 35 and 64, (d) the 10 % filter argument. Partial: the rule applied correctly to (a) and (b) but (d) missing (at most 6 of 10 marks). None: chooses `(kind, tenant, ts)` because `kind` has "fewer values".

## Exercise 9 ★★★ — A plan that ignores the index (outcome 7)

`sales(id, amount, pad)`, 300,000 rows, `amount` uniform from 0 to 9,999, 5,173 heap pages, an index `sales_amount` on `amount` with 276 pages. The query `select sum(length(pad)) from sales where amount >= 100` produces this plan:

```text
Aggregate (actual rows=1 loops=1)
  Buffers: shared hit=5173
  ->  Seq Scan on sales (actual rows=297007 loops=1)
        Filter: (amount >= 100)
        Rows Removed by Filter: 2993
        Buffers: shared hit=5173
```

(a) Why does the planner not use `sales_amount`? Give the page counts of the three possible plans from the numbers above. (b) Table of measurements of the same query with other bounds (below): at which selectivity does the choice change, and why is the bitmap scan chosen for `amount >= 5000` although it reads more pages than a table scan? (c) The query `where amount::text = '9990'` reads 5,173 pages, and `where amount = 9990` reads 35. Explain both.

| Condition | Rows | Planner picks | Pages of that plan | Forced index scan | Forced bitmap scan |
| --- | --- | --- | --- | --- | --- |
| `amount >= 9900` | 2,978 | bitmap heap scan | 2,292 | 2,972 | 2,292 |
| `amount >= 5000` | 149,673 | bitmap heap scan | 5,311 | 149,348 | 5,311 |
| `amount >= 100` | 297,007 | sequential scan | 5,173 | 296,385 | 5,446 |

<details><summary>Solution</summary>

(a) 297,007 of 300,000 rows match (99 %). An index scan visits the heap once per matching row: about 296,000 page accesses (measured 296,385) against 5,173 for the whole table. A bitmap scan visits every heap page at most once, so it reads at most the heap (5,173) plus the index pages it uses (measured 5,446). A sequential scan reads 5,173. Any plan through the index reads the table nearly entirely *and* the index; the sequential scan is the smallest.

(b) At 1 % (2,978 rows) the bitmap scan reads 2,292 pages, less than half the table; at 50 % it reads 5,311, which is already more than the table (5,173) because it also reads 138 index pages, yet the planner still chooses it: its estimate is a cost that counts the processing of rows as well as pages, not the page count we measure (L08 §15). By 99 % the sequential scan wins in both. By pages alone the bitmap plan stops winning somewhere between 1 % and 50 % (the table shows only these two points; L08 §15 measures the crossover between 3 % and 10 % on another table). The planner's estimate and the page count agree on the shape, not on the exact point.

(c) `amount::text` is a function of the column: the index is sorted by number, and the order of the text values ("10", "100", "1000", "2") differs, so the index cannot find `'9990'`; the condition is checked on all 300,000 rows (5,173 pages). `amount = 9990` has a position in the index: a few index pages plus one heap page for each matching row (35 pages in total; about 30 rows match, since 300,000 / 10,000 = 30).

</details>

**Grading.** Full: the three page counts of (a) with the "once per row" argument for the index scan, (b) the planner/page difference, (c) the function-on-column argument. Partial: (a) only "the index is not selective" without page counts. None: says the planner is wrong, or recommends dropping the index.

## Exercise 10 ★★★ — What random inserts cost (outcome 7)

An index has P = 547 leaf pages (200,000 `int` keys built in bulk) and n random keys are inserted. (a) Derive the expected number of different leaf pages that receive at least one key, and compute it for n = 100, 1,000 and 5,000. (b) Compare with the measured pages dirtied below (index and heap together) and explain the difference. (c) 1,000 *ascending* keys dirtied 14 pages: why so few? (d) After a checkpoint every first change of a page writes an 8 kB image into the log. Estimate the log volume of the 1,000 random inserts, and compare with L08 §9, where the first random index cost 3,782 bytes of log per row.

| n random keys | Pages dirtied, measured |
| --- | --- |
| 100 | 96 |
| 1,000 | 467 |
| 5,000 | 570 |

<details><summary>Solution</summary>

(a) One key misses a given leaf with probability 1 − 1/P. All n keys miss it with probability (1 − 1/P)ⁿ (independent random keys). So a given leaf is hit with probability 1 − (1 − 1/P)ⁿ, and by linearity of expectation the expected number of hit leaves is **P × (1 − (1 − 1/P)ⁿ)**. For P = 547: n = 100 gives 91, n = 1,000 gives 459, n = 5,000 gives 547 × (1 − e^(−9.14)) = 547 (every leaf is hit).

(b) The measured values are 96, 467 and 570: slightly higher by about 5 to 23 pages. The difference is the heap (the new rows are appended to a few heap pages: 1,000 rows of 36 bytes need about 5 pages), plus the pages created by leaf splits (a split dirties a new page and the parent) and the index's inner pages. The formula predicts the shape and the size to within a few percent.

(c) Ascending keys all go to the right edge of the index: the same one or two leaves again and again, plus a few new leaves when they fill (1,000 entries need about 3 new leaves), plus the heap pages: 14 in all.

(d) 459 pages × 8,192 bytes = 3.76 MB for 1,000 rows, about **3,760 bytes per row**, matching the measured 3,782 bytes per row. The log cost of a random-key index is dominated by full-page images, which is why it scales with the number of *different pages touched*, not with the number of rows.

</details>

**Grading.** Full: the derivation (independence, complement, linearity), the three values, the explanation of the gap, 14 pages, and the 3.76 MB estimate. Partial: the values without the derivation (at most 6 of 10 marks). None: answers `n` (one page per insert) or `P` (all pages) for every n.
