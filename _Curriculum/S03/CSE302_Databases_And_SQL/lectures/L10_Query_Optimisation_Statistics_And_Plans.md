> **Navigation**: [← B3-DB syllabus](../README.md) · Week 10 · Lab: [Lab 6](../labs/LAB6_Execution_And_Optimisation.md) · Exercises: [Sheet 4](../exercises/SHEET4_Execution_And_Optimisation.md) · Previous: [L09](L09_Query_Execution_Joins_Sorting_And_Aggregation.md) · Next: [L11](L11_Transactions_Serialisability_And_Locking.md)

# L10 — Query Optimisation: Statistics, Estimates and Plans

| | |
| --- | --- |
| **Why this matters** | Find the first estimate that goes wrong and follow how it changes a plan. |
| **What you can do afterwards** | (1) say why the optimiser must *guess* the number of rows, and count the join orders it cannot try; (2) fill in a dynamic-programming table for three and four relations and find the cheapest left-deep join order; (3) show a case where a greedy rule picks a worse plan; (4) recompute the cost of a sequential scan and an index scan from the published parameters and match `EXPLAIN`; (5) read `pg_stats` and reproduce the planner's row estimate for an equality, a range and an AND; (6) name the five common ways an estimate goes wrong and fix each one; (7) read a slow plan by finding the **first node where estimate and actual part ways**; (8) rewrite a query so that it touches far fewer pages, and say when a rewrite changes the answer. |
| **You need** | L09 (operators, join costs, `EXPLAIN` reading); L08 (indexes, correlation); L02 (NULL) |
| **Reading** | DSC Ch 16 *Query Optimization*; PG Ch 14 *Performance Tips*, Ch 68 *How the Planner Uses Statistics* |
| **Time and route** | Two sittings of about 100 minutes: Part 1 is sections 1–5, Part 2 is sections 6–9, Part 3 is sections 10–17, with the summary in 18–20. Sections 1–5 compare plan searches. Sections 6–9 turn statistics into estimates. Sections 10–17 diagnose failures. Use Lab 6 and Sheet 4. |
| **Verified on** | PostgreSQL 17.4 (`autovacuum = off`, `jit = off`, no parallel workers, C locale), Python 3.13. Every number below is printed by [`../labs/lab6/demo_l10.py`](../labs/lab6/demo_l10.py); the command is given in each section. The search code is [`optimiser.py`](../labs/lab6/optimiser.py). Tables that `ANALYZE` reads completely (at most 30,000 rows) give the same statistics on every run; the demo keeps to that size. The PostgreSQL commands need `python demo_l10.py load` once. |

## Before you start

[L09](L09_Query_Execution_Joins_Sorting_And_Aggregation.md) distinguishes physical operators and counts their page transfers. [L08](L08_Indexes_B_Plus_Trees_And_Their_Use.md) covers index access.

## The big picture

**The whole lecture in six sentences.** There are many ways to run one query, and the database picks one *before* it runs anything, by estimating the cost of each in the unit of the last lecture. To estimate, it needs to know how many rows every step will produce, and it only has a summary of the table gathered earlier: that summary is the statistics. Searching all join orders is hopeless, so a classic method (dynamic programming over subsets of tables) finds the best one without trying them all. When the summary is wrong, or the question goes beyond what it can describe, the guess is wrong, and a wrong guess shows up as the wrong plan and many more pages. You find the problem by looking for the first plan node where *estimated rows* and *actual rows* part ways. The fix is almost never "turn a knob": it is better statistics, a different way of writing the query, or an index that matches it.

```mermaid
flowchart LR
    A["Statistics"] --> B["Estimated rows"]
    B --> C["Cheapest estimated plan"]
    C --> D["Observed loops and pages"]
```

**How to read this diagram.** Read estimates from leaves upward and compare them with the actual rows and loops. One early error can change the preferred join.

---

# Part 1 — The search: which plan, among so many?

## 1. The same query, ten times the work

Take three tables: `A` with 1,000 rows, `B` with 100 rows, `C` with 10 rows. `A` and `B` can be joined on a column with 100 different values on each side, and `B` and `C` on a column with 10 different values on each side. Nothing joins `A` with `C` directly. The query asks for all three together.

You can join them in several orders: first A with B, then C; or first B with C, then A; or (silly, but allowed) first A with C and then B. All give the same answer. Before reading on, make a guess: **how much do the orders differ in the work they cause?** Let us measure the work as "the number of rows each join step produces" (a join step has to produce, then pass on, each row; if it produces a lot, the next step has a lot to do). The numbers are:

| Order of joining | Rows after the first join | Rows after the second join | Total work |
| --- | --- | --- | --- |
| A, B, then C | A⋈B = 1,000 | 1,000 | **2,000** |
| B, C, then A | B⋈C = 100 | 1,000 | **1,100** |
| A, C, then B | A×C = 10,000 | 1,000 | **11,000** |

(`python demo_l10.py dp3` prints all six orders.) The best order does a tenth of the work of the worst. The last order starts by joining A with C, which have **no join condition**, so every A row pairs with every C row: 1,000 × 10 = 10,000 rows, a **cross product**. It is easy to say "of course the optimiser avoids that", but notice what it takes to avoid it: to know that A×C is huge *before* running it, the optimiser must know the sizes of tables and the effect of join conditions. That knowledge is the whole topic of this lecture.

**Where do these numbers come from?** From one rule that the whole lecture will use. If a join condition says "column x of table P equals column y of table Q", and x has `d_x` different values and y has `d_y`, then **a pair (row of P, row of Q) matches with probability `1 / max(d_x, d_y)`**. So

```text
rows(P ⋈ Q) = rows(P) × rows(Q) / max(d_x, d_y)
```

For A⋈B: `1,000 × 100 / max(100, 100) = 1,000`. For B⋈C: `100 × 10 / max(10, 10) = 100`. For the three together, apply the rule for both conditions: `1,000 × 100 × 10 / (100 × 10) = 1,000`. This rule assumes that the matches are spread evenly and that the two conditions are independent. When it is wrong, plans go wrong; that is the second half of the lecture.

**In short:** the join order changes the number of intermediate rows by orders of magnitude, and the number of rows is estimated with `rows × rows / max(distinct)`.

## 2. How many plans are there?

You might think: "the computer is fast, let it try all orders." Count them. With `n` tables, a **left-deep** plan joins the tables one after another in some order: the first two, then the third to that result, and so on. There are `n!` such orders. A plan may also join two *results* with each other (a **bushy** tree), and there are `(2n − 2)! / (n − 1)!` trees in all (`python demo_l10.py orders`):

| relations n | left-deep orders n! | all join trees (2n−2)!/(n−1)! |
| --- | --- | --- |
| 2 | 2 | 2 |
| 3 | 6 | 12 |
| 4 | 24 | 120 |
| 5 | 120 | 1,680 |
| 6 | 720 | 30,240 |
| 8 | 40,320 | 17,297,280 |
| 10 | 3,628,800 | 17,643,225,600 |
| 12 | 479,001,600 | 28,158,588,057,600 |

A report query with 12 tables is not unusual. Even only the left-deep orders are half a billion, and for each you would still have to choose a join method for every step (hash, merge, nested loop: another factor `3^11`) and a scan method for every table. Nobody can try them all. The optimiser **must not** look at every plan, and it must still find a good one.

**What people mix up.** "The optimiser finds the best plan." It finds the plan with the lowest *estimated* cost among those it *looked at*. Section 5 shows a cheap rule that picks a bad plan, and sections 10–15 show good searching on bad estimates.

## 3. Dynamic programming over subsets: the idea of System R

Here is the observation that saves us. Suppose we know the cheapest way to join the tables of the set `{A, B}` and the cheapest way to join `{B, C}`, and so on. To find the cheapest way for `{A, B, C}`, we do not have to try all orders. Look at the **last** table that is joined. It is A, or B, or C. If A is last, the plan is "join B and C in the best possible way, then join A to the result". Why *the best* way for {B, C}? Because the cost of the last step, the rows of `{A, B, C}`, is the same **whatever** order was used before it: the size of a join of a set does not depend on how you got there (that is a property of our size rule). So only the cost of the earlier steps can differ, and we want those as small as possible.

This is called the **principle of optimality**, and it turns the search into a table: for each set `S` of tables, store the cheapest plan `best(S)`. Then

```text
cost(best(S)) = min over r in S of  [ cost(best(S − {r})) + rows(S) ]
```

Fill the table **from small sets to big sets**. This is **dynamic programming**; applied to join orders it is the method of the IBM research system System R, and variants of it are in use today. Here it is for our three tables, with `rows(S)` from the rule of section 1 (`python demo_l10.py dp3`):

| set S | rows(S) |
| --- | --- |
| A B | 1,000 |
| A C | 10,000 (no condition: cross product) |
| B C | 100 |
| A B C | 1,000 |

| set S | last relation added: cost of `best(S − last) + rows(S)` | best order | best cost |
| --- | --- | --- | --- |
| A B | last B: 0 + 1,000; last A: 0 + 1,000 | BA | 1,000 |
| A C | 0 + 10,000 either way | CA | 10,000 |
| B C | 0 + 100 either way | CB | 100 |
| A B C | last A: `best(BC)` 100 + 1,000 = **1,100**; last B: `best(AC)` 10,000 + 1,000 = 11,000; last C: `best(AB)` 1,000 + 1,000 = 2,000 | **CBA** (B, C first, then A) | **1,100** |

Read the last row slowly. There were three ways to finish, and each one reuses a cost from an earlier row. Nothing was tried twice. The winner is "join B and C, then A": the plan that the full table of all six orders found as well (1,100).

```mermaid
flowchart BT
    A["A"] --> AB["AB 1000"]
    B["B"] --> AB
    A --> AC["AC 10000"]
    C["C"] --> AC
    B --> BC["BC 100"]
    C --> BC
    AB --> ABC["ABC: best last step = A, cost 1100"]
    AC --> ABC
    BC --> ABC
```

**How to read this diagram.** Each box is a set of tables whose best plan we computed; an arrow means "the best plan of the box above can end by adding the missing table to the box below". Singletons at the bottom cost nothing; pairs come next; the set of all three needs all three of its pairs. The thing to notice is that the picture has **one box per subset** (here 7), not one per order (6 orders, but for 12 tables 479 million against 4,095 boxes).

**Four tables.** Now a table of four, to see the method work when it matters. `A` = 100 rows, `B` = 10, `C` = 1,000, `D` = 10; the conditions: A–B (50 and 50 distinct values), B–C (10 and 100), C–D (1,000 and 50) (`python demo_l10.py dp4`). First all sets of two, then three, then four:

| set S | rows(S) | best order | best cost |
| --- | --- | --- | --- |
| A B | 20 | BA | 20 |
| A C | 100,000 | CA | 100,000 |
| A D | 1,000 | DA | 1,000 |
| B C | 100 | CB | 100 |
| B D | 100 | DB | 100 |
| C D | 10 | DC | 10 |

| set S | rows(S) | cost of each choice of the **last** relation (order of the whole plan = best order of the rest, then last) | best order | best cost |
| --- | --- | --- | --- | --- |
| A B C | 200 | last A: 300 (via CB); last B: 100,200 (via CA); last C: 220 (via BA) | BAC | 220 |
| A B D | 200 | last A: 300; last B: 1,200; last D: 220 | BAD | 220 |
| A C D | 1,000 | last A: 1,010 (via DC); last C: 2,000 (via DA); last D: 101,000 (via CA) | DCA | 1,010 |
| B C D | 1 | last B: 11 (via DC); last C: 101; last D: 101 | DCB | **11** |


| set S | rows(S) | last A | last B | last C | last D | best order | best cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A B C D | 2 | `best(BCD)` 11 + 2 = **13** | `best(ACD)` 1,010 + 2 = 1,012 | `best(ABD)` 220 + 2 = 222 | `best(ABC)` 220 + 2 = 222 | **DCBA** | **13** |

Each cell is the best cost of the set *without* that relation (taken from the table above) plus the rows the last step produces. The cheapest plan joins D with C first (10 rows), then B (1 row), and only at the end A. Brute force over all 24 orders gives the same cost, 13. The other three finishes cost 1,012, 222 and 222: up to 100 times more.

**What does it cost to find this?** Count the cells we filled: for each set of `k` tables, `k` choices of the last table. The total over all sets is `n × 2^(n−1) − n`: 28 for `n = 4` (6 sets of two × 2, 4 sets of three × 3, 1 set of four × 4 = 12 + 12 + 4) and **24,564 for n = 12**, against 479 million orders (`python demo_l10.py dpcount`):

| n | cost evaluations of left-deep DP | orders brute force must cost (n!) | cost evaluations of bushy DP |
| --- | --- | --- | --- |
| 4 | 28 | 24 | 25 |
| 6 | 186 | 720 | 301 |
| 8 | 1,016 | 40,320 | 3,025 |
| 10 | 5,110 | 3,628,800 | 28,501 |
| 12 | 24,564 | 479,001,600 | 261,625 |

For `n = 4` DP is not cheaper than brute force (28 against 24); from `n = 5` it is, and then the gap grows without limit: `2^n` against `n!`. **Bushy** plans need more work, `(3^n − 2^(n+1) + 1) / 2` splits of the sets into two parts, which is why many systems search left-deep plans thoroughly and bushy plans less. PostgreSQL searches with this kind of dynamic programming while a query has fewer than `geqo_threshold` tables in its `FROM` list (the setting is 12) and switches to a randomised search beyond that; both are configurable.

🔬 **Section Challenge — The table**

**Challenge 1 (Compute):** Add a fourth relation `D` with 20 rows to A, B, C of section 1, joined to C on columns with 10 distinct values on each side. (a) What is `rows(C D)`? (b) What is `rows(B C D)`, with the B–C condition of section 1? (c) How many cells does the DP table need for four relations?

<details><summary>Answer</summary>

(a) `rows(CD) = 10 × 20 / max(10, 10) = 20`. (b) B and D have no condition between them, so apply the two conditions that are inside `{B, C, D}`, B–C and C–D: `100 × 10 × 20 / (max(10, 10) × max(10, 10)) = 20,000 / 100 = 200`. (c) `4 × 2^3 − 4 = 28`, the same as for any four relations: the number of cells depends on `n` only, the conditions change the *values* in the cells.

</details>

## 4. What the dynamic program leaves out

Our cost counted *rows produced*. A real cost also depends on **how** each join is done (L09, section 13: a hash join, a merge join or an index join can win), and a merge join is cheaper if its input arrives **sorted**. So a real optimiser keeps for each set not one best plan but the cheapest plan **for each interesting order**: the cheapest overall, and the cheapest that delivers rows sorted by a column that a later step could use. This is the one change System R made to the principle of optimality, and it is easy to forget: "cheapest" is not a single number once order matters. Our table is the simple form.

Two more things are left out. **Cross products** are allowed in our table (they are just very expensive joins), while real optimisers by default combine only tables that are connected by a condition, unless nothing else is possible. And **the cost of one step** in this model is the number of rows produced; where PostgreSQL's numbers come from is Part 2.

## 5. A cheap rule that picks the wrong plan

A simpler search is **greedy**: start with the smallest table, and always join next the table that makes the next intermediate result smallest. It looks at about `n²` choices instead of `2^n`. It is not stupid: on many queries it finds the best order. Here it is on the four tables of section 3 (`python demo_l10.py greedy`):

| step | candidates (result size if joined next) | chosen order so far | rows produced |
| --- | --- | --- | --- |
| start | B (10 rows) and D (10 rows) tie; take B | B | – |
| 2 | A (20), C (100), D (100): A is smallest | BA | 20 |
| 3 | C (200), D (200): tie; take C | BAC | 200 |
| 4 | D (2) | BACD | 2 |

Greedy's cost is `20 + 200 + 2 = 222`. The DP found `DCBA` with cost **13**. Greedy's mistake is the second step: joining A looks cheap (20 rows), but it leaves C and D for later, when the result is already 200 rows, so the next steps work on 200 rows each. The DP's plan joins first the pair (C, D), which has just 10 rows, and the intermediate results stay tiny all the way. Greedy never looks ahead; the table does. The locally cheapest step can be the worst start for the steps after it.

| | Dynamic programming | Greedy |
| --- | --- | --- |
| Cells or choices | `n 2^(n−1)` | about `n²` |
| Finds the best order (given the sizes) | always | not always (222 against 13 here) |
| Used when | up to about a dozen tables | very many tables, or as a start for a random search |

**In short:** the optimiser fills a table with the cheapest plan for every set of tables, small sets first; this costs `n × 2^(n−1)` evaluations instead of `n!`; and a rule like "smallest next result" can be 17 times worse.

---

# Part 2 — The guess: what the cost model does with statistics

Part 1 assumed we knew `rows(S)`. PostgreSQL does not know it: it has to compute it from a summary of the table. This part shows the arithmetic, so that Part 3, where the arithmetic goes wrong, is not a mystery.

## 6. The price list: the cost of one scan, computed by hand

PostgreSQL measures cost in arbitrary units, with the cost of reading **one page in sequence = 1.0**. The other prices are settings that you can read with `SHOW`:

| Setting | Value | Meaning |
| --- | --- | --- |
| `seq_page_cost` | 1.0 | reading a page that follows the last one |
| `random_page_cost` | 4.0 | reading a page somewhere else |
| `cpu_tuple_cost` | 0.01 | processing one row |
| `cpu_index_tuple_cost` | 0.005 | processing one index entry |
| `cpu_operator_cost` | 0.0025 | evaluating one operator (`<`, `=`, …) |

**A sequential scan.** Read every page, process every row, evaluate each condition on each row. The table `item` has 455 pages (`relpages`) and 30,000 rows (`reltuples`), numbers kept in `pg_class`:

```text
cost = pages × seq_page_cost + rows × cpu_tuple_cost + rows × (number of conditions) × cpu_operator_cost
```

(`python demo_l10.py costseq`)

| query | by hand | EXPLAIN total cost |
| --- | --- | --- |
| `select * from item` | 455 × 1 + 30,000 × 0.01 + 0 = 755.00 | 755.00 |
| `… where x < 2500` | 455 + 300 + 30,000 × 1 × 0.0025 = 830.00 | 830.00 |
| `… where x < 2500 and cat = 7` | 455 + 300 + 30,000 × 2 × 0.0025 = 905.00 | 905.00 |

All three match to the last digit. (`EXPLAIN` also shows a **startup** cost, the cost before the first row can come out: 0.00 for a scan.)

**An index scan.** This one takes more steps, but each is arithmetic. We look at `where id < 1000`: `id` is the primary key, and the rows were inserted in id order, so the table is stored in index order (`correlation = 1`, section 7). The planner estimates 999 matching rows (`python demo_l10.py costindex`):

| part | how it is computed | value |
| --- | --- | --- |
| index tuples read | selectivity × index tuples = 0.0333 × 30,000 | 999 |
| index pages read | ceil(999 × 84 index pages / 30,000) | 3 |
| index page cost | 3 × `random_page_cost` | 12.0000 |
| index tuple cost | 999 × (`cpu_index_tuple_cost` + `cpu_operator_cost`) | 7.4925 |
| descent | ceil(log2(30,000)) × `cpu_operator_cost` + (tree height 1 + 1) × 50 × `cpu_operator_cost` | 0.2875 |
| heap pages if the rows lie in key order | `random_page_cost` + (ceil(0.0333 × 455) − 1) × `seq_page_cost` = 4 + 15 | 19.0000 |
| heap pages if the rows lie anywhere | 455 pages × `random_page_cost` | 1,820.0000 |
| heap I/O, mixed by correlation² (= 1.0) | max + corr² × (min − max) | 19.0000 |
| heap tuple cost | 999 × `cpu_tuple_cost` | 9.9900 |
| **total** | index + heap I/O + heap rows | **48.77** |

```text
$ python demo_l10.py costindex
EXPLAIN says: Index Scan using item_pkey on item  (cost=0.29..48.77 rows=999 width=81) (actual rows=999 loops=1)
```

Both agree: 48.77 (the startup cost 0.29 is the descent, 0.2875). Look at the two lines about heap pages, because they are the idea behind L08's section on why the planner ignores an index. If the rows that match lie **together**, the heap part costs 19; if they lie **scattered**, it can cost up to 1,820, nearly the whole table at random-read prices, and then a sequential scan at 755 would be cheaper. The column that tells the planner which case it is in is `correlation` in `pg_stats`: +1 or −1 for rows in key order, near 0 for scattered. (The mixing by correlation² is the planner's own rule; we show it as it is, not as a law of nature.)

**In short:** a plan's cost is pages × price + rows × price; for a scan you can recompute it exactly from `relpages`, `reltuples`, the settings and `correlation`.

## 7. What `ANALYZE` keeps: the statistics

To compute `rows(S)` and the selectivity of every condition the planner needs to know **what is in the columns**. It cannot read the table at planning time, so `ANALYZE` reads a sample of it earlier (300 × `default_statistics_target` rows, that is 30,000 rows at the default of 100; **a table of up to 30,000 rows is read completely**, which is why the numbers on this page repeat exactly) and stores a summary per column in `pg_stats`:

| `pg_stats` column | What it holds | Used for |
| --- | --- | --- |
| `null_frac` | the share of NULLs | `IS NULL`, and every other condition, which never matches NULL |
| `n_distinct` | the number of different values; **negative** means "that fraction of the rows" (−1 = all different) | equality on a value not in the list; join size; `GROUP BY` size |
| `most_common_vals`, `most_common_freqs` | the most frequent values (up to 100) and the share of each | equality on a frequent value; skew |
| `histogram_bounds` | bounds of 100 bins that each hold the same number of rows, for the values **not** in the list above | ranges (`<`, `>`, `BETWEEN`) |
| `correlation` | how well the order of the values matches the order of the rows in the table | the cost of index scans (section 6) |

For our table `item` (30,000 rows), the status column has four values with these shares (`python demo_l10.py estimates`):

```text
$ python demo_l10.py estimates
pg_stats for item.status: n_distinct = 4, null_frac = 0, most_common_vals = ['done', 'open', 'late', 'lost'], most_common_freqs = [0.9016333, 0.059866667, 0.028033333, 0.010466667]
```

and the column `x` (almost unique: `n_distinct = -0.316` means 31.6% of 30,000 = 9,490 different values) has 100 frequent values with a total share of 0.0285, and 101 histogram bounds.

## 8. From the summary to a row count: four conditions by hand

The planner's job for one condition is to turn the summary into a **selectivity**, the share of rows that satisfy it. Then `rows = selectivity × reltuples`. We do all cases by hand and compare with `EXPLAIN`'s estimate and with the true count.

**Equality with a frequent value.** `status = 'open'`: look it up in the list: share 0.059866667; times 30,000 = 1,796. Exact, because the sample is the whole table.

**Equality with another value.** `x = 1234`: not in the list. The rows not in the list (`1 − 0.0285` of them) are spread over the values not in the list (9,490 − 100 = 9,390 of them). If all were equally frequent each would have `(1 − 0.0285) / 9,390 = 0.000103` of the rows: **3.10 rows**. The planner says 3. The truth is 1: the planner does not know that this value is rarer than average. It cannot know; the summary has no entry for it.

**A range: the histogram, drawn as a table.** The 100 bins of `item.x` are too many to draw, so use a small table to see how it works (`python demo_l10.py histogram`): 2,000 rows whose `x` values are all different, summarised with `statistics 10`, that is 10 bins:

| bin | values from .. to | the planner believes | rows really in it |
| --- | --- | --- | --- |
| 1 | 1 .. 202 | 10.0% (200 rows) | 199 |
| 2 | 202 .. 402 | 10.0% (200 rows) | 200 |
| 3 | 402 .. 602 | 10.0% (200 rows) | 200 |
| 4 | 602 .. 802 | 10.0% (200 rows) | 200 |
| 5 | 802 .. 1002 | 10.0% (200 rows) | 200 |
| 6 | 1002 .. 1202 | 10.0% (200 rows) | 200 |
| 7 | 1202 .. 1402 | 10.0% (200 rows) | 200 |
| 8 | 1402 .. 1602 | 10.0% (200 rows) | 200 |
| 9 | 1602 .. 1802 | 10.0% (200 rows) | 200 |
| 10 | 1802 .. 2002 | 10.0% (200 rows) | 201 |

The bins are chosen so that each holds the same number of rows. How many rows have `x < 500`? Use your finger: 500 lies in bin 3 (402 .. 602), `(500 − 402) / (602 − 402) = 0.49` of the way through it. Bins 1 and 2 are completely below, so the position in the histogram is `(2 + 0.49) / 10 = 0.249`. One more correction: the histogram counts a value that sits exactly on a bound as "at or below", so for `<` the planner takes off the share of **one value**, `1 / 2000 = 0.0005`. Selectivity 0.2485, times 2,000 rows, is **497**:

```text
$ python demo_l10.py histogram
position in the histogram = (2 full bins + 0.4900 of a bin) / 10 bins = 0.2490
EXPLAIN estimates: 497 rows;  really: 497 rows
```

Estimate and truth agree, because the values are spread evenly **inside** the bin: the planner draws a straight line and the data lie on it. Now the same on 2,000 values that are *not* spread evenly: `x = i³ / 4`, many small values and few large ones. The bins still hold 200 rows each, but have very different widths: the first is 0 .. 2,000,000, the last is 1,458,000,000 .. 2,000,000,000.

| bin | values from .. to | rows the planner believes | rows really |
| --- | --- | --- | --- |
| 1 | 0 .. 2,000,000 | 200 | 199 |
| 5 | 128,000,000 .. 250,000,000 | 200 | 200 |
| 6 | 250,000,000 .. 432,000,000 | 200 | 200 |
| **7** | **432,000,000 .. 686,000,000** | **200** | **200** |
| 10 | 1,458,000,000 .. 2,000,000,000 | 200 | 201 |

For `x < 500,000,000`: bin 7 contains the value, `0.2677` of the way through (`(500 − 432) / (686 − 432)`). Position `(6 + 0.2677) / 10 = 0.6268`, minus one value's share 0.0005: 0.6263, times 2,000 = **1,253**. `EXPLAIN` says 1,253. The truth: **1,259**.

```text
$ python demo_l10.py histogram
EXPLAIN estimates: 1253 rows;  really: 1259 rows
inside bin 7 the planner assumes 54 of its 200 rows are below 500000000; really 60
```

Where do the 6 rows come from? Inside bin 7 the planner assumes `0.2677 × 200 = 54` rows lie below 500,000,000. Really there are 60: the values in this bin are *denser at the low end*, and a straight line through a bend is wrong by a few rows. With 100 bins per column instead of 10, the bend inside one bin is smaller, which is why the default of 100 gives estimates within about one per cent for most columns.

**An AND of two conditions.** The planner multiplies the selectivities, as if the two conditions were independent: `status = 'open' and x < 2500`: `0.059867 × 0.2444 × 30,000 = 439`. Truth: 448. Close, because `status` and `x` have nothing to do with each other in this data.

All together (`python demo_l10.py estimates`):

| condition | the planner's arithmetic | by hand | EXPLAIN estimate | true count |
| --- | --- | --- | --- | --- |
| `status = 'open'` | in the most-common list: 0.0598667 × 30,000 | 1,796 | 1,796 | 1,796 |
| `status = 'lost'` | in the list: 0.0104667 × 30,000 | 314 | 314 | 314 |
| `x = 1234` | not in the list: (1 − 0.0285) / (9,490 − 100) = 0.000103, × 30,000 | 3 | 3 | 1 |
| `x < 2500` | histogram position 0.2423, minus one value's share 0.000106, times the non-listed share 0.9715, plus 0.0091 from the list = 0.2444, × 30,000 | 7,331 | 7,331 | 7,326 |
| `status = 'open' and x < 2500` | AND: 0.05987 × 0.2444 × 30,000 | 439 | 439 | 448 |

Each "by hand" number was computed by the demo from `pg_stats` alone with the rules of this section, and equals what PostgreSQL printed. (The rule "take off one value's share" was found by testing: on 80 random range conditions the formula matched `EXPLAIN` on 77 and was off by one row on the others.)

**The three guesses that are always made:**

| Assumption | What it means | Breaks when |
| --- | --- | --- |
| **Uniformity** inside a bin, and among the values that are not in the frequent list | a straight line inside a bin | the data bend inside a bin |
| **Independence** of conditions | `P(A and B) = P(A) × P(B)` | the columns are related (section 10) |
| **The summary is current** | the table looks now like the sample of then | many rows were added or changed since (section 12) |

🔬 **Section Challenge — A row estimate by hand**

**Challenge 2 (Compute):** A table of 50,000 rows has a column `price` with histogram bounds `0, 100, 250, 400, 700, 1000` (five bins), `n_distinct = 800`, no frequent values and no NULLs. What does the planner estimate for `price < 325`? The true count is 23,100. Give one reason why the two could differ.

<details><summary>Answer</summary>

325 lies in bin 3 (250 .. 400), `(325 − 250) / (400 − 250) = 0.5` of the way: position `(2 + 0.5) / 5 = 0.5`. Minus one value's share, `1/800 = 0.00125`: 0.49875; × 50,000 = **24,938** rows. The planner believes each bin holds 20% of the rows (10,000) and the values are spread evenly inside it. The true count is lower by 1,838: that is what you see if the values in bin 3 are denser near its **upper** end (many rows between 325 and 400) than the straight line assumes. Any reason that says "not evenly spread inside the bin" is right; "the histogram is out of date" is also possible, and a different cause (section 12).

</details>

## 9. Why one wrong number matters: the estimate chooses the plan

The estimate is not a decoration on the plan; it is what the plan was *chosen with*. Remember the table of L09, section 13: a nested loop with an index is the cheapest join when **few** rows have to be looked up, and a hash join is the cheapest when many have to. The planner's rule for choosing between them is the same comparison: "the nested loop costs about `rows × (pages per lookup)`; the hash join costs about `pages of both tables`". The only thing that tells it which is smaller is **the estimate of `rows`**. If the estimate says 197 and the truth is 9,921, the planner takes the nested loop and each of the 9,921 lookups reads pages. If it says 9,921, it takes the hash join. Section 12 shows exactly this, with measured pages.

So the next part has one theme. *A plan is only as good as the numbers it was built from, and the numbers come from a summary of the table with three built-in assumptions (uniform, independent, current).* We go through the ways to break each assumption, and for each one the repair.

---

# Part 3 — When the guess is wrong

## 10. Independence broken: two columns that are really one

The table `item` has a `city` (200 values, 1 to 200) and a `country` (20 values). Every city belongs to exactly one country: city 7 is in country 1. Ask for the items of city 7 in country 1:

```sql
select * from item where city = 7 and country = 1;
```

By the rule of independence, the planner multiplies: `1/200 × 1/20 × 30,000 = 7.5` rows. But **if the city is 7, the country is 1 for sure**; the second condition removes nothing, and the true answer is the number of items of city 7 (`python demo_l10.py correlated`):

```text
$ python demo_l10.py correlated
by hand, independent: 1/200 x 1/20 x 30000 = 7.5 rows
without extended statistics: estimate 8, true 153
```

A factor of 19. The planner knows the statistics of each column well; it does not know that one column *determines* the other. PostgreSQL lets you tell it, with an **extended statistics object**:

```sql
create statistics item_cc (dependencies, mcv) on city, country from item;
analyze item;
```

`dependencies` stores "column 3 (city) determines column 4 (country) with a degree of 1.0" (the output shows `{"3 => 4": 1.000000}`), and `mcv` stores the most common *pairs* of values. Then:

```text
$ python demo_l10.py correlated
with extended statistics:  estimate 153, true 153
```

| | Estimate | True | Error |
| --- | --- | --- | --- |
| Before | 8 | 153 | 19 times too small |
| After `create statistics … ; analyze` | 153 | 153 | none |

**What people mix up.** "More statistics on each column helps." It does not here: each column's statistics were already perfect. What was missing was a statement about the **pair**. The planner never looks for relations between columns by itself, because there are too many possible pairs; you name the pairs that matter (typical ones: city and country, a product and its category, a status and a date that depends on it).

## 11. A function around the column: no statistics at all

```sql
select * from item where lower(name) = 'name7';
```

The column `name` has good statistics. But the condition is not on `name`; it is on `lower(name)`, a value the planner has **no summary of**. It falls back to a built-in guess for "an equality on something unknown": 0.5% of the rows. 0.5% of 30,000 is 150 (`python demo_l10.py function`):

```text
$ python demo_l10.py function
no index: estimate 150, true 31
Seq Scan on item  (cost=0.00..905.00 rows=150 width=81) (actual rows=31 loops=1)
```

The estimate (150) is off by a factor of 5, and the plan is a sequential scan of 455 pages: the ordinary index on `name` (if there were one) cannot help, because the index holds `name`, not `lower(name)`. The repair is an **index on the expression**:

```sql
create index item_lname on item (lower(name));
analyze item;
```

It does two things at once: it gives the query an index to use, and `ANALYZE` now also computes statistics **for the expression**:

```text
$ python demo_l10.py function
after create index item_lname on item (lower(name)); analyze item:  estimate 29, true 31
Bitmap Heap Scan on item  (cost=4.51..98.98 rows=29 width=81) (actual rows=31 loops=1)
  Buffers: shared hit=33
```

| | Estimate | True | Pages |
| --- | --- | --- | --- |
| Before: no index | 150 | 31 | 455 |
| After: index on `lower(name)` | 29 | 31 | 33 |

The general lesson: **any function or arithmetic around a column hides the column** from both the statistics and the indexes. The same holds for `extract(year from ts) = 2026`, `ts::date = …`, `price * 1.2 > 100`, `name || ' ' || surname = …`. Section 16 shows the other fix: write the condition in a form that leaves the column alone.

## 12. Statistics older than the data

The summary is made when `ANALYZE` runs, and it is not updated by each insert. (In a normal installation a background process, *autovacuum*, runs `ANALYZE` after a sufficient number of changes; **on the course server it is switched off**, so you see what happens when nobody does it.) A common case: a table receives a big load, and queries about the newest data come before the next `ANALYZE`.

The table `ev` records events with a time stamp, one per minute. When `ANALYZE` ran, it held 10,000 events (January 1 to January 7). Then 10,000 more were added (up to January 14), with no `ANALYZE`. The query: all events since January 8, joined to a table `dim` of 100,000 rows (L09's tables had 30,000 rows; this one is bigger so that the join method matters):

```sql
select count(dim.label)
from ev join dim on dim.id = ev.k
where ev.ts >= timestamp '2026-01-08';
```

`python demo_l10.py stale` prints the plan before and after `analyze ev`.

```text
$ python demo_l10.py stale
-- statistics from before the second load
Aggregate  (cost=1395.30..1395.31 rows=1 width=8) (actual rows=1 loops=1)
  Buffers: shared hit=29906
  ->  Nested Loop  (cost=0.58..1394.81 rows=197 width=8) (actual rows=9921 loops=1)
        ->  Index Scan using ev_ts on ev  (cost=0.29..13.73 rows=197 width=4) (actual rows=9921 loops=1)
        ->  Index Scan using dim_pkey on dim  (cost=0.29..7.01 rows=1 width=12) (actual rows=1 loops=9921)
              Buffers: shared hit=29763
-- after: analyze ev
Aggregate  (cost=3362.93..3362.94 rows=1 width=8) (actual rows=1 loops=1)
  Buffers: shared hit=1476
  ->  Hash Join  (cost=530.92..3338.13 rows=9921 width=8) (actual rows=9921 loops=1)
        ->  Seq Scan on dim  (cost=0.00..2333.00 rows=100000 width=12) (actual rows=100000 loops=1)
              Buffers: shared hit=1333
        ->  Hash  (cost=406.91..406.91 rows=9921 width=4) (actual rows=9921 loops=1)
```

Read the first plan with section 9 in mind. The table `ev` has 20,000 rows (the planner learns the size from the file, which is current), but its histogram of `ts` ends on January 7. The condition `ts >= January 8` is *beyond the end of the histogram*, so the planner believes almost no row qualifies: **197 rows**. For 197 rows, one index lookup into `dim` each is cheap (cost 7.01 per lookup), so it chooses the nested loop. The truth is 9,921 rows, and `loops=9,921` shows what that costs: 29,763 page accesses for the inner index scan alone, **29,906 pages** in total. After `analyze ev` the estimate is 9,921, the planner chooses a hash join, and the same query touches **1,476 pages**: a factor of 20, with the same SQL and the same data.

| | Estimate for the scan of `ev` | True | Join method | Pages |
| --- | --- | --- | --- | --- |
| Before `analyze` | 197 | 9,921 | Nested loop: 9,921 index lookups | 29,906 |
| After `analyze` | 9,921 | 9,921 | Hash join: `dim` read once (1,333 pages) | 1,476 |

(The planner's own *cost* for the bad plan is **lower** than for the good one: 1,395 against 3,363. It is not wrong about its arithmetic; it is wrong about its input.)

**The same problem in real life:** a table that is loaded every night and queried every morning; a time column whose newest values are always beyond the last `ANALYZE`; a temporary table that is created and joined in the same transaction (it has no statistics at all until you run `ANALYZE` on it, and many scripts never do).

## 13. Skew and errors that multiply

**Skew in a join.** The planner estimates a join from the number of distinct values: each row of one side matches `rows(other) / n_distinct` rows of the other. That assumes every key is equally popular. Now take a table `evt` of 30,000 events whose column `cust` is 1 for half of all rows and spread over customers 2 to 1,000 for the other half (`python demo_l10.py skew`):

```text
$ python demo_l10.py skew
pg_stats for evt.cust: n_distinct = 1000, most common value 1 with frequency 0.5
```

Query A finds the customer *by name*, and joins: `select count(*) from evt e join cust c on c.id = e.cust where c.name = 'big'`. The name 'big' belongs to customer 1. The planner reads `where c.name = 'big'` and knows: **one customer**. It does not know *which*. With 1,000 distinct customers it assumes this customer has 30,000 / 1,000 = 30 events. Query B writes the key into the query: `where e.cust = 1`, so the planner looks up the value 1 in the frequent-value list.

| | Plan | Estimated rows | True rows | Error |
| --- | --- | --- | --- | --- |
| Query A (customer found through another table) | Nested loop, one customer, index on `evt` | 30 | 15,000 | 500 times too small |
| Query B (the value is in the query) | Bitmap scan on `evt` | 15,000 | 15,000 | none |

The statistics of `evt.cust` *know* that value 1 is popular. The problem is that in query A the planner cannot connect "the customer called 'big'" with "the value 1". There is no setting that repairs this: the usual repairs are to look the key up first and put it into the query (as parameters or in a second query), or to test whether a rewrite makes the planner see the value. Know that the problem exists, because it explains why a query is fast for most customers and terrible for one.

**Errors multiply.** Sections 10 and 12 each had one wrong number. What happens above it in the tree? Take the self-join of `item` with itself on `id`, each side filtered by `city = 7 and country = 1` (the correlated pair of section 10). Estimated and actual rows at every node (`python demo_l10.py levels`, third table):

| node | estimated rows (per loop) | actual rows (all loops) | loops | actual / estimate |
| --- | --- | --- | --- | --- |
| Aggregate | 1 | 1 | 1 | 1.0 |
| Nested Loop | 1 | 153 | 1 | 153.0 |
| &nbsp;&nbsp;Seq Scan on `item` | 8 | 153 | 1 | 19.1 |
| &nbsp;&nbsp;Index Scan on `item` | 1 | 153 | 153 | 153.0 |

Each filter alone is 19 times too small. The inner side is looked up 153 times, and each lookup returns one row, so as a total `153`, but the planner estimated **1** row per lookup *and* only 8 outer rows, so for it the join returns 1 row (it clamps every estimate at 1). The two errors of 19 times each have become an error of 153 times at the join: wrong estimates that sit under a join are **multiplied** into the join's estimate. With three or four such joins on top the estimate can be wrong by a million, and the planner picks the join methods of each level on that estimate. This is why the first wrong node matters more than the last (section 15).

## 14. `ORDER BY … LIMIT` and the index that looks too good

The table `log` has 30,000 rows; the last 300 (`id > 29,700`) have `kind = 'rare'`, all others `'common'`. We want the first 10 rare rows by `id`:

```sql
select * from log where kind = 'rare' order by id limit 10;
```

There is an index on `id` (the primary key). The planner thinks: "300 of 30,000 rows are rare, spread evenly; to find 10 of them, walk the `id` index from the start and filter: after about 1,000 rows I have 10". The plan walks the primary key, and the cost estimate is low. But `kind` and `id` are *correlated*: all rare rows are at the **end**, which the summary does not say (section 7: `correlation` is per column, not between columns). (`python demo_l10.py limit`)

```text
$ python demo_l10.py limit
Limit  (cost=0.29..39.42 rows=10 width=51) (actual rows=10 loops=1)
  Buffers: shared hit=390
  ->  Index Scan using log_pkey on log  (cost=0.29..1174.29 rows=300 width=51) (actual rows=10 loops=1)
        Filter: (kind = 'rare'::text)
        Rows Removed by Filter: 29700
```

`Rows Removed by Filter: 29700`: the scan walked **29,700 rows**, nearly the whole table, before the first rare row. 390 pages. The `LIMIT` is cheap only if the rows come early, and the planner assumed they do (L09, section 4: a limit is cheap only above a pipeline *that finds rows early*). The repair is an index that matches the condition **and** the order:

```sql
create index log_kind_id on log (kind, id);
```

Now the index is ordered by `kind` first, then `id`: the rare rows are next to each other, in `id` order, and the first 10 are the first 10 entries after the descent.

```text
$ python demo_l10.py limit
Limit  (cost=0.29..12.70 rows=10 width=51) (actual rows=10 loops=1)
  Buffers: shared hit=3
  ->  Index Scan using log_kind_id on log  (cost=0.29..372.73 rows=300 width=51) (actual rows=10 loops=1)
        Index Cond: (kind = 'rare'::text)
```

| | Plan | Rows walked | Pages |
| --- | --- | --- | --- |
| Index on `id` only | walk the primary key, filter `kind` | 29,710 | 390 |
| Index on `(kind, id)` | walk the rare entries in order | 10 | 3 |

(This is the multi-column index rule of L08: equality columns first, then the sort column.)

## 15. How to read a slow plan: one method, applied

Sections 10 to 14 had the same shape. Here it is as a method that you can apply to a plan you have never seen:

```mermaid
flowchart TD
    A["1. Run EXPLAIN (ANALYZE, BUFFERS)<br/>on the slow query"] --> B["2. Which node has the most Buffers?<br/>(this is where the pages go)"]
    B --> C["3. Go to the leaves. At every node compare<br/>estimated rows with actual rows<br/>(multiply the actual by loops)"]
    C --> D["4. Find the FIRST node, from the leaves up,<br/>where they differ by a large factor"]
    D --> E{"5. What is the node?"}
    E -->|"scan with a condition on 2 columns"| F["dependencies between columns:<br/>create statistics"]
    E -->|"scan with a function in the condition"| G["index on the expression,<br/>or rewrite the condition"]
    E -->|"estimate far below the truth<br/>on recent data"| H["statistics are old:<br/>ANALYZE"]
    E -->|"join, estimate 1 per loop"| I["skew or an error below:<br/>look one level down"]
    F --> J["6. Fix it, run the same measurement again,<br/>compare Buffers"]
    G --> J
    H --> J
    I --> J
```

**How to read this diagram.** Steps 1 to 4 are the same for every slow query; step 5 is where the content of this lecture decides what to do. The thing to notice is step 4: the **first** wrong node from the *leaves*, not the biggest difference you see at the top. Everything above the first wrong node inherits its error (section 13), so the top of the plan always looks worst, and repairing the top does nothing.

Applied to the plan of section 12, one step at a time (`python demo_l10.py levels`):

| node | estimated rows | actual rows | loops | actual / estimate |
| --- | --- | --- | --- | --- |
| Aggregate | 1 | 1 | 1 | 1.0 |
| Nested Loop | 197 | 9,921 | 1 | 50.4 |
| Index Scan on `ev` | 197 | 9,921 | 1 | 50.4 |
| Index Scan on `dim` | 1 (per loop) | 9,921 (all loops) | 9,921 | 1.0 per loop |

1. `EXPLAIN (ANALYZE, BUFFERS)` was run: 29,906 pages in total.
2. The most pages: the `Index Scan on dim` (29,763). That is where the pages go, but its estimate (1 row per loop) and its actual (1 row per loop) agree: this node is *not* wrong, it is only **called too often**.
3. Look at the leaves. `Index Scan on ev`: the estimate is 197, the actual is 9,921. The nested loop above it inherits it: 197 against 9,921 (the same factor, 50.4).
4. The first wrong node from the leaves is the **scan of `ev`** (a factor of 50). Its condition is `ts >= '2026-01-08'` on a column with a histogram.
5. A condition on a single column, estimate far below the truth, the data is recent: the statistics are old.
6. `analyze ev`: the estimate becomes 9,921, every ratio becomes 1.0, the plan becomes a hash join, and the pages go from 29,906 to 1,476.

🔬 **Section Challenge — Which node is wrong?**

**Challenge 3 (Diagnose):** A plan has these nodes (estimated → actual rows, per all loops): `Hash Join` 5 → 4,000; `Seq Scan on orders` (filter on `status`) 50,000 → 50,000; `Hash` 2 → 2,000; `Seq Scan on customer` (filter `country = 'DE' and city = 'Berlin'`) 2 → 2,000. Which node do you fix first, and how? What would fixing only the Hash Join's estimate (say, by a setting on the join) do for the plan?

<details><summary>Answer</summary>

Start from the leaves. `Seq Scan on orders`: 50,000 against 50,000, correct. `Seq Scan on customer`: 2 against 2,000, a factor of 1,000. This is the first wrong node, and its condition is two columns that belong together (a city lies in one country): **dependencies between columns**, so `create statistics … (dependencies, mcv) on country, city from customer` and `analyze`. The `Hash` node inherits the error (2 against 2,000), and the `Hash Join` shows 5 against 4,000 (a factor of 800), an error that comes from below. A setting that changes only the join's estimate would leave the scan's estimate of 2 unchanged, and the planner would continue to choose the join method and the build side on the false assumption that `customer` returns 2 rows; the other joins above it would still inherit the wrong number.

</details>

## 16. Rewriting the query so that the planner has less to guess

Sometimes the fastest repair is to say the same thing in a way that does not need a guess. Each rewrite below was measured in pages (`python demo_l10.py rewrites`) on `ev` (20,000 rows, current statistics), `dim` (100,000 rows):

| rewrite | before | after | pages before | pages after |
| --- | --- | --- | --- | --- |
| **Sargable** (the column stands alone) | `where date_trunc('day', ts) = '2026-01-05'` | `where ts >= '2026-01-05' and ts < '2026-01-06'` | 228 | 23 |
| **Keyset instead of `OFFSET`** | `order by ts offset 15000 limit 10` | `where ts > (select ts from ev where id = 15000) order by ts limit 10` | 214 | 7 |
| **No `DISTINCT` on a unique column** | `select distinct e.id, e.ts from ev e join dim d …` (work_mem 64 kB) | the same without `distinct` | 2,685 | 2,397 |
| **CTE that is not a fence** | `with c as materialized (select * from ev) select * from c where id = 5` | `with c as not materialized (…)`, or the default | 228 | 3 |

**Sargable** (from "search argument able"): a condition of the form `column op constant` can use an index and the statistics of that column; once the column is inside a function or an expression it cannot (section 11). Move the function to the other side: instead of `date_trunc('day', ts) = d`, say `ts >= d and ts < d + 1 day`. 228 pages become 23: an index-only scan on the `ts` index instead of a read of the whole table.

**`OFFSET` is not a jump.** `offset 15000 limit 10` walks past 15,000 rows and throws them away: 214 pages for ten rows. The **keyset** form starts after the last key you saw (here the time stamp of row 15,000, found with one lookup) and reads 10 rows: 7 pages. *They are equivalent only if the sorting column has no ties*: if two events have the same `ts`, "after this value" skips or repeats rows, and you must sort by `(ts, id)` and compare the pair. State the condition when you use it.

**`DISTINCT` hides work.** If a column set is unique in the result anyway (here `e.id` is a primary key), `DISTINCT` adds a hash aggregate or a sort that finds nothing to remove. With `work_mem` of 64 kB it spilled (2,685 pages against 2,397); with the default memory, the difference is only in CPU. Leave it out when you can prove uniqueness, and **keep it when you cannot**: a join that multiplies rows is the usual reason for needing `DISTINCT`.

**CTEs as fences.** Since PostgreSQL 12 a `WITH` query that is used once is *inlined*, so the condition `id = 5` is pushed into it and the primary key index is used: 3 pages. A `MATERIALIZED` CTE is evaluated completely **first** (a *fence*, 228 pages), and the outer condition is applied to its result. Use `MATERIALIZED` on purpose (when the CTE is expensive and used twice), and know that it is a decision.

### `NOT IN` against `NOT EXISTS`

Now the rewrite that looks harmless and is not (L09, section 14.2). Find all `dim` rows that no event refers to (`python demo_l10.py notin`):

```sql
select count(*) from dim where id not in (select k from ev);                       -- A
select count(*) from dim d where not exists (select 1 from ev e where e.k = d.id); -- B
```

`ev.k` is declared `NOT NULL`, and the two queries return the same 80,000 rows and touch the same 1,561 pages (A as a *hashed subplan*, B as a hash anti join). Now one event is added with `k = NULL`:

```text
$ python demo_l10.py notin
after inserting one row with k = NULL:  NOT IN gives 0, NOT EXISTS gives 80000
```

One NULL, and A returns **0 rows**, B still returns 80,000. They were equal as long as the column could not be NULL, and they are different queries as soon as it can. This is why the optimiser *cannot* turn `NOT IN` into an anti join on its own, and why you may rewrite only when you can **prove** one of the following: `k` is `NOT NULL`, or you add `where k is not null` to the subquery (then A and B agree again, even with NULLs in `k`, if `dim.id` has no NULL). Sheet 4, exercise 10, asks for the full case analysis.

There is a second, quieter reason to prefer `NOT EXISTS`. A's hashed subplan needs the whole set of `k` values in memory. When it does not fit (here `work_mem` 64 kB; 200 outer rows only, to keep the run short), PostgreSQL switches to a subplan that **scans the result once for every outer row** and the pages explode:

| query (200 outer rows, `work_mem` 64 kB) | Plan | Pages |
| --- | --- | --- |
| `NOT IN` | `SubPlan` over `Materialize`, `loops=200` | 6,534 |
| `NOT EXISTS` | `Hash Right Anti Join`: the 200 outer rows in the hash table, `ev` scanned once | 232 |

## 17. Prepared statements: one plan for many values

An application sends the same query again and again with different values: `select count(*) from log where kind = $1`. A **prepared statement** parses it once and remembers a plan. There are two kinds of plan:

- A **custom plan** is made for the actual value, with all statistics used on it: it can pick the index for `'rare'` and the sequential scan for `'common'`. It costs planning time on every run.
- A **generic plan** is made once, without knowing the value (`$1`), using an average guess. It is reused with no planning.

PostgreSQL's rule (`plan_cache_mode = auto`): the first five runs use custom plans; from the sixth, if the generic plan's estimated cost is not higher than the **average** custom plan cost, it switches to the generic plan. Watch it in one session with a prepared statement run first with the *common* value (`python demo_l10.py prepared`):

| execution | parameter | scan | top cost | pages |
| --- | --- | --- | --- | --- |
| 1 | common | Seq Scan on log | 759.25..759.26 | 310 |
| 2 | common | Seq Scan on log | 759.25..759.26 | 310 |
| 3 | common | Seq Scan on log | 759.25..759.26 | 310 |
| 4 | common | Seq Scan on log | 759.25..759.26 | 310 |
| 5 | common | Seq Scan on log | 759.25..759.26 | 310 |
| 6 | common | Seq Scan on log | **722.50**..722.51 | 310 |
| 7 | common | Seq Scan on log | 722.50..722.51 | 310 |

From the sixth execution the cost changes from 759.25 to 722.50: that is the **generic plan** (it has `Filter: (kind = $1)`). For the common value the generic plan is as good as a custom one (both read the whole table). Now the same prepared statement with the **rare** value:

```text
$ python demo_l10.py prepared
execution 8, parameter 'rare':
Aggregate  (cost=722.50..722.51 rows=1 width=8) (actual rows=1 loops=1)
  Buffers: shared hit=310
  ->  Seq Scan on log  (cost=0.00..685.00 rows=15000 width=0) (actual rows=300 loops=1)
        Filter: (kind = $1)
        Rows Removed by Filter: 29700
```

The generic plan has no value to look at. It assumes the value is one of two with equal probability (`n_distinct = 2`): **15,000 rows** (the planner's estimate, the truth is 300), so it reads the whole table: 310 pages. A custom plan for `'rare'` uses the index and reads 7. We switch it off for this statement:

```text
$ python demo_l10.py prepared
with plan_cache_mode = force_custom_plan, parameter 'rare':
Aggregate  (cost=334.30..334.31 rows=1 width=8) (actual rows=1 loops=1)
  Buffers: shared hit=7
```

| | Plan | Estimated rows | Pages |
| --- | --- | --- | --- |
| Generic plan (executions 6 and later) | Seq Scan, `kind = $1` | 15,000 | 310 |
| `plan_cache_mode = force_custom_plan` | Bitmap scan on `(kind, id)` | 300 | 7 |

This is the skew problem of section 13 again, in disguise: **a plan made without the value cannot use the frequent-value list**. If one statement is sometimes cheap and sometimes slow depending on the parameter, and it comes from a driver that prepares statements, suspect the generic plan; `force_custom_plan` (per session or per role) is the repair, at the price of planning on each run.

## 18. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Slow right after a big load, fine later | statistics older than the data (nobody ran `ANALYZE`; autovacuum has not caught up) | estimated rows far below actual at the scan; `pg_stat_user_tables.last_analyze` is old | `ANALYZE table` after loads and in scripts that create tables |
| A two-column filter returns far more rows than estimated | the columns depend on each other | estimate = product of the single estimates; actual much higher | `CREATE STATISTICS … (dependencies, mcv)` and `ANALYZE` |
| Seq scan though there is an index on the column | a function or expression around the column | the `Filter:` line shows `lower(name)`, `date_trunc(…)`, `::date` … | index on the expression, or rewrite so the column stands alone |
| `ORDER BY … LIMIT` slow, a seemingly good index is used | the filter's rows are not where the planner thinks; the index walk discards many rows | `Rows Removed by Filter` large under a `Limit` | an index that has the filter column first and the sort column second |
| Fast for most parameter values, slow for one | skew, or a generic plan | one value dominates the frequent-value list; `Filter: (… = $1)` in the plan | put the value into the query; `force_custom_plan` |
| `NOT IN` returns nothing, or is very slow | NULL in the subquery; subplan does not fit in memory | `where col is null` on the subquery; `SubPlan` (not `hashed SubPlan`) in the plan | `NOT EXISTS` with the null case reasoned out |
| Deep pages (`OFFSET 100000`) are slow | the engine walks the skipped rows | the plan's actual rows at the scan is offset + limit | keyset pagination on a unique sort key |
| Estimates fine, plan still bad | the cost *prices* do not fit the hardware (`random_page_cost` 4.0 is for spinning disks) | compare plans with `SET random_page_cost = …` on a copy, never trust one run | adjust the setting for the whole system with evidence |

## 19. The lecture on one page

| Idea | In one line | Where |
| --- | --- | --- |
| Search | `n!` join orders; the table of best plans per **set** of tables needs `n·2^(n−1)` evaluations | section 3 |
| Greedy | cheap, but can pick a plan 17 times worse (222 against 13) | section 5 |
| Cost model | pages × price + rows × price; a scan can be recomputed to the last digit | section 6 |
| Statistics | `n_distinct`, frequent values, 100-bin histogram, correlation: uniform, independent, current | sections 7, 8 |
| Estimate by hand | equality: share or `(1 − listed) / (distinct − listed)`; range: histogram position − one value; AND: product | section 8 |
| Wrong because dependent | `CREATE STATISTICS` on the pair (8 → 153) | section 10 |
| Wrong because of a function | expression index (150 → 29 against 31) | section 11 |
| Wrong because old | `ANALYZE` (29,906 pages → 1,476) | section 12 |
| Wrong because of skew; errors multiply | the value is not known; one error under a join grows | section 13 |
| `ORDER BY … LIMIT` | an index on (filter, sort) (390 pages → 3) | section 14 |
| Reading a plan | the first node from the leaves where estimate and actual part | section 15 |
| Rewrites | sargable, keyset, no useless `DISTINCT`, `NOT EXISTS` with NULL reasoned, CTE fences | section 16 |
| Prepared statements | generic plan from the 6th run; `force_custom_plan` | section 17 |

## 20. Can you explain it?

1. Why can an optimiser not try all join orders? How many cells does the dynamic program fill for 12 tables, and what is the idea that makes the table valid?
2. Fill in the DP table for three relations A (1,000), B (100), C (10) with the two conditions of section 1, from memory.
3. Recompute the cost of a sequential scan over 455 pages and 30,000 rows with two conditions.
4. A column is not in the frequent list; the table has 30,000 rows and the column has 9,490 different values. What does the planner estimate for an equality, and what could be the true count?
5. Why does a two-column filter on `city` and `country` give an estimate 19 times too low, and what is the repair?
6. Why is `lower(name) = 'x'` estimated at 0.5% and not by the statistics of `name`?
7. In a plan, the top node is 800 times wrong and a scan at the bottom is 1,000 times wrong. Which one do you fix first, and why?
8. `x NOT IN (select y from t)` and `x NOT EXISTS …`: when are they the same, and when not?
9. A prepared statement is fast for 5 runs, then slow for one parameter value. What happened on the sixth run?

<details><summary>Hints</summary>

(1) `n!`; `n·2^(n−1) − n = 24,564`; the size of a join does not depend on the order. (2) 2,000 / 10,000 / 100 for pairs; the three-way best is 1,100. (3) `455 + 300 + 150 = 905`. (4) `(1 − 0.0285) / 9,390 × 30,000 = 3.1`; any number: the value may be rarer or more frequent than the average. (5) independence; extended statistics. (6) the planner has no summary of `lower(name)`; a built-in guess; (7) the scan at the bottom, the other inherits it. (8) the same if neither side can be NULL; different if either can; the subquery's NULL empties NOT IN. (9) the generic plan, made without the value.

</details>

**Next:** [L11](L11_Transactions_Serialisability_And_Locking.md). The queries are now fast, but a database is never used by one program at a time. What happens when two of them change the same row at once?

## Common misconceptions

A cost estimate is a planner quantity, not elapsed milliseconds. An estimated row count and a measured row count answer different questions.

## Key terms

Selectivity is the fraction of input rows expected to pass. A histogram summarizes value ranges. A join order specifies when relations are combined.

## Self-test

Predict the result before opening the answers.

1. A filter is expected to keep 2% of 5,000 rows. What estimate follows?
2. Why can multiplying two selectivities give a poor answer?
3. A nested loop expects one outer match and observes 5,000. Where should you inspect first?
4. Why can the same prepared statement need different plans for different parameters?
5. What experiment tests whether the statistics are stale?
6. How do you test whether a new index helps?

<details><summary>Worked answers</summary>

1. 100 rows.
2. The predicates may be correlated, so their conjunction is not the product of independent probabilities.
3. Inspect the earliest child filter where estimated rows diverge from actual rows.
4. Rare and common values can return very different numbers of rows.
5. Refresh statistics on representative data and compare the estimates and actual rows again.
6. Compare equivalent query results and observed plans with and without the index, including loops and buffer accesses.

</details>

## Reading

- DSC Ch 16 *Query Optimization* (read before Lab 6, Part B).
- PG Ch 14 *Performance Tips* and Ch 68 *How the Planner Uses Statistics* (keep them open while you do Part C of the lab).
- Practice material in this repository: [`08_SQL/14_Query_Optimization.md`](../../../../08_SQL/14_Query_Optimization.md) and [`08_SQL/49_SQL_Internals_Deep.md`](../../../../08_SQL/49_SQL_Internals_Deep.md) (more plans to read; not part of this lecture's derivations).

Chapter numbers and titles were checked on 2026-12-10 against the book's own slide page and the PostgreSQL 17 manual; the explanations in this lecture are this course's own, not the books'.
