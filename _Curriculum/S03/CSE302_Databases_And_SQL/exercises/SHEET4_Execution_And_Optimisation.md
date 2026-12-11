> **Navigation**: [← B3-DB syllabus](../README.md) · Weeks 9–10 · Lectures: [L09](../lectures/L09_Query_Execution_Joins_Sorting_And_Aggregation.md), [L10](../lectures/L10_Query_Optimisation_Statistics_And_Plans.md) · Lab: [Lab 6](../labs/LAB6_Execution_And_Optimisation.md)

# Exercise Sheet 4 — Execution and Optimisation

**How to use this sheet.** Work on paper first, with the formulas of the lectures next to you; a wrong answer you reasoned out yourself teaches more than a right one you read. All exercises test outcome 8 of the [syllabus](../README.md) (analyse query execution: cost the join, sort and aggregation algorithms in page reads, read an execution plan, find the wrong estimate behind a slow one). ★ is a warm-up, ★★ the core, ★★★ the level of the exam. The solutions are in the collapsed blocks, and the grading notes say what earns full, partial and no credit. Every computed or observed answer is reproduced by [`sheet4_check.py`](../labs/lab6/sheet4_check.py) (`python sheet4_check.py`, in `labs/lab6/`; exercises 7 to 10 need the course server and `python demo_l10.py load` once). Page sizes and memory are always in **pages and frames**; the result of an operator is handed to its parent and not written, as in L09.

---

### Exercise 1 ★ — How long does the sort take? (L09 §5)

A table has 600 pages and the sort may use `B = 21` frames. (a) How many sorted runs does pass 0 make, how many passes are needed, and how many page transfers does the external merge sort take if its result is written to disk? (b) What is the smallest `B` that needs only two passes? (c) How many transfers does the sort take if the last pass hands its tuples to the parent instead of writing them?

<details><summary>Solution</summary>

(a) Pass 0 sorts `B = 21` pages at a time: `ceil(600 / 21) = 29` runs. Each merge pass merges `B − 1 = 20` runs: 29 runs → `ceil(29 / 20) = 2` runs → 1 run. That is 1 + 2 = **3 passes**, and each pass reads and writes every page: `2 × 600 × 3 = 3,600` transfers (the engine counts 3,600 on 6,000 random tuples). (b) Two passes need `ceil(600 / B) ≤ B − 1`. For `B = 24`: `25 ≤ 23` is false; for `B = 25`: `24 ≤ 24` is true. So **B = 25**. (c) The last pass writes nothing: `3,600 − 600 = 3,000`.

</details>

**Grading.** Full: 29 runs, 3 passes, 3,600, B = 25, 3,000. Partial: the right method but one number wrong (usually forgetting `ceil`, or merging `B` runs instead of `B − 1`). None: `N log N` comparisons instead of page transfers.

---

### Exercise 2 ★ — Which join for 50 and 200 pages? (L09 §7–13)

`R` has 50 pages (500 rows), `S` has 200 pages (2,000 rows), 10 rows per page, `B = 12`. No index, nothing sorted. Compute the page transfers of (a) the tuple nested loop with R outside, (b) the block nested loop with R outside and with S outside, (c) the sort-merge join (sorted files written, no duplicates), (d) the grace hash join in the ideal case. Which would you choose, and which would you pick if `B` were 51?

<details><summary>Solution</summary>

(a) `N_R + t_R × N_S = 50 + 500 × 200 = 100,050`.
(b) R outside: `50 + ceil(50 / 11) × 200 = 50 + 5 × 200 = 1,050`. S outside: `200 + ceil(200 / 11) × 50 = 200 + 19 × 50 = 1,150`. The smaller table outside wins.
(c) `sort(R)`: `ceil(50/12) = 5` runs ≤ 11, so 2 passes: `2 × 50 × 2 = 200`. `sort(S)`: `ceil(200/12) = 17` runs → `ceil(17/11) = 2` → 1: 3 passes: `2 × 200 × 3 = 1,200`. Plus the merge `50 + 200`. Total **1,650**.
(d) `R` has 50 pages > `B − 1 = 11`, so it must be split. Ideal `3 × (50 + 200) = 750`.
The engine counted 1,050 for the block nested loop, 1,650 for the sort-merge join, 770 for the grace hash join (the partly filled pages add a little) and 710 for the hybrid hash join. **Choice: a hash join (grace or hybrid), 750 against 1,050.** With `B = 51`, `R` (50 pages) fits in `B − 1 = 50` frames: the hash join costs `N_R + N_S = 250`, and so does the block nested loop (`50 + ceil(50/50) × 200 = 250`): a tie at the minimum.

</details>

**Grading.** Full: all four numbers and a choice with a reason. Partial: the formulas right with an arithmetic slip; or no mention of B = 51. None: choosing the sort-merge join "because it is the best algorithm" without the numbers.

---

### Exercise 3 ★ — Which side builds? (L09 §11–12)

`R` has 30 pages and `S` has 300 pages; `B = 40`. Compute the cost of a hash join that builds on `R` and of one that builds on `S`. Explain in one sentence why the planner builds on the smaller table.

<details><summary>Solution</summary>

Build on R: 30 pages ≤ `B − 1 = 39`, so R fits: the cost is `N_R + N_S = 330` (counted: 330). Build on S: 300 pages > 39, so both tables must be split first: ideal `3 × (30 + 300) = 990` (counted 1,046, because the last pages of the partitions are only partly filled). The build side has to fit in memory *whole*; the smaller table fits sooner, and when it does not, it needs fewer partitions and a shallower recursion.

</details>

**Grading.** Full: 330 and about 990 (up to 1,046) with the reason. Partial: 330 and 990 without the reason. None: "the cost is the same, it only depends on the total size".

---

### Exercise 4 ★★ — The runs after every pass (L09 §5)

Sort these 14 one-column tuples, stored two to a page on seven pages in this order: `9 4 | 13 1 | 7 12 | 3 10 | 6 14 | 2 8 | 5 11`, with `B = 3` frames. (a) Write out the runs on disk after pass 0 and after each merge pass. (b) How many page transfers in all? (c) How many with `B = 4`?

<details><summary>Solution</summary>

(a) Pass 0 reads 3 pages at a time and sorts them: pages 0–2 give `1 4 7 9 12 13`; pages 3–5 give `2 3 6 8 10 14`; page 6 alone gives `5 11`. After pass 0: **three runs** (6, 6 and 2 tuples). Pass 1 merges `B − 1 = 2` runs at a time: the first two give `1 2 3 4 6 7 8 9 10 12 13 14`; the third run is alone and is only copied: `5 11`. After pass 1: two runs. Pass 2 merges them: `1 2 3 4 5 6 7 8 9 10 11 12 13 14`.
(b) `ceil(7 / 3) = 3` runs, `3 → 2 → 1`: 3 passes; `2 × 7 × 3 = 42` transfers (21 reads and 21 writes, counted). (A real system would not copy the lone run in pass 1 and would save 2 transfers; the formula counts it, as the engine does.)
(c) With `B = 4`: `ceil(7/4) = 2` runs, merged with fan-in 3 in one pass: 2 passes, `2 × 7 × 2 = 28`.

</details>

**Grading.** Full: the three runs after pass 0 (with the `5 11` run), the lone run named, 42, 28. Partial: the right runs but 28 or 42 missing. None: sorting in memory without runs.

---

### Exercise 5 ★★ — A merge join with duplicates on both sides (L09 §10)

Two files, sorted, two tuples per page, joined on the first column; memory has one frame for each file:

```text
A[0] = (1,a1) (2,a2)   A[1] = (2,a3) (4,a4)   A[2] = (4,a5) (4,a6)   A[3] = (6,a7)
B[0] = (2,b1) (2,b2)   B[1] = (4,b3) (5,b4)   B[2] = (6,b5) (6,b6)
```

Write down the page reads in order (a page that is read again counts again), the output pairs, and the total reads. Which pages are read more than once, and why?

<details><summary>Solution</summary>

Reads: `A[0], B[0], B[1], A[1], B[0], B[1], A[2], A[3], B[2]`: **9 reads**, while `N_A + N_B = 7`.
Why: a1 (key 1) finds nothing; a2 (key 2) matches b1 and b2 on `B[0]`, and to see where the group ends we read `B[1]` (key 4). Then a3 (key 2) comes: same key, so we go back to the start of the group, **`B[0]` again**, and `B[1]` again to see the end. a4 (key 4) matches b3: that group is on `B[1]`, which is already in memory; `B[2]` is not needed yet. a5 and a6 (key 4) repeat the same group, but it sits on `B[1]` (in memory), so they cost no extra read. a7 (key 6) needs `A[3]`, then `B[2]` for b5, b6. Pages read twice: `B[0]` and `B[1]`, because of the duplicate key 2 on the left whose partner group starts on a page that has been left behind.
Output (9 pairs): a2b1, a2b2, a3b1, a3b2, a4b3, a5b3, a6b3, a7b5, a7b6.

</details>

**Grading.** Full: the nine reads, nine pairs, the reason for each repeated page. Partial: the pairs right but the reads counted as 7 ("each page once"). None: pairs missing for duplicate keys.

---

### Exercise 6 ★★ — Grace hash join by hand (L09 §12)

`B = 4`, two tuples per page. `R` has the keys `3 5 6 8 9 11 12 14` (4 pages, in this order), `S` has `3 3 5 6 9 9 11 12 12 14 15 17` (6 pages). The hash function is `h(k) = k mod 3`, so the join uses `B − 1 = 3` partitions. (a) What is in each partition of R and of S, and how many pages? (b) How many page transfers does the join take? (c) How many rows does it output?

<details><summary>Solution</summary>

(a) `k mod 3`: R: partition 0 = {3, 6, 9, 12} (2 pages); partition 1 = {} (none: no key of R has remainder 1); partition 2 = {5, 8, 11, 14} (2 pages). S: partition 0 = {3, 3, 6, 9, 9, 12, 12, 15} (8 tuples, 4 pages); partition 1 = {}; partition 2 = {5, 11, 14, 17} (2 pages).
(b) R has 4 pages and `B − 1 = 3`: it does not fit. Read both tables: `4 + 6 = 10`. Write the partitions: R `2 + 0 + 2 = 4`, S `4 + 0 + 2 = 6`: 10. Read each pair back and join in memory: pair 0: `2 + 4 = 6` (R's part fits in 3 frames); pair 2: `2 + 2 = 4`: 10. Total **30** (the engine counts 20 reads and 10 writes).
(c) Keys in common with multiplicities: 3 (×1 in R, ×2 in S) = 2; 5: 1; 6: 1; 9: 2; 11: 1; 12: 2; 14: 1; 8 matches nothing: total **10** rows.

</details>

**Grading.** Full: the partitions, 30, 10. Partial: 30 with a partition error that does not change the total. None: a join of the tables as a block nested loop.

---

### Exercise 7 ★★ — A row estimate by hand (L10 §8)

A table has 50,000 rows. Column `status`: `null_frac` 0.05, `n_distinct` 40, frequent values A (0.30), B (0.20), C (0.10). Column `price`: no NULLs, `n_distinct` 800, no frequent values, histogram bounds `0, 100, 250, 400, 700, 1000` (five bins). Estimate the number of rows for (a) `status = 'B'`, (b) `status = 'Z'` (not in the list), (c) `price < 325`, (d) `status = 'A' and price < 325`, (e) `status = 'A' or status = 'B'`. In (e), what is the true count if every row has one status and the shares are right, and why does the estimate differ?

<details><summary>Solution</summary>

(a) In the list: `0.20 × 50,000 = 10,000`.
(b) Not in the list: the rows left are `1 − 0.05 − 0.60 = 0.35`, spread over `40 − 3 = 37` values: `0.35 / 37 = 0.009459`; `× 50,000 =` **473**.
(c) 325 lies in bin 3 (250 .. 400), halfway: position `(2 + 0.5) / 5 = 0.5`; minus one value's share `1/800 = 0.00125` gives 0.49875; `× 50,000 = 24,937.5 ≈` **24,938**.
(d) Independent conditions are multiplied: `0.30 × 0.49875 × 50,000 =` **7,481**.
(e) For an OR the planner uses `p + q − p × q` (as if the two events were independent): `0.30 + 0.20 − 0.06 = 0.44`, so **22,000** rows. A row has only one status, so the two events cannot happen together and the true count is `(0.30 + 0.20) × 50,000 = 25,000`; the estimate is 3,000 too low, the amount `p × q × 50,000`. (We checked the rule on the table `item` of L10: for `status = 'done' or status = 'open'` the planner estimates 27,226 = `(0.9016 + 0.0599 − 0.9016 × 0.0599) × 30,000`, the true count is 28,845.)

</details>

**Grading.** Full: all five numbers; (e) with the reason. Partial: (c) without the "minus one value" correction (24,999 is accepted with a note) and the rest correct. None: using the plain equality share `1/40` for (a).

---

### Exercise 8 ★★★ — The DP table for four relations (L10 §3)

`A` has 200 rows, `B` 50, `C` 1,000, `D` 20. Conditions: A–B on columns with 100 and 50 distinct values; B–C with 50 and 200; C–D with 200 and 20. Cost of a left-deep plan = the sum of the number of rows each join step produces (the cost of the lab). (a) Compute `rows(S)` for all subsets with at least two relations. (b) Fill in the dynamic-programming table, set by set. (c) Give the best order and its cost, and name one plan that is much worse.

<details><summary>Solution</summary>

(a) Use `rows(S) = product of the row counts × product of 1/max(d, d') over the conditions inside S`:

| S | rows | S | rows |
| --- | --- | --- | --- |
| AB | 200 × 50 / 100 = 100 | ABC | 200 × 50 × 1000 / (100 × 200) = 500 |
| AC | 200 × 1000 = 200,000 (no condition) | ABD | 200 × 50 × 20 / 100 = 2,000 |
| AD | 200 × 20 = 4,000 | ACD | 200 × 1000 × 20 / 200 = 20,000 |
| BC | 50 × 1000 / 200 = 250 | BCD | 50 × 1000 × 20 / (200 × 200) = 25 |
| BD | 50 × 20 = 1,000 | ABCD | 200 × 50 × 1000 × 20 / (100 × 200 × 200) = 50 |
| CD | 1000 × 20 / 200 = 100 | | |

(b) Pairs: best cost = rows (nothing before them): AB 100 (order BA), AC 200,000 (CA), AD 4,000 (DA), BC 250 (CB), BD 1,000 (DB), CD 100 (DC). Triples and the full set: for every choice of the *last* relation, cost = `best(rest) + rows(S)`:

| S | rows(S) | last A | last B | last C | last D | best order | best cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ABC | 500 | 250 + 500 = 750 | 200,000 + 500 | 100 + 500 = **600** | | BAC | 600 |
| ABD | 2,000 | 1,000 + 2,000 = 3,000 | 4,000 + 2,000 = 6,000 | | 100 + 2,000 = **2,100** | BAD | 2,100 |
| ACD | 20,000 | 100 + 20,000 = **20,100** | | 4,000 + 20,000 = 24,000 | 200,000 + 20,000 | DCA | 20,100 |
| BCD | 25 | | 100 + 25 = **125** | 1,000 + 25 = 1,025 | 250 + 25 = 275 | DCB | 125 |
| ABCD | 50 | `best(BCD)` 125 + 50 = **175** | `best(ACD)` 20,100 + 50 = 20,150 | `best(ABD)` 2,100 + 50 = 2,150 | `best(ABC)` 600 + 50 = 650 | DCBA | **175** |

(c) Best: **D, C, B, A with cost 175** (the other best order, C, D, B, A, has the same cost). Brute force over the 24 orders agrees. A much worse plan: `A, C, …` starts with the cross product A × C of 200,000 rows (cost over 200,000). (Greedy happens to find 175 here too.)

</details>

**Grading.** Full: the eleven sizes, the table with the best cell per set, 175 and an order. Partial: the sizes right and an optimal plan found without the table (brute force). None: costs computed from base-table sizes only.

---

### Exercise 9 ★★★ — Which estimate is the first wrong one? (L10 §15)

This plan was produced by `explain (analyze, timing off, summary off)`:

```text
Aggregate  (cost=1002.68..1002.69 rows=1 width=8) (actual rows=1 loops=1)
  ->  Nested Loop  (cost=4.60..1002.66 rows=8 width=0) (actual rows=147 loops=1)
        ->  Nested Loop  (cost=4.30..998.47 rows=8 width=4) (actual rows=147 loops=1)
              ->  Seq Scan on item i  (cost=0.00..905.00 rows=8 width=4) (actual rows=153 loops=1)
                    Filter: ((city = 7) AND (country = 1))
                    Rows Removed by Filter: 29847
              ->  Bitmap Heap Scan on line l  (cost=4.30..11.66 rows=2 width=8) (actual rows=1 loops=153)
                    Recheck Cond: (i.id = item_id)
                    Heap Blocks: exact=146
                    ->  Bitmap Index Scan on line_item  (cost=0.00..4.30 rows=2 width=0) (actual rows=1 loops=153)
                          Index Cond: (item_id = i.id)
        ->  Index Only Scan using dim_pkey on dim d  (cost=0.29..0.52 rows=1 width=4) (actual rows=1 loops=147)
              Index Cond: (id = l.dim_id)
              Heap Fetches: 147
```

(a) Make a table of every node with the estimate, the actual rows over all loops, and the ratio. (b) Which node is the first wrong one, going from the leaves up? (c) What is the cause, and what do you run to repair it? (d) What do you expect for that node afterwards, and what might change in the plan above it?

<details><summary>Solution</summary>

(a) Per node (actual rows are `rows × loops`):

| node | estimate | actual | ratio |
| --- | --- | --- | --- |
| Seq Scan on `item` | 8 | 153 | 19 |
| Bitmap Index Scan on `line_item` (per loop) | 2 | 1 per loop, 153 in all | 0.5 per loop |
| Bitmap Heap Scan on `line` | 2 per loop | 1 per loop, 153 in all | 0.5 per loop |
| Inner Nested Loop | 8 | 147 | 18 |
| Index Only Scan on `dim` | 1 per loop | 1 per loop, 147 in all | 1 per loop |
| Outer Nested Loop | 8 | 147 | 18 |
| Aggregate | 1 | 1 | 1 |

(b) The **Seq Scan on `item`**: estimate 8, actual 153. The nodes above inherit it (8 against 147). The index scans on `line` and `dim` are fine per loop; they are run 153 and 147 times because the outer side delivered 153 rows, not 8.
(c) The filter has two conditions on columns that depend on each other: city 7 lies in country 1, so the second condition removes no row, but the planner multiplies `1/200 × 1/20 × 30,000 = 7.5 ≈ 8`. Repair: `create statistics item_cc (dependencies, mcv) on city, country from item; analyze item;`
(d) After the repair the scan's estimate is **153** (we ran it: 153), the joins above show 153 and 153; and with 153 rows instead of 8 the planner changes the join method above: the inner nested loop became a **hash join** (`Seq Scan on line` into a hash of the 153 items), and the plan costs 1,529 against 1,002 before. The estimate is now right and the *cost* is higher: it was the cost of the wrong plan that was low.

</details>

**Grading.** Full: table, the scan named with factor 19, the cause (dependent columns), the statement, an expected estimate of about 153. Partial: the right node without the table; or the top node named as "the problem". None: "the nested loop is slow, set `enable_nestloop = off`".

---

### Exercise 10 ★★★ — Is the rewrite correct? (L09 §14, L10 §16)

A colleague rewrites `select x from a where x not in (select y from b)` as `select x from a where not exists (select 1 from b where b.y = a.x)`, "because anti joins are faster". Prove the two equivalent or refute with a counterexample. (a) Give a database with the NULL in `a` for which they differ. (b) Give a database with the NULL in `b` for which they differ. (c) What condition on the schema makes them equal? (d) Write a rewrite that is correct for every database, even if it may not be faster.

<details><summary>Solution</summary>

**Refuted.** (a) `a = {1, 2, NULL}`, `b = {1}`: `NOT IN` returns `{2}` (for `NULL NOT IN (1)` the test is *unknown*, so the row is dropped); `NOT EXISTS` returns `{2, NULL}`: the NULL row has no `b` row with `b.y = NULL` (that comparison is never true), so "no matching row exists" is true. (b) `a = {1, 2}`, `b = {1, NULL}`: `NOT IN` returns **no rows** (`2 <> 1 AND 2 <> NULL` = true AND unknown = unknown); `NOT EXISTS` returns `{2}`. We ran both on the server with these tables and got exactly these results.
(c) If `a.x` and `b.y` are both declared `NOT NULL`, no comparison is ever unknown, and the two forms are equal. (Weaker: `a.x` not NULL and the subquery filtered with `where y is not null`.)
(d) `x NOT IN (select y …)` is true exactly when *no* `b` row has `x = y` true **or unknown**; unknown happens when `x` or `y` is NULL. So

```sql
select x from a
where not exists (select 1 from b where b.y = a.x or a.x is null or b.y is null)
```

is equal for every database. We tested it on four databases (b with a NULL, a with a NULL, b empty, and neither): it returned the same rows as `NOT IN` each time, including *all* rows of `a` when `b` is empty. The `or … is null` conditions stop the planner from using an anti join, so this form is correct but not fast: the price of NULL.

</details>

**Grading.** Full: both counterexamples with the results of both queries, the NOT NULL condition, and a correct universal rewrite (or "keep `NOT IN`"). Partial: one counterexample and the condition. None: "they are the same because both exclude rows that match".
