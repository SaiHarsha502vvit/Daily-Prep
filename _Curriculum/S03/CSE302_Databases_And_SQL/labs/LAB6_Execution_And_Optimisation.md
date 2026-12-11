> **Navigation**: [← B3-DB syllabus](../README.md) · Weeks 9–10 · Lectures: [L09](../lectures/L09_Query_Execution_Joins_Sorting_And_Aggregation.md), [L10](../lectures/L10_Query_Optimisation_Statistics_And_Plans.md) · Exercises: [Sheet 4](../exercises/SHEET4_Execution_And_Optimisation.md)

# Lab 6 — Execution and Optimisation: Build the Sort and the Joins, Search the Join Orders, Repair Four Slow Queries

| | |
| --- | --- |
| **Goal** | Count page transfers on a machine you can see through, then write the three algorithms of L09 that need care (external merge sort, sort-merge join, grace hash join) and make them keep to the memory the machine gives you. Write the search of L10 (dynamic programming over join orders). Finally take four slow queries on a PostgreSQL database, find out in each case which assumption of the planner fails, and repair each one with at most two indexes and some statistics. |
| **Outcomes tested** | B3-DB outcome 8 (analyse query execution: cost the join, sort and aggregation algorithms in page reads, read an execution plan, find the wrong estimate behind a slow one) |
| **Time** | about 10 hours over two weeks (Part A 4, Part B 2, Part C 4) |
| **Environment** | The course server ([`pgcourse.py`](pgcourse.py); run [`check_setup.py`](check_setup.py) once) and Python 3.10 or newer |
| **Files** | [`lab6/`](lab6/): the machine [`engine.py`](lab6/engine.py), the demos [`demo_l09.py`](lab6/demo_l09.py) and [`demo_l10.py`](lab6/demo_l10.py), **your files [`lab6_student.py`](lab6/lab6_student.py), [`lab6_optimiser.py`](lab6/lab6_optimiser.py) and [`lab6_tuning.sql`](lab6/lab6_tuning.sql)**, the data of Part C [`lab6_data.py`](lab6/lab6_data.py), the grader `check_lab6.py`, wrong solutions to try it on in [`mutants/`](lab6/mutants/) |
| **Graded by** | `python check_lab6.py lab6_student.py lab6_optimiser.py lab6_tuning.sql` must print `RESULT: ALL PASS` (exit code 0); it takes about 90 seconds with a correct solution (a slow `q4` makes it slower: the original takes several minutes) |
| **Verified on** | PostgreSQL 17.4 and Python 3.13 on Windows 11 |

## Setup

Work on a copy, so that the repository stays clean. From this course's `labs/` folder:

```bash
mkdir ~/db-lab6 && cp pgcourse.py check_setup.py ~/db-lab6/ && cp -r lab6 ~/db-lab6/ && cd ~/db-lab6
python check_setup.py | tail -1          # expected: RESULT: ALL PASS
cd lab6
```

## Step 1 — The machine (predict, then run)

Open `engine.py` and read its first 30 lines: they are the whole contract. The rules in one table:

| You do | It costs |
| --- | --- |
| `p = eng.read("R", 3)` | 1 page transfer; one of the B frames is taken until `eng.release(p)` or `eng.write(name, p)` |
| `p = eng.new_page()`, fill it, `eng.write("out", p)` | 1 transfer when you write; the frame is returned |
| sort, compare or hash tuples you hold | nothing |
| hold more than `B` pages | `OutOfMemory`, the grader prints it as a failure |
| `yield` a result tuple from a join | nothing: the result is handed to the caller |

**Predict first.** Two tables on numbered pages (L09, section 2): `student` has 3 pages, `reg` has 4. How many page reads does the block nested loop join need with `B = 3`, and with `B = 4`? Write both numbers down; then run:

```bash
python demo_l09.py bnl
```

```text
$ python demo_l09.py bnl
B = 3 (block of 2 pages of R in memory):  trace: student[0], student[1], reg[0], reg[1], reg[2], reg[3], student[2], reg[0], reg[1], reg[2], reg[3]
  reads = 11; formula N_R + ceil(N_R / (B-1)) * N_S = 3 + 2 * 4 = 11; output rows 8
B = 4 (block of 3 pages of R in memory):  trace: student[0], student[1], student[2], reg[0], reg[1], reg[2], reg[3]
  reads = 7; formula N_R + ceil(N_R / (B-1)) * N_S = 3 + 1 * 4 = 7; output rows 8
```

**Check.** If you wrote 11 and 7, you have the formula. If not, find the first read in the trace where your count and the trace part, and say why: usually the block is `B − 1` pages, not `B`.

## Step 2 — Part A: the three algorithms

You write three functions in [`lab6_student.py`](lab6/lab6_student.py). Each gets the engine `eng` and file names. Files hold tuples (Python tuples); the column to sort or join on is given as a column number. The exact contract:

1. **`external_sort(eng, src, dst, col)`** sorts the file `src` by column `col` and writes the result as the file `dst` (full pages, the last one possibly shorter). Pass 0 sorts runs of `B` pages in memory; every later pass merges `B − 1` runs. The grader requires **exactly `2 × N × passes` page transfers** (L09, section 5), `N` = the number of pages of `src`, and 0 for an empty file.
2. **`sort_merge_join(eng, r, s, rcol, scol)`** is a **generator** that yields `r_tuple + s_tuple` for every pair of tuples with `r[rcol] == s[scol]`: if a key occurs 3 times in R and 2 times in S, 6 pairs. Sort both files first (call your `external_sort`), then merge with two frames. The grader allows `sort(R) + sort(S) + N_R + N_S` transfers plus the re-reads that duplicates make unavoidable (explained below).
3. **`grace_hash_join(eng, r, s, rcol, scol)`** is a generator with the same output. `r` is the **build side**. If `r` has at most `B − 1` pages, build a hash table in memory and probe with `s`: `N_R + N_S` transfers. Otherwise split both files into `B − 1` partitions by `eng.h(key, level) % (B − 1)`, write them, and join each pair of partitions in the same way with `level + 1`. Whatever cannot be split (all tuples of a partition have the same key) must be handled by a method that does not depend on hashing: say in a comment which one you use.

Three house rules, because the machine counts frames and not Python lists:

- Never hold more than `B` pages. `eng.read` and `eng.new_page` take a frame; give it back with `eng.release(page)` or `eng.write(name, page)`. Every page must be released by the time your function ends (for a generator: when it has been consumed completely).
- Do not keep tuples in a Python list "for later" outside the pages you hold: the grader cannot see the list, but it **sees the page transfers**, and a sort that reads each page once and writes it once did not sort in `B` frames.
- Do not change the input files.

**By hand first.** `python demo_l09.py sort` prints the runs after each pass for a table of 6 pages and `B = 3`, and `python demo_l09.py grace` the partitions of a join. Run them, then close the page and draw the same for `B = 4` on paper.

**A first check of your own.** Put this in a scratch file next to `lab6_student.py`:

```python
from engine import Engine
import lab6_student as st

eng = Engine(2, 3)                                   # 2 tuples per page, 3 frames
eng.load("T", [(k,) for k in [7, 3, 9, 1, 12, 5, 8, 2, 11, 4, 10, 6]])
st.external_sort(eng, "T", "S", 0)
print([t[0] for t in eng.tuples("S")], eng.transfers)
```

```text
[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] 24
```

**Check.** Sorted, and **24** transfers: 6 pages, 2 passes, `2 × 6 × 2`. Not 12 (you kept too much outside the frames) and not 36 (one pass too many).

**What the merge does with duplicates (sort-merge join).** For each tuple `t` of R, the S tuples with the same key form a *group*. The next R tuple may have the same key; then its partners are the same group, so you must go back to the group's start. With two frames, going back may mean reading a page again. The grader counts this: the allowed extra is, for every R tuple that repeats the previous key, the number of pages the S group spans, plus one. If your join *never* repeats a read, it is probably wrong for duplicates; if it restarts S for every R tuple, it is a nested loop in disguise and the grader says so.

Run the grader on Part A alone while you work (a `-` instead of a file name skips that part):

```bash
python check_lab6.py lab6_student.py - -
```

Run it first on the untouched starter: every line must say FAIL ("not written yet").

## Step 3 — Part B: the cheapest left-deep join order

You write one function in [`lab6_optimiser.py`](lab6/lab6_optimiser.py): `best_left_deep_order(model)`, and you may **not** import `optimiser.py` (the grader refuses a file that does). The cost function is exactly the one of L10:

- The relations are numbered `0 .. n−1`. `model.n` is `n`; `model.cards[i]` is the number of rows of relation `i`; `model.predicates` is a list of `(i, j, d_i, d_j)`: a join condition between `i` and `j` on columns with `d_i` and `d_j` distinct values.
- For a set `S` of relations, `rows(S) = product of cards[i] for i in S` divided by `max(d_i, d_j)` for **every** predicate with both `i` and `j` in `S`. A set without predicates between its members is a cross product: it is allowed and just expensive.
- A **left-deep plan** is an order `p[0], p[1], …, p[n−1]`: join `p[0]` with `p[1]`, then the result with `p[2]`, and so on. Its **cost** is `rows({p[0], p[1]}) + rows({p[0], p[1], p[2]}) + … + rows(all)`.
- You do not compute `rows` yourself. You ask `model.join_cost(left, right)`, for two **disjoint** sets of relations (frozensets or sets), and it returns `rows(left ∪ right)` as an exact fraction. **Every call is counted.** In the plan above, step `k` is `model.join_cost({p[0], …, p[k−1]}, {p[k]})`.
- Return the order as a list. Ties are fine: any cheapest order is accepted.

**Check yourself on the example of L10, section 1.** Three relations of 1,000, 100 and 10 rows, conditions 0–1 on 100/100 distinct values and 1–2 on 10/10. Save this as `try_b.py`:

```python
from optimiser import Model, plan_cost
import lab6_optimiser as me

m = Model([1000, 100, 10], [(0, 1, 100, 100), (1, 2, 10, 10)])
order = me.best_left_deep_order(m)
print(order, plan_cost(m, order), "join_cost calls:", m.calls)
```

```text
[2, 1, 0] 1100 join_cost calls: 9
```

Another order with cost 1100 (`[1, 2, 0]`) is just as good. The **9 calls** are `n × 2^(n−1) − n = 3 × 4 − 3`: one for each (set, last relation) pair; yours may use more, but for 12 relations the grader allows 50,000 and trying all `12! = 479,001,600` orders is hopeless.

**Predict first.** What does your function do for `n = 1`? (It returns `[0]` and asks nothing.) For two relations without a predicate? (Either order: a cross product.)

```bash
python check_lab6.py - lab6_optimiser.py -
```

## Step 4 — Part C: four slow queries

Part C runs on PostgreSQL. Load the first dataset (the grader builds two others, with other sizes, other constants and other random data, **so a fix that works only on the data you see fails**):

```bash
python lab6_data.py load 1
```

```text
$ python lab6_data.py load 1
database lab6 ready (dataset 1): 30000 places, 400000 visits, 600 refunds
```

Three tables: `place(id, country, city, name)` with 30,000 rows (10 cities, two per country: the city decides the country), `visit(id, place_id, day, amount)` with 400,000 rows, an index on its primary key and one on `place_id`, vacuumed after loading, and `refund(id, visit_id, amount)` with 600 rows, `visit_id` may be NULL. Statistics were gathered for `visit` and `refund`; **never for `place`**. Autovacuum is off, as everywhere in this course.

The file [`lab6_tuning.sql`](lab6/lab6_tuning.sql) holds the four queries. Their sizes in pages (shared plus temp blocks of `EXPLAIN (ANALYZE, BUFFERS)`):

```bash
python lab6_data.py originals       # q4 needs about a minute
```

```text
$ python lab6_data.py originals
q1    48306 pages  budget 9000
q2     2163 pages  budget 900
q3     3737 pages  budget 1500
q4 (the original is slow: run once)
q4   285173 pages  budget 12000
```

**Predict first.** For each query write one sentence: which node of the plan do you expect to be the problem, and which lecture section explains it? (Use `python ../pgcourse.py psql lab6` and `explain (analyze, buffers) …`; constants: `:country = 3`, `:city = 5`, `:month = 2026-03-01`, `:offset = 150000`.) The four causes are planted, one per query:

| Query | What it asks | What is planted |
| --- | --- | --- |
| q1 | visits of the places of one city and country | the planner has no statistics for `place` (and two of its columns depend on each other) |
| q2 | visits in one month | a function around the column |
| q3 | the 20 visits after the first 150,000 in `(day, id)` order | a deep `OFFSET` |
| q4 | refunds that point to a visit that does not exist | `NOT IN` with a big subquery |

**The rules of the file.** The section `-- @setup` may contain only `CREATE INDEX` (at most **two** in all), `CREATE STATISTICS` and `ANALYZE`. Each of `-- @q1` … `-- @q4` holds exactly one `SELECT` (or `WITH … SELECT`) that returns the **same rows** as the original, on every dataset. Keep the placeholders `:country`, `:city`, `:month`, `:offset`: the grader replaces them by the constants of the dataset it uses. For `q3` the rows must also be in the same order.

**Look at what your file does.** `python lab6_data.py report` builds dataset 1, applies your file, and prints each query's pages and whether its rows equal those of the original (for `q4` of the reference rewrite):

```bash
python lab6_data.py report
```

On the untouched starter every line says `OVER` (and `same result`). When your file is right:

```text
q1     2355 pages (budget   9000)  ok    same result
q2       48 pages (budget    900)  ok    same result
q3      664 pages (budget   1500)  ok    same result
q4     1784 pages (budget  12000)  ok    same result
```

(Those are the numbers of the reference solution below. Yours may differ; the budgets are the limits.)

**Two traps that the grader tests on purpose.**
- `q4`: `x NOT IN (select …)` and `NOT EXISTS` are the same query only if no NULL can appear. The column `refund.visit_id` **can** be NULL (7 refunds in dataset 1 have no visit, 11 in dataset 2): such a row is *not* returned by the original. A rewrite that brings them back fails on both datasets (L09, section 14.2).
- `q3`: `OFFSET` has no cheap form that gives identical rows without knowing the row at the boundary. You need an index that lets the engine count rows without touching the table, and then fetch only 20 rows (L10, section 16, and L08 on index-only scans).

## How the grader decides

**Part A** runs your functions on the engine with page size 3 to 10 and `B` from 3 to 20. For every call it checks, in this order: no exception from the engine (a frame too many is reported as "you held more pages than the memory has frames"); the output is **exactly** the right bag of pairs (it counts every pair, so a missing or a repeated one is found); every frame was released and the inputs are unchanged; and then the **transfers**:

| Function | Allowed transfers |
| --- | --- |
| `external_sort` | exactly `2 × N × passes` |
| `sort_merge_join` | from `sort(R) + sort(S) + N_R + N_S` up to that plus the re-read allowance (for every R tuple that repeats the previous key: pages of its S group + 1) |
| `grace_hash_join`, R fits in `B − 1` pages | exactly `N_R + N_S` |
| `grace_hash_join`, R does not fit | at least `N_R + N_S + (N_R − B)` (it must spill: nothing within `B` frames can join a larger R without writing) and at most `3 (N_R + N_S) + 4 (B − 1)` |

The tests include empty inputs, one tuple, no common key, **one key only**, **heavy skew** (70% of the tuples have one key), every key twice on each side, string keys, and `B = 3` with skew; for those degenerate inputs only the output, the frames and the **termination** (a time limit stops endless recursion) are checked, because no hash function can split one key and the cost is then not the formula's. The size of the allowance is derived, not tuned: it is the most that the cursor-based merge of the lecture can re-read.

**Part B** compares your order with brute force over all `n!` orders for 150 random chain, star, cycle and random-graph queries with 3 to 7 relations (the cost of your order, computed independently, must equal the minimum), then runs four queries with 12 relations and compares with a reference search; there, `join_cost` may be called at most 50,000 times (a counted wrapper stops you at the 50,001st call with the message). All arithmetic is exact, so ties are real ties.

**Part C** loads two databases (dataset 1 and dataset 2), computes the right answers from the original queries (for `q4` from the reference rewrite), applies your `-- @setup` and checks per query: same rows (and same order for `q3`), then pages within the budget. The budgets were set from the measured pages of the reference solution, with a factor of two or more to spare on both datasets, so that a different plan with the same idea passes.

## How the grader was tested

The empty starters fail every check of Parts A and B (8 lines). The starter of Part C is a valid file (its two "your file is valid" lines pass) that holds the original queries, and all 8 query checks fail: they touch 48,306 / 2,163 / 3,737 / 285,173 pages on dataset 1 and 44,977 / 1,946 / 3,423 / 222,736 on dataset 2, against budgets of 9,000 / 900 / 1,500 / 12,000 (this run takes several minutes, because the original `q4` is slow). The reference solution below passes all 18 lines. A second, quite different correct solution for Part C (extended statistics instead of a plain `ANALYZE`, an anti join written with `LEFT JOIN … IS NULL`, a different index) also passes. And 24 plausible wrong solutions, kept in [`mutants/`](lab6/mutants/), all fail:

| Wrong solution | The mistake | First line that fails |
| --- | --- | --- |
| `a10_ghj_builds_on_the_probe_side` | swaps the roles: builds on S, probes with R, so a small R that would fit is not used as the build side. | A4 grace_hash_join: in memory and partitioned, transfer band: grace_hash_join (R 4 pages, S 9 pages, page size 4, B = 6): 49 page transfers, the formula allows at most 13 (R fits in B - 1 = 5 pages: read both once, N_R + N_S) |
| `a11_ghj_drops_the_last_partial_page` | does not write the partly filled last page of each partition. | A4 grace_hash_join: in memory and partitioned, transfer band: grace_hash_join (R 10 pages, S 30 pages, page size 4, B = 6): wrong output: 113 pairs expected, 0 wrong or repeated, 29 missing |
| `a1_sort_slurps_in_python_lists` | reads page after page into a Python list, sorts it all at once: never more than one frame, but not the algorithm. | A1 external_sort: 2*N*passes transfers, packed output: external_sort with 5 pages, page size 4, B = 3: 10 page transfers (5 reads, 5 writes), the formula 2 * N * passes = 2 * 5 * 2 gives 20: fewer than any sort within B frames can do, so tuples were kept outside the frames |
| `a2_sort_merges_two_runs_at_a_time` | ignores the memory when merging: fan-in 2 instead of B-1, so too many passes. | A1 external_sort: 2*N*passes transfers, packed output: external_sort with 20 pages, page size 5, B = 5: 120 page transfers (60 reads, 60 writes), the formula 2 * N * passes = 2 * 20 * 2 gives 80 |
| `a3_sort_runs_of_one_page` | pass 0 sorts one page at a time instead of B pages: too many runs, too many passes. | A1 external_sort: 2*N*passes transfers, packed output: external_sort with 5 pages, page size 4, B = 3: 40 page transfers (20 reads, 20 writes), the formula 2 * N * passes = 2 * 5 * 2 gives 20 |
| `a4_sort_leaks_a_frame` | never releases the first page of every merge input: sooner or later the memory is full. | A1 external_sort: 2*N*passes transfers, packed output: external_sort with 5 pages, page size 4, B = 3: a frame was requested while all 3 frames of memory are in use: you held more pages than the memory has frames |
| `a5_smj_forgets_to_rewind` | after a group has been joined the S cursor stays at its end, so the next R tuple with the same key finds nothing. | A2 sort_merge_join: duplicates on both sides, transfer band: sort_merge_join (R 6 pages, S 9 pages, page size 4, B = 4): wrong output: 21 pairs expected, 0 wrong or repeated, 6 missing |
| `a6_smj_sorts_only_s` | assumes R arrives sorted and merges without sorting it. | A2 sort_merge_join: duplicates on both sides, transfer band: sort_merge_join (R 6 pages, S 9 pages, page size 4, B = 4): wrong output: 21 pairs expected, 0 wrong or repeated, 17 missing |
| `a7_smj_scans_s_for_every_r` | restarts the S cursor at the beginning for every R tuple: correct pairs, but a nested loop in disguise. | A2 sort_merge_join: duplicates on both sides, transfer band: sort_merge_join (R 6 pages, S 9 pages, page size 4, B = 4): 175 page transfers, the formula allows at most 85 (sort(R) + sort(S) + N_R + N_S = 75, plus at most 10 for re-reading groups of equal keys, is the band 75 to 85) |
| `a8_ghj_slurps_build_side` | reads R into a Python dict page by page, releasing each page, and streams S: no partitioning and no spilling, which no memory of B frames could do. | A4 grace_hash_join: in memory and partitioned, transfer band: grace_hash_join (R 10 pages, S 30 pages, page size 4, B = 6): only 40 page transfers, at least 44 are needed (R does not fit, so it must spill: at least N_R + N_S + (N_R - B) = 44, at most 3 * (N_R + N_S) + 4 * (B - 1) = 140): you kept more than B pages in memory somewhere |
| `a9_ghj_same_hash_at_every_level` | splits again with level 0 and has no fallback: a partition that does not shrink is split into itself forever. | A5 grace_hash_join: empty, one key, heavy skew: RecursionError: maximum recursion depth exceeded |
| `b1_greedy_smallest_next` | greedy. Start with the smallest relation, then always add the relation that gives the smallest next result. | B2 join order: 150 random queries against brute force: star query, relations [20000, 5000, 10, 200, 200, 200, 3], predicates [(0, 1, 1000, 5), (0, 2, 2, 10), (0, 3, 10, 10), (0, 4, 10, 2), (0, 5, 5, 1000), (0, 6, 50, 2)]: your order [6, 2, 0, 5, 1, 3, 4] costs 506670, the best order costs 506280 |
| `b2_try_all_orders` | tries all n! orders. Correct, and hopeless with 12 relations. | B3 join order: 12 relations, counted cost evaluations: more than 50000 calls of join_cost with 12 relations: that is far more than dynamic programming needs (n * 2^(n-1) = 24576) |
| `b3_never_a_cross_product` | dynamic programming that only adds a relation connected by a predicate to what is already joined. | B2 join order: 150 random queries against brute force: chain query, relations [10, 20000, 20000, 10, 1000], predicates [(0, 1, 100, 50), (1, 2, 50, 5), (2, 3, 100, 50), (3, 4, 1000, 1000)]: your order [4, 3, 2, 1, 0] costs 882010, the best order costs 100110 |
| `b4_cost_of_last_step_only` | dynamic programming that forgets the cost of the earlier steps: best[S] = cheapest LAST step only. | B1 join order: tiny and degenerate queries: relations [10, 20, 30], predicates [(0, 1, 10, 20), (1, 2, 20, 30)]: your order [2, 1, 0] costs 30, the best costs 20 |
| `b5_imports_the_answer` | calls the search that ships with the demo instead of writing one. | B1 join order: tiny and degenerate queries: your file imports optimiser.py, which holds the answer: write the search yourself |
| `c1_not_exists_forgets_the_null_refunds` | NOT EXISTS without "visit_id is not null": refunds without a visit are counted, NOT IN never counted them. | C1.4 dataset 1: q4 NOT IN: q4 returns [('207',)], the original returns [('200',)] |
| `c2_no_statistics_for_place` | builds the indexes but never gathers statistics for place: q1 keeps its nested loop. | C1.1 dataset 1: q1 missing statistics, correlated predicates: q1 touches 48306 pages, the budget is 9000 |
| `c3_range_without_an_index` | rewrites q2 and q3 correctly but creates no index: both still read the whole table. | C1.2 dataset 1: q2 function on the column: q2 touches 2163 pages, the budget is 900 |
| `c4_offset_replaced_by_a_fixed_boundary` | q3 jumps to the boundary row of dataset 1 with constants instead of skipping :offset rows. | C2.3 dataset 2: q3 deep OFFSET: q3 returns [('148739', '2025-02-14', '467'), ('149462', '2025-02-14', '24'), ('151879', '2025-02-14', '8')], the original returns [('29896', '2024-12-30', '374'), ('30184', '2024-12-30', '129'), ('31066', '2024-12-30', '274')] |
| `c5_three_indexes` | one index more than allowed. | C1.0 dataset 1: your file is valid: 3 indexes created, at most 2 are allowed |
| `c6_month_includes_the_next_first_day` | q2 uses <= for the end of the month: the first day of the next month is counted too. | C1.2 dataset 1: q2 function on the column: q2 returns [('11754', '2955237')], the original returns [('11408', '2869135')] |
| `c7_setup_changes_the_data` | tries to repair the data instead of the queries. | C1.0 dataset 1: your file is valid: only CREATE INDEX, CREATE STATISTICS and ANALYZE are allowed in -- @setup, found: delete from refund where visit_id is null |
| `c8_distinct_changes_the_answer` | q1 with a DISTINCT on the visit: counts each place only once. | C1.1 dataset 1: q1 missing statistics, correlated predicates: q1 returns [('2987', '9815526')], the original returns [('39269', '9815526')] |

Try one yourself: `python check_lab6.py mutants/a8_ghj_slurps_build_side.py - -`.

When everything is done the grader prints:

```text
[PASS] A1 external_sort: 2*N*passes transfers, packed output: 30 inputs from empty to 57 pages, memory 3 to 8 frames: sorted, packed, and exactly 2*N*passes transfers
[PASS] A2 sort_merge_join: duplicates on both sides, transfer band: 9 random joins and one key/foreign-key join: right pairs, <= B frames, transfers inside sort(R)+sort(S)+N_R+N_S (+ re-reads)
[PASS] A3 sort_merge_join: empty, one key, heavy skew: 12 degenerate inputs (empty, one key, heavy skew, strings, B = 3): right pairs and <= B frames
[PASS] A4 grace_hash_join: in memory and partitioned, transfer band: 8 random joins, R fitting and not fitting: right pairs, <= B frames, transfers N_R+N_S in memory, <= 3(N_R+N_S) + partial pages when partitioned
[PASS] A5 grace_hash_join: empty, one key, heavy skew: 12 degenerate inputs (empty, one key, heavy skew, strings, B = 3): right pairs, <= B frames, and it terminates
[PASS] B1 join order: tiny and degenerate queries: 7 small queries: one relation, two, no predicates (cross products), a pair of disconnected pairs
[PASS] B2 join order: 150 random queries against brute force: 150 random chain, star, cycle and random-graph queries with 3 to 7 relations: your order always costs as little as the best of all n! orders
[PASS] B3 join order: 12 relations, counted cost evaluations: four queries with 12 relations: optimal, at most 24564 calls of join_cost (limit 50,000)
[PASS] C1.0 dataset 1: your file is valid: 2 setup statements
[PASS] C1.1 dataset 1: q1 missing statistics, correlated predicates: q1: same rows, 2355 pages (budget 9000)
[PASS] C1.2 dataset 1: q2 function on the column: q2: same rows, 48 pages (budget 900)
[PASS] C1.3 dataset 1: q3 deep OFFSET: q3: same rows, 664 pages (budget 1500)
[PASS] C1.4 dataset 1: q4 NOT IN: q4: same rows, 1784 pages (budget 12000)
[PASS] C2.0 dataset 2: your file is valid: 2 setup statements
[PASS] C2.1 dataset 2: q1 missing statistics, correlated predicates: q1: same rows, 2125 pages (budget 9000)
[PASS] C2.2 dataset 2: q2 function on the column: q2: same rows, 42 pages (budget 900)
[PASS] C2.3 dataset 2: q3 deep OFFSET: q3: same rows, 549 pages (budget 1500)
[PASS] C2.4 dataset 2: q4 NOT IN: q4: same rows, 1591 pages (budget 12000)
RESULT: ALL PASS
```

## Reference solution

Look at it after your own version passes, or when you have honestly been stuck for an hour.

<details><summary>Reference solution and why it works</summary>

**`lab6_student.py`**

```python
"""Lab 6, Part A: reference solution (external sort, sort-merge join, grace hash join)."""
import heapq


def external_sort(eng, src, dst, col):
    """Sort file `src` by column `col` into file `dst`.  Pass 0 sorts runs of B pages in memory; every later pass merges
    B-1 runs.  Every pass reads and writes every page once: 2 * N * passes."""
    B, n = eng.memory, eng.num_pages(src)
    eng.files[dst] = []
    if n == 0:
        return
    runs = []
    for i in range(0, n, B):
        pages = [eng.read(src, j) for j in range(i, min(i + B, n))]
        eng.sort_pages(pages, col)
        name = dst if n <= B else eng.temp("run")
        for p in pages:
            eng.write(name, p)
        runs.append(name)
    while len(runs) > 1:
        new = []
        for g in range(0, len(runs), B - 1):
            out = dst if len(runs) <= B - 1 else eng.temp("run")
            merge_runs(eng, runs[g:g + B - 1], out, col)
            new.append(out)
        runs = new


def merge_runs(eng, runs, out, col):
    cur, heap = [], []
    for i, r in enumerate(runs):
        pg = eng.read(r, 0)
        cur.append([pg, 0, 0, r])
        heapq.heappush(heap, (pg[0][col], i))
    outp = None
    while heap:
        _, i = heapq.heappop(heap)
        c = cur[i]
        if outp is None:
            outp = eng.new_page()
        outp.append(c[0][c[1]])
        if len(outp) >= eng.page_size:
            eng.write(out, outp)
            outp = None
        c[1] += 1
        if c[1] >= len(c[0]):
            eng.release(c[0])
            c[2] += 1
            if c[2] < eng.num_pages(c[3]):
                c[0], c[1] = eng.read(c[3], c[2]), 0
            else:
                continue
        heapq.heappush(heap, (c[0][c[1]][col], i))
    if outp is not None:
        eng.write(out, outp)
    for r in runs:
        eng.delete(r)


class Cursor:
    """Reads a file tuple by tuple by position, holding one frame; moving back to an earlier page reads it again."""

    def __init__(self, eng, name):
        self.eng, self.name, self.no, self.page = eng, name, None, None

    def get(self, pos):
        P = self.eng.page_size
        pn = pos // P
        if pn >= self.eng.num_pages(self.name):
            return None
        if pn != self.no:
            if self.page is not None:
                self.eng.release(self.page)
            self.page, self.no = self.eng.read(self.name, pn), pn
        return self.page[pos % P] if pos % P < len(self.page) else None

    def close(self):
        if self.page is not None:
            self.eng.release(self.page)
            self.page = None


def sort_merge_join(eng, r, s, rcol, scol):
    """Sort both inputs into temporary files, then merge them.  Two frames in the merge: one page of each file.
    For every R tuple, the S tuples with the same key are read again from the start of their group, so duplicates on both
    sides give every pair; a group that starts on an earlier page than the cursor is on costs a page read again."""
    rs, ss = eng.temp("sortedR"), eng.temp("sortedS")
    external_sort(eng, r, rs, rcol)
    external_sort(eng, s, ss, scol)
    rc, sc = Cursor(eng, rs), Cursor(eng, ss)
    sp, rp, prev_k, prev_end = 0, 0, None, 0
    try:
        while True:
            t = rc.get(rp)
            if t is None:
                return
            k = t[rcol]
            if prev_k is not None and k > prev_k:
                sp = max(sp, prev_end)               # everything before the end of the last group has a smaller key
            while True:
                u = sc.get(sp)
                if u is None or u[scol] >= k:
                    break
                sp += 1
            q = sp
            while True:
                u = sc.get(q)
                if u is None or u[scol] != k:
                    break
                yield t + u
                q += 1
            prev_k, prev_end = k, q
            rp += 1
    finally:
        rc.close()
        sc.close()
        eng.delete(rs)
        eng.delete(ss)


def block_nested_loop_join(eng, r, s, rcol, scol):
    """Hold a block of memory-1 pages of R, scan S once per block.  Cost N_R + ceil(N_R / (B-1)) * N_S."""
    nr, B = eng.num_pages(r), eng.memory
    for i in range(0, nr, B - 1):
        block = [eng.read(r, j) for j in range(i, min(i + B - 1, nr))]
        table = {}
        for p in block:
            for t in p:
                table.setdefault(t[rcol], []).append(t)
        for j in range(eng.num_pages(s)):
            ps = eng.read(s, j)
            for u in ps:
                for t in table.get(u[scol], ()):
                    yield t + u
            eng.release(ps)
        for p in block:
            eng.release(p)


def in_memory_hash_join(eng, r, s, rcol, scol):
    """Build a hash table on R (all its pages stay in frames), probe with S.  Needs N_R <= B-1.  Cost N_R + N_S."""
    pages = [eng.read(r, i) for i in range(eng.num_pages(r))]
    table = {}
    for p in pages:
        for t in p:
            table.setdefault(t[rcol], []).append(t)
    for j in range(eng.num_pages(s)):
        ps = eng.read(s, j)
        for u in ps:
            for t in table.get(u[scol], ()):
                yield t + u
        eng.release(ps)
    for p in pages:
        eng.release(p)


def partition(eng, name, col, k, level, prefix):
    """Split a file into k files by hash of column `col`.  k output frames and 1 input frame.  Returns the names (None if empty)."""
    outs, names = [None] * k, [None] * k
    for i in range(eng.num_pages(name)):
        pg = eng.read(name, i)
        for t in pg:
            b = eng.h(t[col], level) % k
            if outs[b] is None:
                outs[b] = eng.new_page()
                names[b] = names[b] or eng.temp(prefix)
            outs[b].append(t)
            if len(outs[b]) >= eng.page_size:
                eng.write(names[b], outs[b])
                outs[b] = None
        eng.release(pg)
    for b in range(k):
        if outs[b] is not None:
            eng.write(names[b], outs[b])
    return names


def grace_hash_join(eng, r, s, rcol, scol, level=0):
    """R is the build side.  If it fits (N_R <= B-1 pages) build a hash table and probe with S.  Otherwise split both
    sides into B-1 partitions with the hash function of this level, write them, and join each pair of partitions in the same
    way with the next level's hash function.  A partition that did not get smaller (one key, or hopeless skew) is joined by
    block nested loop, which needs no hashing."""
    nr, B = eng.num_pages(r), eng.memory
    if nr == 0 or eng.num_pages(s) == 0:
        return
    if nr <= B - 1:
        yield from in_memory_hash_join(eng, r, s, rcol, scol)
        return
    rp = partition(eng, r, rcol, B - 1, level, "gR")
    sp = partition(eng, s, scol, B - 1, level, "gS")
    for a, b in zip(rp, sp):
        if a is not None and b is not None:
            if eng.num_pages(a) >= nr:
                yield from block_nested_loop_join(eng, a, b, rcol, scol)
            else:
                yield from grace_hash_join(eng, a, b, rcol, scol, level + 1)
        for x in (a, b):
            if x:
                eng.delete(x)
```

**`lab6_optimiser.py`**

```python
"""Lab 6, Part B: reference solution (System R dynamic programming over subsets, left-deep plans)."""
from itertools import combinations


def best_left_deep_order(model):
    """best[S] = (cost, order) of the cheapest left-deep plan that joins exactly the relations in S.
    The last relation r joined to S - {r} produces size(S) rows, which is model.join_cost(S - {r}, {r}),
    so best[S] = min over r in S of  best[S - {r}].cost + join_cost(S - {r}, {r}).
    About n * 2^(n-1) calls of join_cost."""
    n = model.n
    best = {frozenset([i]): (0, [i]) for i in range(n)}
    for k in range(2, n + 1):
        for subset in combinations(range(n), k):
            s = frozenset(subset)
            options = []
            for r in s:
                rest = s - {r}
                cost, order = best[rest]
                options.append((cost + model.join_cost(rest, {r}), order + [r]))
            best[s] = min(options, key=lambda o: o[0])
    return best[frozenset(range(n))][1]
```

**`lab6_tuning.sql`**

```sql
-- @setup
analyze place;
create index visit_day on visit (day, id) include (amount);

-- @q1
select count(*), sum(v.amount)
from visit v join place p on p.id = v.place_id
where p.country = :country and p.city = :city;

-- @q2
select count(*), sum(amount)
from visit
where day >= date ':month' and day < date ':month' + interval '1 month';

-- @q3
select v.id, v.day, v.amount
from visit v
join (select id from visit order by day, id offset :offset limit 20) x on x.id = v.id
order by v.day, v.id;

-- @q4
select count(*)
from refund r
where r.visit_id is not null
  and not exists (select 1 from visit v where v.id = r.visit_id);
```

**Why it works.**

- *`external_sort`* is pass 0 and the merge passes of L09 section 5 line for line. A pass costs `2N` because every page is read once and written once, so the count equals `2 N × passes`. Merging `B − 1` runs needs `B − 1` frames for input and one for output: exactly `B`.
- *`sort_merge_join`* never holds more than two pages (one per cursor). `sp` is the start of the S group of the current key; for the next R tuple with the same key it is **not moved**, so the group is read again, and for a larger key it jumps to `prev_end`, the end of the group just finished, because everything before it has a smaller key. Without that jump, a group that spans two pages would be read twice for every key.
- *`grace_hash_join`* splits with `h(key, level)`: the same function on both sides, so equal keys meet in the same partition. The recursion uses `level + 1`, an independent hash, so a partition that was merely unlucky splits further. A partition that did not get smaller (`eng.num_pages(a) >= nr`) must be one key repeated, and for it the block nested loop is the method that needs no hashing.
- *`best_left_deep_order`* is the table of L10 section 3. `best[S]` is the cheapest plan that joins exactly the set `S`; its last step costs `rows(S)` whatever the order before it, which is why only the cheapest plan for `S − {r}` needs to be remembered. It asks `join_cost` `n × 2^(n−1) − n` times.
- *The tuning file.* `analyze place` gives the planner statistics for the table that had none, so `q1` is estimated at about 600 rows instead of 1 and gets a hash join. One index on `(day, id)` that also *includes* `amount` serves `q2` (a range on `day`, answered from the index alone) and `q3` (the 150,020 first entries counted in the index; the join back to `visit` fetches only the 20 rows that matter). For `q4`, `NOT EXISTS` is an anti join, but `visit_id IS NOT NULL` is needed to keep the original's answer for refunds without a visit.

</details>

## Questions for your lab notes

1. In `external_sort`, how many frames does pass 0 hold at the moment it writes its first page? How many does a merge pass hold? Why can the same code not use `B` frames for input in the merge?
2. Your `sort_merge_join` re-reads a page when a key repeats in R. Construct a small input where it re-reads a lot, and say what a real system does to avoid that (hint: how many frames could it use for the group instead of one?).
3. For `q1`, replace `analyze place` by `create statistics … on country, city` plus `analyze place`. Does the estimate of the `place` scan change? What does that tell you about which of the two problems (missing statistics, dependent columns) mattered more here?
4. For `q3`, how many pages would the original need if there were no `OFFSET`, only `limit 20`, with the index `(day, id)`? What does that tell you about where the 664 pages of the repaired query go?
5. In Part B, change the cost of a plan to **include the rows of the base relations** (add `cards[i]` for each i). Does the dynamic program still work? Which property of the cost makes `best[S]` valid, and does the new cost keep it?

## Clean-up

```bash
python ../pgcourse.py stop          # or: reset, to delete the server and all its data
cd ~ && rm -rf ~/db-lab6
```
