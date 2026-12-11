> **Navigation**: [← B3-DB syllabus](../README.md) · Week 9 · Lab: [Lab 6](../labs/LAB6_Execution_And_Optimisation.md) · Exercises: [Sheet 4](../exercises/SHEET4_Execution_And_Optimisation.md) · Previous: [L08](L08_Indexes_B_Plus_Trees_And_Their_Use.md) · Next: [L10](L10_Query_Optimisation_Statistics_And_Plans.md)

# L09 — Query Execution: Operators, Sorting, Joins and Aggregation

| | |
| --- | --- |
| **Why this matters** | Convert a physical plan into a trace of reads, writes and returned rows. |
| **What you can do afterwards** | (1) turn a query into a tree of operators and say which operators can hand over their first row before they have seen all their input and which cannot; (2) run the iterator model by hand, one `next()` call at a time; (3) sort a table that is larger than memory, write out the runs after every pass, and compute the page transfers; (4) trace nested-loop, block-nested-loop, index-nested-loop, sort-merge and hash joins on two small tables, including duplicates on both sides, and compute the page transfers of each from a formula; (5) say what changes when the build side of a hash join does not fit in memory; (6) choose the join method for given table sizes and memory; (7) read an `EXPLAIN (ANALYZE, BUFFERS)` plan from the inside out and find the batches and temp blocks of a join or sort that has too little memory. |
| **You need** | L07 and L08 (pages, the buffer pool, indexes); B2-ADS [L06](../../../S02/CSE201_Data_Structures/lectures/L06_Sorting_I_Merge_Sort_And_The_Lower_Bound.md) (merge sort) and the lecture on hashing |
| **Reading** | DSC Ch 15 *Query Processing* |
| **Time and route** | Two sittings of about 100 minutes: Part 1 is sections 1–5, Part 2 is sections 6–14, Part 3 is sections 15–19. Sections 1–5 introduce operators and sorting. Sections 6–14 compare joins. Sections 15–21 read measured plans. Use Lab 6 to count pages. |
| **Verified on** | PostgreSQL 17.4, Python 3.13. Every number below is printed by [`../labs/lab6/demo_l09.py`](../labs/lab6/demo_l09.py) (the engine on two small tables is [`engine.py`](../labs/lab6/engine.py) and [`volcano.py`](../labs/lab6/volcano.py)); the command to repeat it is given in each section. The PostgreSQL plans need `python demo_l09.py pgload` once. |

## Before you start

[L07](L07_Storage_Pages_Rows_And_The_Buffer_Manager.md) introduces page transfers. [L08](L08_Indexes_B_Plus_Trees_And_Their_Use.md) explains index probes.

## The big picture

**The whole lecture in six sentences.** A database does not run your SQL text; it runs a tree of small programs called operators, and each operator asks the ones below it for one row at a time. Some operators can pass a row on at once (a filter), others must see all their input first (a sort); this decides whether `LIMIT 3` is cheap. Sorting a table that does not fit in memory is done in rounds of runs, and the number of rounds can be computed. A join can be done in five main ways, and each way has a cost in page transfers that can be written as a formula and checked by counting. The best way depends on how big the two tables are and how much memory there is. PostgreSQL does the same things, and its plan shows them to you.

```mermaid
flowchart LR
    A["Operator tree"] --> B["Rows flow upward"]
    B --> C["Memory fills"]
    C --> D["Pages and spills"]
```

**How to read this diagram.** Read the children before their parent. A streaming operator can return early. Sorting and spilling can add work before the parent receives a row.

---

# Part 1 — Operators, pipelines and sorting

## 1. The database does not run your SQL; it runs a tree

You write this:

```sql
select name from student where age > 20 limit 2;
```

Think about how *you* would answer it with a paper list of students. You would go down the list, look at each line, skip the ones where the age is 20 or less, write down the name of each other one, and stop as soon as you have two names. Four small jobs: **go down the list**, **keep only some lines**, **keep only one column**, **stop after two**.

A database does exactly this, with each little job written as its own small program. The jobs are called **operators**, and the way they are connected is a **tree**:

```mermaid
flowchart TD
    P["Project: keep column name"] --> L["Limit 2: stop after two rows"]
    L --> F["Filter: age > 20"]
    F --> S["Scan student: read the pages one by one"]
```

**How to read this diagram.** The bottom operator touches the table; every arrow points from an operator to the one it takes its rows from. Rows travel *upwards*: the scan produces rows, the filter keeps some of them, the limit counts them, the project cuts them down to one column, and the result goes to the client. The thing to notice: the tree is not the SQL text. The SQL says *what* you want; the tree says *in which steps* the machine will produce it. The same SQL can become different trees, and choosing between them is the job of the next lecture (L10). This lecture is about running a tree that is already chosen, and about what each operator costs.

**In short:** a query plan is a tree of operators; rows flow up from the tables to the client.

## 2. The currency: page transfers on a tiny machine

Before we can say what an operator costs we need one unit. L07 gave it to us: a table lives on **pages**, and moving a page between disk and memory is what costs. Memory holds only a few pages at a time. We call the places for them **frames**, and say the machine has `B` frames.

To count honestly, this lecture uses a tiny machine, written in Python ([`engine.py`](../labs/lab6/engine.py), about 130 lines). Its rules fit in a table:

| What happens | What it costs |
| --- | --- |
| `eng.read(file, i)`: bring page *i* of a file into memory | 1 page transfer, and one frame is taken until the page is released |
| `eng.write(file, page)`: put a page at the end of a file | 1 page transfer, and the frame is given back |
| Compare tuples, hash a key, sort the tuples *inside* the pages you hold | nothing (the CPU is not counted) |
| Hold more than `B` pages at the same time | not allowed: the machine stops with `OutOfMemory` |
| Hand a result tuple to the parent operator | nothing: it is passed on, not written |

The last row is a choice that keeps all formulas short: the **final result is not written to disk** unless a lecture says so. It is consumed by whoever called us.

We will use two small tables for every example. A page holds 2 rows, so the tables are short enough to see:

| Pages of `student` (R) | Pages of `reg` (S): student id and course |
| --- | --- |
| `student[0]` = 1 Ines, 2 Jonas | `reg[0]` = (2, C1), (1, C2) |
| `student[1]` = 3 Kira, 4 Lukas | `reg[1]` = (3, C1), (1, C1) |
| `student[2]` = 5 Mara, 6 Nils | `reg[2]` = (5, C2), (2, C2) |
| | `reg[3]` = (6, C1), (1, C3) |

`student` has 3 pages and 6 rows; `reg` has 4 pages and 8 rows. Write **N_R = 3** and **N_S = 4** for the page counts. We will say "R" for `student` and "S" for `reg`; later we join them: "which students are registered for which course?"

**In short:** cost = pages moved; memory = B frames; the result is handed over, not written.

## 3. The iterator model: ask for one row at a time

How does an operator get its rows from the operator below it? The obvious idea is: the scan reads the *whole table*, hands the complete list to the filter, which hands a complete list to the limit. This is simple, and it is wrong for two reasons: the lists may not fit in memory, and the limit throws away almost everything the scan worked for.

The idea that databases use instead is that every operator offers three calls and nothing else: `open()` (get ready), `next()` (give me **one** row, or tell me there are no more) and `close()` (clean up). An operator that needs a row calls `next()` on its child. This is called the **iterator model**, or the **Volcano model** after a research system that made it famous. Here is the query of section 1 on our `student` table, call by call (`python demo_l09.py iterator`):

| call | asked | pages read in this call | rows Scan handed up | rows Filter handed up | answer |
| --- | --- | --- | --- | --- | --- |
| 1 | `next()` on Project | 1 | 1 | 1 | ('Ines',) |
| 2 | `next()` on Project | 1 | 2 | 1 | ('Kira',) |
| 3 | `next()` on Project | 0 | 0 | 0 | None (done) |

Follow the three calls with your finger.

**Call 1.** Project asks Limit, Limit asks Filter, Filter asks Scan. The scan has read nothing yet, so it reads page 0 (one page read) and hands up Ines (22). The filter checks `age > 20`: yes. The answer travels up: Limit counts "1 row", Project cuts it to the name.

**Call 2.** Filter asks Scan again. Scan hands up Jonas (19), the filter says no and asks *again*; scan has used up page 0, reads page 1, hands up Kira (24); yes. That is why the second call shows 1 page read and 2 rows from the scan, but only 1 row from the filter.

**Call 3.** Limit has already given 2 rows. It answers "no more" **without asking Filter at all**. The scan never reads page 2.

```text
$ python demo_l09.py iterator
total: 2 page reads; Scan produced 3 of 6 rows
```

The query touched 2 of the 3 pages. Rows were produced *when somebody asked*, not before.

**The name.** Operators that work like this form a **pipeline**: a row travels all the way up before the next row starts. Nothing is stored between operators, so a pipeline needs almost no memory (here: one frame, for the scan's current page).

**An everyday picture, and where it stops being true.** A pipeline is like a kitchen where one cook washes, the next cuts, the next cooks, and each dish moves on at once; nobody waits for all the potatoes to be washed. It stops being true for operators that cannot pass anything on before they have seen everything. That is the next section.

**What people mix up.** "Each step of the plan finishes before the next one starts." For the operators in this section it is the other way round: they all run at the same time, a row at a time.

**In short:** `open`, `next`, `close`; every operator asks its child for one row; rows are produced on demand.

## 4. Pipelining and blocking: why `LIMIT 3` is cheap here and expensive there

Here is a question to guess before you read the answer. A table `t` has 1,000 rows on 100 pages. Two queries ask for 3 rows:

- **A**: `select * from t where col1 < 500 limit 3`
- **B**: `select * from t order by col1 limit 3`

Both say `limit 3`. Do they read about the same number of pages?

Most people say yes: "I only want 3 rows". Let us count (`python demo_l09.py pipeline`):

| plan | pages read | tuples produced per operator (top first) |
| --- | --- | --- |
| A: Limit 3 over Filter over Scan | 2 | Limit 3 -> 3 tuples; Filter col1 < 500 -> 3 tuples; Scan t -> 13 tuples |
| B: Limit 3 over Sort over Scan | 100 | Limit 3 -> 3 tuples; Sort by column 1 -> 3 tuples; Scan t -> 1000 tuples |

Plan A reads **2 pages** (13 tuples were looked at to find 3 good ones). Plan B reads **all 100 pages** and looks at all 1,000 tuples, to hand over 3.

Why? Think of the sort: "the smallest row" can be any row of the table, including the last one. The sort can give you its first row only after it has *seen every row*. We call an operator with this property a **blocking operator** (or: a **pipeline breaker**). The scan, filter, project and limit are **pipelining** operators: they can give a row on as soon as they have one.

| Operator | First output row after … | Memory it needs |
| --- | --- | --- |
| Scan, Filter, Project, Limit | one input row (or a few) | one page |
| Sort | **all** input rows | all of them, or an external sort (section 5) |
| Hash join, build side | the **whole build side** is in the hash table; then each probe row can go on | the build side |
| Hash join, probe side; merge join; index nested loop | one probe row | small |
| Aggregation with `GROUP BY` | all input (a group may get one more row at the very end) | one entry per group |

```mermaid
flowchart LR
    subgraph A["Plan A: pipeline"]
        a1["Scan"] -->|"row"| a2["Filter"] -->|"row"| a3["Limit 3"]
    end
    subgraph B["Plan B: a blocking operator in the middle"]
        b1["Scan"] -->|"all 1000 rows"| b2["Sort"] -->|"first row, only now"| b3["Limit 3"]
    end
```

**How to read this diagram.** Each arrow carries rows, left to right. In plan A a row crosses all arrows before the next one starts, so as soon as the limit has 3 it can stop everything: the limit requests no further rows from the scan. In plan B the arrow between scan and sort has to carry *all* rows before the sort can send anything on, so by the time the limit has its 3 rows, all the work is done. The thing to notice is that the limit is the same in both plans; it is the **operator below it** that decides whether it helps.

**In real life.** "Show me the 20 newest orders" is cheap only if the database can get the orders *in order* without sorting, for example by walking an index on the date backwards (L08). If there is no such index, the query reads and sorts every order, and `LIMIT 20` saves nothing. L10 shows a real case of it in PostgreSQL.

🔬 **Section Challenge — Pipelines**

**Challenge 1 (Decide):** A plan is `Project → Filter(age > 20) → Sort(name) → Scan(student)`. Is the filter pipelined? Does moving the filter *below* the sort (`Sort → Filter → Scan`) change the number of pages read? Does it change the work the sort does?

<details><summary>Answer</summary>

The filter is a pipelining operator in both places. The scan reads all pages either way, so the page reads do not change. The sort, however, now receives only the rows with `age > 20`. In the first plan the sort sorts all 6 students and the filter throws some away afterwards; in the second the sort has fewer rows, so it needs fewer comparisons and less memory, and on a big table it may fit in memory when before it needed a spill to disk. Rule of thumb: **filter before you sort.** (An optimiser does this move for you; L10 explains why it is allowed.)

</details>

**In short:** a pipelining operator can pass a row on at once; a blocking operator needs all its input first; `LIMIT` is only cheap when nothing blocking sits below it.

## 5. Sorting a table that does not fit in memory

Now the first blocking operator, the sort, because joins, `GROUP BY` and `ORDER BY` all want it. In B2-ADS you sorted arrays that lived in memory. Here the table has 6 pages and memory has only **B = 3 frames**. You cannot hold the table, so you cannot just call `sort()`.

**What you can do with 3 frames.** Read 3 pages, sort the 6 tuples inside them (free: they are in memory), write the 3 pages back. That gives a **sorted run**: a part of the data that is sorted by itself. Do it for the next 3 pages: a second run. Now there are two sorted runs and no way to sort them together in memory. But merging two sorted lists needs very little: look at the first element of each list, take the smaller. For that you need only **one page of each run** and one place for the output. Here is the demo with 12 tuples on 6 pages of 2 (`python demo_l09.py sort`):

| step | what is on disk |
| --- | --- |
| input, in page order | `[7 3] [9 1] [12 5] [8 2] [11 4] [10 6]` |
| after pass 0 (sort 3 pages at a time) | run 1 = `1 3 5 7 9 12`; run 2 = `2 4 6 8 10 11` |
| after pass 1 (merge 2 runs) | one run = `1 2 3 4 5 6 7 8 9 10 11 12` |

Pass 0 read all 6 pages and wrote all 6 pages: 12 transfers. Pass 1 read all 6 and wrote all 6: another 12. Total 24.

```text
$ python demo_l09.py sort
passes = 2, reads = 12, writes = 12, total = 24; formula 2 * N * passes = 2 * 6 * 2 = 24
```

**Where the formula comes from.** In every pass, every page is read once and written once, so a pass costs `2N` transfers (N = number of pages). The cost is then `2N × (number of passes)`. How many passes?

- **Pass 0** makes `ceil(N / B)` runs, because each run is `B` pages. (With N = 6 and B = 3: 2 runs.)
- **Each merge pass** can merge `B − 1` runs into one, because it needs one frame per run being merged and one for the output. So the number of runs is divided by `B − 1` (rounded up) in each pass.
- We stop when one run is left.

So `passes = 1 + ceil(log_{B−1}(ceil(N / B)))` and `cost = 2 N × passes`. If the table fits in memory (`N ≤ B`) there is one run and one pass: you read it, sort it, write it: `2N`.

| N pages | B frames | runs after pass 0 | passes | formula 2N·passes | counted |
| --- | --- | --- | --- | --- | --- |
| 100 | 101 | 1 | 1 | 200 | 200 |
| 100 | 20 | 5 | 2 | 400 | 400 |
| 100 | 11 | 10 | 2 | 400 | 400 |
| 100 | 5 | 20 | 4 | 800 | 800 |
| 100 | 3 | 34 | 7 | 1,400 | 1,400 |
| 1,000 | 11 | 91 | 3 | 6,000 | 6,000 |
| 1,000 | 32 | 32 | 3 | 6,000 | 6,000 |
| 1,000 | 101 | 10 | 2 | 4,000 | 4,000 |

(`python demo_l09.py sortcost` prints the same table with more columns; the "counted" column is the number of reads and writes the engine made while really sorting random data.)

Look at three rows. Going from B = 101 to B = 20 for 100 pages doubles the cost; going to B = 3 multiplies it by 7. **Memory buys fewer passes**, and each pass costs a full read and write of the data. And look at the last two rows: B = 32 and B = 11 give the same cost for 1,000 pages, because both need 3 passes. The number of passes is a staircase, not a slope.

**The last pass need not write.** When the sorted result is consumed by a parent operator (a merge join, say) the final pass can hand over the tuples instead of writing them. That saves `N` transfers: `2N × passes − N`. The lab's `external_sort` writes its result to a file, so there you count `2N × passes`.

**In short:** an external sort is runs plus merge passes; cost `2N × passes`, passes = `1 + ceil(log_{B−1}(ceil(N/B)))`; one more frame is not worth much, until it saves a whole pass.

---

# Part 2 — Joins

## 6. What a join has to do, and what "cost" means

Say we want to know **which student takes which course**. The two tables of section 2 hold the answer, but in two places: `student` has the names, `reg` has the student ids. A join pairs every `student` row with every `reg` row that has the same id. Result (8 rows, one for each registration): Ines with C2, C1, C3; Jonas with C1, C2; Kira with C1; Mara with C2; Nils with C1. Lukas has no registration, so he does not appear.

The easy way to write that down is the double loop

```text
for each student s:
    for each registration r:
        if s.id == r.student_id: output (s, r)
```

and the whole lecture is about doing this loop in fewer page transfers. We will meet five ways. Every one has the same plan: **a table of steps** (which page is read, what is in memory, what comes out), then a **formula**, then the formula checked against the transfers the engine counted. The two names to keep apart:

- **R** is the **outer** (or **build**) table: the one we go through in the outer loop, here `student` (3 pages).
- **S** is the **inner** (or **probe**) table: the one we search for each R row, here `reg` (4 pages).

## 7. Nested loop: the double loop, read from disk

**The idea.** Do exactly the loop above, with one frame for the current page of R and one for the current page of S. For *each row* of R, read S from its first page to its last. Here are the first 14 of the 27 page reads (`python demo_l09.py nlj`):

| step | read | in memory afterwards | pairs found |
| --- | --- | --- | --- |
| 1 | `student[0]` | R page 0 (Ines, Jonas) | |
| 2 | `reg[0]` | + S page 0 (2 C1, 1 C2); the first R row, **Ines**, is compared with both | Ines–C2 |
| 3 | `reg[1]` | S page 1 replaces page 0 | Ines–C1 |
| 4 | `reg[2]` | S page 2 | |
| 5 | `reg[3]` | S page 3 | Ines–C3 |
| 6–9 | `reg[0]` … `reg[3]` again | the second R row, **Jonas**, goes through all of S | Jonas–C1 (step 6), Jonas–C2 (step 8) |
| 10 | `student[1]` | R page 1 (Kira, Lukas) | |
| 11–14 | `reg[0]` … `reg[3]` | Kira goes through S | Kira–C1 (step 12) |

**The formula.** R is read once: `N_R` page reads. For each of its `t_R` tuples, S is read completely: `t_R × N_S`. So

```text
cost = N_R + t_R × N_S = 3 + 6 × 4 = 27
```

```text
$ python demo_l09.py nlj
output rows: 8; reads = 27; formula N_R + t_R * N_S = 3 + 6 * 4 = 27
```

27 reads for tables of 3 and 4 pages: nearly an order of magnitude more than the 7 pages that hold the data. For tables of 50 and 200 pages with 10 rows per page, this method costs `50 + 500 × 200 = 100,050` (Sheet 4, exercise 2).

**Why is it so bad?** It re-reads S once *per row*, though a page of R holds many rows that could use the same pass over S. That is the idea of the next section.

## 8. Block nested loop: let every pass over S serve many rows

**The idea.** Use the memory we have. Keep not one page of R but a **block** of `B − 1` pages in memory (one frame stays for the page of S being read). Then go through S **once for the whole block**. Every S row is compared with every R row of the block (fast: they are in memory, and a hash table makes it quicker still).

With B = 3 the block is 2 pages (`python demo_l09.py bnl`):

| B | block of R | reads in order |
| --- | --- | --- |
| 3 | 2 pages | `student[0]`, `student[1]`, `reg[0]`, `reg[1]`, `reg[2]`, `reg[3]`, then `student[2]`, `reg[0]`, `reg[1]`, `reg[2]`, `reg[3]` |
| 4 | 3 pages | `student[0]`, `student[1]`, `student[2]`, `reg[0]`, `reg[1]`, `reg[2]`, `reg[3]` |

**The formula.** R is read once (`N_R`). S is read once per block, and there are `ceil(N_R / (B − 1))` blocks:

```text
cost = N_R + ceil(N_R / (B − 1)) × N_S
B = 3:  3 + ceil(3/2) × 4 = 3 + 2 × 4 = 11
B = 4:  3 + ceil(3/3) × 4 = 3 + 1 × 4 = 7
```

```text
$ python demo_l09.py bnl
  reads = 11; formula N_R + ceil(N_R / (B-1)) * N_S = 3 + 2 * 4 = 11; output rows 8
  reads = 7; formula N_R + ceil(N_R / (B-1)) * N_S = 3 + 1 * 4 = 7; output rows 8
```

With B = 4, the whole of R fits, and the cost is `N_R + N_S = 7`, the minimum possible: each page is read once. That is the best any join can do.

**Which table should be the outer one?** The formula says `N_R + ceil(N_R/(B−1)) × N_S`. Try swapping with the book-keeping numbers of exercise 2 (R = 50 pages, S = 200 pages, B = 12): R outer costs `50 + 5 × 200 = 1,050`; S outer costs `200 + 19 × 50 = 1,150`. Put the **smaller table outside**: the number of blocks is smaller, so S is read fewer times.

**In short:** nested loop reads S once per R *row*; block nested loop once per R *block*; memory turns directly into fewer passes.

## 9. Index nested loop: look up instead of scan

**The idea.** If S has an index on the join column (L08), then for each R row we do not need to read all of S. We ask the index: "which pages hold id 1?" and read only those. This is the **index nested loop join**.

Our `reg` table gets an index. With 2 entries per page it is a small tree of 3 levels: a root page, two inner pages, four leaf pages (`python demo_l09.py inlj`). Following the lookups for the six students:

| student id | name | pages read by the lookup | what it reads | matches |
| --- | --- | --- | --- | --- |
| 1 | Ines | 7 | root, inner page, 2 leaf pages (the entries of id 1 continue on the second leaf), 3 heap pages | 3 |
| 2 | Jonas | 6 | root, inner, 2 leaf pages, 2 heap pages | 2 |
| 3 | Kira | 5 | root, inner, 2 leaf pages, 1 heap page | 1 |
| 4 | Lukas | 4 | root, inner, 2 leaf pages (no entry), no heap page | 0 |
| 5 | Mara | 5 | root, inner, 2 leaf pages, 1 heap page | 1 |
| 6 | Nils | 4 | root, inner, 1 leaf page, 1 heap page | 1 |

**The formula.** R is read once; every R row costs one lookup: `height` pages for the descent, perhaps another leaf page, plus one page for each page of S that holds a match:

```text
cost = N_R + Σ over the R rows of (pages of the lookup) = 3 + (7 + 6 + 5 + 4 + 5 + 4) = 3 + 31 = 34
```

34 is *more* than the 11 of the block nested loop. An index is not always the faster way: with only 4 pages in S there is nothing to save, and the index itself costs page reads. The index wins when S is big and few R rows are looked up; it loses when R is big (every row pays the descent) or when many rows match (every match pays a heap page). With the 40-page R and 120-page S of section 13, the index join costs 2,992 transfers, while a block nested loop with 21 frames costs 280. L08's section "Why the planner ignores an index" is the same effect.

**In short:** index nested loop costs `N_R + (descent + matches) per R row`; it is the best method when few rows of a big S are needed, and a bad one when many are.

## 10. Sort-merge join: sort both, then walk down them together

**The idea.** If both tables are **sorted on the join column**, matching rows are next to each other, and one pass through both is enough, like zipping two sorted lists. If they are not sorted, sort them first (section 5).

The tricky part is **duplicates**: what if the same id appears several times on *both* sides? Then every row of the left group has to be paired with every row of the right group. To see this, we use a different pair of small sorted tables, A and B, joined on the first column (`python demo_l09.py smj`):

| A | B |
| --- | --- |
| `A[0]` = (1, a1) (2, a2) | `B[0]` = (2, b1) (2, b2) |
| `A[1]` = (2, a3) (2, a4) | `B[1]` = (3, b3) (3, b4) |
| `A[2]` = (3, a5) (5, a6) | `B[2]` = (4, b5) (5, b6) |

The key 2 has 3 rows on the left (a2, a3, a4) and 2 on the right (b1, b2): 6 pairs. We use two frames, one page of each table, and a pointer into each. The rule: for each A tuple, find the first B tuple with the same key and read forward while the key stays the same; for the **next** A tuple with the same key, go **back** to the start of the B group.

| read # | page read | what happens | pairs found |
| --- | --- | --- | --- |
| 1 | `A[0]` | first A tuple (1, a1) | |
| 2 | `B[0]` | B starts with key 2, which is bigger than 1: a1 has no partner. Next A tuple (2, a2): the B group of key 2 is b1, b2 | a2–b1, a2–b2 |
| 3 | `B[1]` | to know that the group is over we must look at the next B tuple: key 3 | |
| 4 | `A[1]` | next A tuple (2, a3): same key as before, so go **back** to the start of the B group, which is on a page we no longer hold | |
| 5 | `B[0]` | | a3–b1, a3–b2 |
| 6 | `B[1]` | again, to see that the group ends | |
| 7 | `B[0]` | next A tuple (2, a4): back again | a4–b1, a4–b2 |
| 8 | `B[1]` | | |
| 9 | `A[2]` | next A tuple (3, a5): the B pointer moves on to the group of key 3 (page `B[1]` is already in memory) | a5–b3, a5–b4 |
| 10 | `B[2]` | the group ends at key 4; next A tuple (5, a6): skips key 4 and finds b6 | a6–b6 |

The real trace is `A[0], B[0], B[1], A[1], B[0], B[1], B[0], B[1], A[2], B[2]`:

```text
$ python demo_l09.py smj
reads = 10; N_A + N_B = 6; extra reads = 4 (the group of key 2 in A has 3 tuples, each rewinds B)
```

**The formula.** Without duplicates the merge reads each page once: `N_R + N_S`. Sorting the inputs first adds the sort costs:

```text
cost = sort(R) + sort(S) + N_R + N_S      (+ re-reads for duplicates)
```

where `sort(N) = 2N × passes` from section 5 (when the sorted file is written to disk and read again). In the example above the two tables are already sorted, so `cost = 6 + 4 extra`. The extra reads come from duplicates in A: each repeated key makes the merge go back by up to the size of the other table's group.

**What people mix up.** "A merge join of two tables is `O(n + m)`." That is true only without duplicates on both sides. If every key appears `a` times in R and `b` times in S, the output has `a × b` rows per key, and no algorithm can write them faster than that.

**When is it good?** When the inputs come already sorted (from an index scan, or because a parent operator wants them sorted anyway, like `ORDER BY` or a second merge join on the same column), the sort cost is free and the merge is the cheapest of all joins: `N_R + N_S`.

## 11. Hash join: put one side into a table, look up the other

**The idea.** Joining is searching: "which `reg` rows have id 3?" A hash table answers such questions without scanning. So read R (the **build side**) into a hash table in memory, keyed by the join column. Then read S (the **probe side**) page by page, and for each S row look up the key in the table. Each page of R and each page of S is read exactly once. Here is the hash table of `student`, with the demo's simple hash function "key mod 3" (`python demo_l09.py hash`):

| bucket | build tuples (student) |
| --- | --- |
| 0 | Kira (3), Nils (6) |
| 1 | Ines (1), Lukas (4) |
| 2 | Jonas (2), Mara (5) |

Then every `reg` row is looked up:

| reg row | bucket | the bucket holds | match |
| --- | --- | --- | --- |
| (2, C1) | 2 | Jonas, Mara | Jonas |
| (1, C2) | 1 | Ines, Lukas | Ines |
| (3, C1) | 0 | Kira, Nils | Kira |
| (1, C1) | 1 | Ines, Lukas | Ines |
| (5, C2) | 2 | Jonas, Mara | Mara |
| (2, C2) | 2 | Jonas, Mara | Jonas |
| (6, C1) | 0 | Kira, Nils | Nils |
| (1, C3) | 1 | Ines, Lukas | Ines |

Only the people in the **same bucket** are compared with the key; "Mara" is never looked at for id 1. The transfers are `student[0], student[1], student[2], reg[0], reg[1], reg[2], reg[3]`: 7.

```text
$ python demo_l09.py hash
reads = 7 = N_R + N_S = 3 + 4; output rows 8
```

**The formula.** `cost = N_R + N_S`: the minimum, like the block nested loop with a block that holds all of R. The difference shows when R is *bigger* than memory, which is the next section.

**Which side is the build side?** The one that must fit in memory, so the **smaller** one. If R has 30 pages and S has 300, building on R needs 30 frames (cost 330); building on S needs 300 frames, which do not exist, so S must be split up first (the next section: about 990). Exercise 3 on Sheet 4 asks you to compute this.

**In short:** hash join: build a table from the smaller input, probe with the other; each page once; it needs the build side in memory.

## 12. When the build side does not fit: grace hash join and hybrid hash join

R has 9 pages and memory has only 4 frames. The hash table of R does not fit. What now?

**The idea.** Split the problem into smaller problems that *do* fit. Choose a hash function `h` and split **both** tables into `k` parts by `h(key) mod k`: rows with the same key get the same hash, so they land in the **same part number in both tables**. Then a row in part 3 of R can only ever match a row in part 3 of S. So we can join part 3 of R with part 3 of S, part 4 with part 4, and so on, each pair small enough to join in memory by the method of section 11. This is the **grace hash join**, the basis of the way real systems spill a hash join to disk.

Phase 1 uses `k = B − 1` output pages (one for each part) and one input page. For each page of R and then of S we write the rows to the page of their part; when that page is full it is written to disk. Phase 2 reads the part pairs one by one. With B = 6, so 5 parts, our demo tables R (9 pages) and S (12 pages) split like this (`python demo_l09.py grace`):

| part | keys of R | R pages | keys of S | S pages |
| --- | --- | --- | --- | --- |
| 0 | 6, 14, 14, 14, 16, 16, 17 | 4 | 1, 3, 14, 14, 17 | 3 |
| 1 | 18, 20, 24, 25 | 2 | 0, 12, 20, 20, 20, 22, 25, 25, 26 | 5 |
| 2 | (none) | 0 | 2, 4, 9 | 2 |
| 3 | 5, 19, 27, 27, 27, 29 | 3 | 5, 5, 19, 19, 19, 23 | 3 |
| 4 | 15 | 1 | 28 | 1 |

Count it:

| phase | what | transfers |
| --- | --- | --- |
| 1 | read R (9 pages) and S (12 pages) | 21 |
| 1 | write all parts: R `4+2+0+3+1 = 10`, S `3+5+2+3+1 = 14` | 24 |
| 2 | read each pair that has both sides: parts 0, 1, 3, 4: `(4+3) + (2+5) + (3+3) + (1+1)` | 22 |
| | part 2 has no R rows, so S's part 2 is not read again | |
| | **total** | **67** |

```text
$ python demo_l09.py grace
total 21 + 24 + 22 = 67; counted: 43 reads + 24 writes = 67
```

**The formula.** Every page is read (`N_R + N_S`), written once as part of a partition, and read again: **about `3 × (N_R + N_S)`**. For the numbers above that is `3 × 21 = 63`; the real number is a little higher (67) because the last page of each part is only partly filled, and a page is a whole transfer. At most `(B − 1)` extra pages per table and per direction, so the exact bound is `3 (N_R + N_S) + 4 (B − 1)`.

**When does one round of splitting suffice?** Each part of R must fit in `B − 1` frames. R is split into `B − 1` parts, so a part has about `N_R / (B − 1)` pages: we need `N_R / (B − 1) ≤ B − 1`, roughly **`N_R ≤ (B − 1)²`**. With 100 frames you can join a build side of nearly 10,000 pages (80 MB) with one round of splitting.

**If a part is still too big**, split *that pair* again, with a **different hash function** (the demo has `level 1`; the hash of level 0 would put all of them into the same part again). Run `python demo_l09.py grace` with B = 4: R has 9 pages, but it gives 3 parts of 4, 3 and 2 pages, and the part with 4 pages is above B − 1 = 3, so it is split again: a second round of writes and reads; 95 transfers.

**The case no hash function can save.** If many rows have the **same key** (one popular customer; all rows `NULL`; all rows 7), they all land in the same part at every level, however you hash. Then you need a method that does not depend on splitting. The reference solution of Lab 6 uses a block nested loop for such a part: slow, but always correct. Real systems do the same or stop and spill with an error. This is skew, and L10 shows how it spoils estimates, too.

**Hybrid hash join.** Grace writes *everything*, even rows of R that would have fitted. The improvement: keep **one part of R in memory** as a hash table from the start, and spill only the rest. When S is read, a row that belongs to the resident part is joined at once and **never written**. With enough memory this saves most of the writes (`python demo_l09.py hybrid`):

| B | N_R | N_S | ideal grace 3(N_R+N_S) | grace counted | hybrid counted |
| --- | --- | --- | --- | --- | --- |
| 8 | 40 | 120 | 480 | 490 | 490 |
| 12 | 40 | 120 | 480 | 500 | 434 |
| 16 | 40 | 120 | 480 | 512 | 388 |
| 20 | 40 | 120 | 480 | 516 | 354 |
| 30 | 40 | 120 | 480 | 530 | 270 |

At B = 8 and below, the hybrid has no room to keep anything and does what grace does. At B = 30 it keeps most of R and the cost approaches `N_R + N_S = 160` (it reaches it at B = 41, where R fits). (A real system chooses the resident share so that it fits with room to spare, since hashing is never perfectly even; the demo uses 90%.)

**In short:** split both tables by the same hash, join the pairs; cost about `3 (N_R + N_S)`; if a part is still too big, split it again with another hash; a single key cannot be split.

## 13. Which join when? All formulas against all counts

Now we put the pieces together. R has 40 pages (400 rows, unique ids), S has 120 pages (1,200 rows that point to R), 10 rows per page, and we run every join with several memory sizes, counting page transfers. (`python demo_l09.py costs`; the tuple nested loop is shown only for B = 3, since it does not use extra memory.)

| B | tuple NLJ | block NLJ | index NLJ | sort-merge | grace hash | hybrid hash |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | 48,040 | 2,440 | 2,992 | 2,240 | 1,818 | 1,818 |
| 5 | | 1,240 | 2,992 | 1,360 | 832 | 832 |
| 11 | | 520 | 2,992 | 1,040 | 504 | **448** |
| 21 | | **280** | 2,992 | 800 | 516 | 346 |
| 41 | | **160** | 2,992 | 720 | **160** | **160** |
| 61 | | **160** | 2,992 | 720 | **160** | **160** |

How well do the formulas predict these counts? The ones that are exact:

| B | tuple NLJ `N_R + t_R N_S` | block NLJ `N_R + ceil(N_R/(B-1)) N_S` | sort-merge `sort(R) + sort(S) + N_R + N_S` | hash, in memory `N_R + N_S` |
| --- | --- | --- | --- | --- |
| 3 | 48,040 | 2,440 | 2,240 | needs partitioning |
| 5 | | 1,240 | 1,360 | needs partitioning |
| 11 | | 520 | 1,040 | needs partitioning |
| 21 | | 280 | 800 | needs partitioning |
| 41 | | 160 | 720 | 160 |
| 61 | | 160 | 720 | 160 |

Compare the two tables: every tuple NLJ, block NLJ, sort-merge and in-memory hash number is **equal** to the count. (For the sort-merge join, R has unique keys, so there are no re-reads.) Grace and hybrid differ from `3 × 160 = 480` by recursion at small B (B = 3 and 5) and by the partly filled pages.

**Reading the table.**

| Observation | Why |
| --- | --- |
| The tuple nested loop is 20 to 25 times worse than anything else | it reads S once per R **row** |
| The index nested loop is flat at 2,992 | it uses no extra memory and pays `h + matches` for each of 400 R rows |
| The block nested loop **wins at B = 21** (280), better than the hash joins | R is 40 pages and the block holds 20: only 2 passes over S: `40 + 2 × 120`. The hash join must write and read everything again |
| Sort-merge never wins here | both tables are unsorted, so the cost of sorting is paid and the merge does not repay it |
| From B = 41 on, three methods tie at 160 | R fits in memory; every page is read once: nothing can be cheaper |
| Between B = 5 and B = 11 the hash joins win | R is too large for a block nested loop to be cheap, small enough for one round of splitting |

The rule of thumb that comes out of the table:

| Situation | Method | Why |
| --- | --- | --- |
| One side fits in memory (`N_R ≤ B − 1`) | hash join, or block nested loop: same cost | each page once |
| Both sides large, no useful order or index | hash join (grace or hybrid) | `3 (N_R + N_S)` regardless of memory, from `B > √N_R` |
| Both inputs already sorted, or the parent wants sorted output | sort-merge | no sorting cost, and its output is sorted |
| A few R rows, a big S with an index on the join column | index nested loop | `N_R + few lookups` |
| The condition is not an equality (`a.x < b.y`) | (block) nested loop | hashing and merging need equality |
| Memory is very small | sort-merge or block nested loop, whichever the formulas say | check the numbers |

🔬 **Section Challenge — Choosing a join**

**Challenge 2 (Compute):** `orders` has 2,000 pages, `customer` has 100 pages. B = 51 frames. There is no index and no sorted order. Give the cost of (a) block nested loop with `customer` as the outer table, (b) block nested loop with `orders` as the outer table, (c) a hash join with `customer` as the build side. Which do you pick?

<details><summary>Answer</summary>

(a) `100 + ceil(100 / 50) × 2000 = 100 + 2 × 2000 = 4,100`. (b) `2000 + ceil(2000 / 50) × 100 = 2000 + 40 × 100 = 6,000`. (c) `customer` has 100 pages, which is more than `B − 1 = 50`, so the build side does not fit and the hash join must split both tables: about `3 × (100 + 2000) = 6,300`. Surprise: the **block nested loop with the small table outside wins** (4,100), because with 50 frames just two passes over `orders` are enough. With twice the memory (B = 101) the whole of `customer` fits and both the hash join and the block nested loop cost only `100 + 2000 = 2,100`. The lesson of section 13: the winner depends on the memory, and "hash join is always best" is true only when the build side fits.

</details>

## 14. Semi, anti and outer joins, and aggregation

### 14.1 Four ways to ask "match": inner, left outer, semi, anti

The joins so far, **inner joins**, give a pair for every match. SQL has questions that are about the *absence* of a match, or ask for a row *once*. Take four students on the left (ids 1, 2, 4, 7) and `reg` on the right (`python demo_l09.py variants`). Id 4 (Lukas) has no registration, and id 7 is not in `student` at all:

| SQL | join kind | rows | what it returns |
| --- | --- | --- | --- |
| `from L join reg on …` | inner | 5 | (1, Ines) three times and (2, Jonas) twice: one row per match |
| `from L left join reg on …` | left outer | 7 | the same 5, plus (4, Lukas, NULL, NULL) and (7, Zoe, NULL, NULL): a left row with no match is kept, with NULL for the right columns |
| `where exists (select 1 from reg …)` or `where id in (select …)` | **semi join** | 2 | (1, Ines) and (2, Jonas), **once each**, however many matches they have |
| `where not exists (select 1 from reg …)` | **anti join** | 2 | (4, Lukas) and (7, Zoe): the left rows **without** a match |

All four are done by the same hash join with a different output rule: **inner** emits one pair per match; **left outer** emits the row with NULLs when the bucket holds no match; **semi** emits the left row at the first match and stops looking; **anti** emits it when the bucket holds nothing. Semi and anti joins never multiply rows, which is why `EXISTS` is often a safer way to say "has a related row" than a join followed by `DISTINCT`.

### 14.2 `NOT IN` is not an anti join when NULL is around

Here is a trap that has cost real systems real money. `NOT IN` looks like the anti join, but the two are **not the same query**:

| query | left ids 1, 2, 3; right ids 1, NULL | rows |
| --- | --- | --- |
| `not exists (select 1 from r where r.y = l.x)` (anti join) | NOT EXISTS | (2), (3) |
| `l.x not in (select y from r)` | NOT IN | none |

Why? `x NOT IN (1, NULL)` means `x <> 1 AND x <> NULL`. For x = 2 the first part is true, the second part is *unknown* (L02: comparing with NULL), and true AND unknown is unknown, which a `WHERE` treats as "no". So **one NULL in the subquery empties the answer**. The engine's `hash_join_variant(..., null_aware=True)` has this rule built in, and the result in the demo is the empty list. This is exactly why the optimiser cannot always rewrite `NOT IN` into an anti join (L10, section 15), and why Sheet 4, exercise 10, asks you to find the counterexample.

### 14.3 Aggregation: GROUP BY by sorting or by hashing

`select group, count(*), sum(value) from t group by group` needs all rows with the same group together. Two ways, both of which you already know:

- **By sorting:** sort `t` on the group column (section 5), then one pass sums each run of equal values. Cost `sort(N) + N` when the sorted file is written first, and the output comes out sorted.
- **By hashing:** keep a hash table with one entry per group; for each row, find its entry and update the counts. Cost `N` (one read of the table), and **no sort**. But the table has **one entry per group**, so it must fit in memory. If there are too many groups, split the table by hash of the group, as in section 12, and aggregate each part: cost about `3N`.

A table of 5 pages (`python demo_l09.py agg`): by sorting 25 transfers (`sort(5) = 20`, plus a read of 5); by hashing, 4 groups fit, so 5. And for a bigger case, 200 rows on 20 pages with 60 groups:

| B | pages N | groups | sort-based transfers | hash-based transfers |
| --- | --- | --- | --- | --- |
| 3 | 20 | 60 | 180 | 122 |
| 5 | 20 | 60 | 100 | 66 |
| 11 | 20 | 60 | 100 | 20 |
| 21 | 20 | 60 | 60 | 20 |

The hash version is cheaper in every row, and it reaches the minimum `N = 20` as soon as 60 groups fit into `(B − 1) × 10` entries (from B = 7). The sort version wins only if you need the groups in order anyway (`ORDER BY` the same column), as it then does both jobs with one sort.

**In short:** semi and anti joins are hash joins with a different output rule; `NOT IN` differs from `NOT EXISTS` as soon as NULL is in the subquery; grouping is cheapest by hashing unless there are too many groups or the order is wanted.

---

# Part 3 — The same thing in PostgreSQL

Everything so far ran on a toy. PostgreSQL does the same work, and `EXPLAIN` shows you the tree. This part uses two tables (`python demo_l09.py pgload` builds them once): `customer` with 2,000 rows on 13 pages, and `orders` with 30,000 rows on 341 pages, an index on `orders(customer_id)`, and statistics gathered with `ANALYZE`. The query asks for the orders of the customers of region 3:

```sql
select c.name, o.amount
from customer c join orders o on o.customer_id = c.id
where c.region = 3;
```

## 15. Reading a plan from the inside out

Run it with `EXPLAIN (ANALYZE, BUFFERS)`. `ANALYZE` makes PostgreSQL really run the query and report what happened; `BUFFERS` adds the pages touched. (The demo adds `TIMING OFF` and `SUMMARY OFF` and runs each query once beforehand so that every page is already in the buffer pool and the lines can be repeated by you exactly. Times are never used in this course.)

```text
$ python demo_l09.py pgjoins
Hash Join  (cost=39.25..759.17 rows=1500 width=17) (actual rows=1499 loops=1)
  Hash Cond: (o.customer_id = c.id)
  Buffers: shared hit=354
  ->  Seq Scan on orders o  (cost=0.00..641.00 rows=30000 width=8) (actual rows=30000 loops=1)
        Buffers: shared hit=341
  ->  Hash  (cost=38.00..38.00 rows=100 width=17) (actual rows=100 loops=1)
        Buckets: 1024  Batches: 1  Memory Usage: 14kB
        Buffers: shared hit=13
        ->  Seq Scan on customer c  (cost=0.00..38.00 rows=100 width=17) (actual rows=100 loops=1)
              Filter: (region = 3)
              Rows Removed by Filter: 1900
              Buffers: shared hit=13
```

A plan is the operator tree of section 1, drawn with the root on top and each child indented below its parent. The trick for reading it is to start at the **innermost, most indented** line and move outwards, because that is the order in which rows come to exist:

| Line | What it says, in the vocabulary of this lecture |
| --- | --- |
| `Seq Scan on customer c` … `Filter: (region = 3)` | the lowest operator: read the table from page 0 to 12, keep rows with region 3. `Rows Removed by Filter: 1900` means 1,900 of 2,000 rows were thrown away. `Buffers: shared hit=13`: **13 pages**, the whole table (L07: `relpages = 13`) |
| `rows=100` (estimate) and `actual rows=100` | the planner expected 100 and got 100. L10 is about the day these two differ |
| `Hash` … `Buckets: 1024  Batches: 1  Memory Usage: 14kB` | the **build** of section 11: the 100 customers go into a hash table of 14 kB. `Batches: 1` means no spilling: all in memory |
| `Seq Scan on orders o` | the probe side, read once: 341 pages, all 30,000 rows |
| `Hash Join` … `Hash Cond: (o.customer_id = c.id)` | probe: each order looks up its customer. 1,499 pairs |
| `Buffers: shared hit=354` | the whole join: **341 + 13 = 354 pages** |

That last line is the cost formula of section 11, `N_R + N_S`, found by PostgreSQL: the pages of the two tables, once each. The first number in `cost=39.25..759.17` is the planner's estimate (the *startup* cost, before the first row, and the *total*); L10 derives such numbers. The parts in parentheses with `actual` are measurements, and only those are what we trust here.

**What `shared hit` means.** `shared hit=354` counts page accesses that found the page in PostgreSQL's buffer pool (L07). A page that has to come from the operating system is a `shared read`. Either way it is one page **accessed**, and that is the unit this course counts.

**Forcing the other methods.** PostgreSQL has switches that forbid a join method (`enable_hashjoin`, `enable_mergejoin`, `enable_nestloop`; they exist for teaching and for diagnosing, not for production). Forbid the hash join and the planner uses a nested loop (`python demo_l09.py pgjoins` prints all of these):

```text
$ python demo_l09.py pgjoins
Nested Loop  (cost=0.29..1603.99 rows=1500 width=17) (actual rows=1499 loops=1)
  Buffers: shared hit=1694
  ->  Index Scan using orders_customer on orders o  (cost=0.29..15.51 rows=15 width=8) (actual rows=15 loops=100)
        Index Cond: (customer_id = c.id)
        Buffers: shared hit=1681
```

This is the **index nested loop** of section 9. `loops=100`: the inner scan was started 100 times, once per customer of region 3. `actual rows=15` is the average *per loop*, so 1,499 rows came out in total; and `shared hit=1681` is the sum over all loops: 16.8 pages per lookup (about 2 index pages and 15 heap pages, since the 15 orders of a customer sit on different pages). Total `13 + 1,681 = 1,694`: compare the formula of section 9, `N_R + Σ (descent + matches)`. It is 4.8 times the hash join's 354 pages. The planner's estimate says the same: 1,603.99 against 759.17.

Forbid the nested loop as well, and you get the merge join:

```text
$ python demo_l09.py pgjoins
Merge Join  (cost=41.61..2078.10 rows=1500 width=17) (actual rows=1499 loops=1)
  Buffers: shared hit=29139
  ->  Index Scan using orders_customer on orders o  (cost=0.29..1946.28 rows=30000 width=8) (actual rows=29708 loops=1)
        Buffers: shared hit=29126
  ->  Sort  (cost=41.32..41.57 rows=100 width=17) (actual rows=100 loops=1)
        Sort Key: c.id
        Sort Method: quicksort  Memory: 28kB
```

Two things to see. The 100 customers are **sorted** (`Sort`, 28 kB, fits in memory, no spill), and the 30,000 orders arrive in key order **from the index** instead of being sorted. That avoids a sort of 30,000 rows, but the cost shows up as pages: **29,126 page accesses for the index scan**, nearly one heap page per order, because the orders of one customer are scattered over the table (the effect from L08: the index order is not the table order). Also `actual rows=29708`: the merge stopped before the end of the index, as soon as the customers ran out. A merge join "reads each side once" is true only when reading in key order is cheap.

| Method | Pages (this query) | Why |
| --- | --- | --- |
| Hash join | 354 | each page once |
| Index nested loop | 1,694 | 100 lookups of 16.8 pages |
| Merge join (index on `orders`, sort `customer`) | 29,139 | in key order, the heap is read at random |

**In short:** read a plan from the most indented line outwards; `Buffers` is the count in our unit; `loops` multiplies; a join method is a choice among the formulas of Part 2.

## 16. A plan is a measurement: how to check the formula

You can now do something that is rare outside a lecture: **predict a number, then check it**. Take the hash join above. Before running it, from `pg_class.relpages` (L07), `customer` has 13 pages and `orders` has 341. The formula for the hash join with an in-memory build side is `N_R + N_S = 354`. The plan says `shared hit=354`. The formula for the nested loop needs the number of customers (100, from the filter) and the pages per lookup, which you can measure with one `EXPLAIN` on a single lookup. The page counts are the reliable part of a plan. The *time* does not appear in this course for exactly that reason: it depends on the machine, the cache and the day.

## 17. When there is not enough memory: batches and temp blocks

PostgreSQL's memory for one sort or hash is `work_mem` (4 MB by default; hash tables may use `hash_mem_multiplier` times that). That is `B` in our formulas, counted in kilobytes instead of frames. Make it small enough and the plan has to do what Part 1 and Part 2 described. (To see it at once, the demo sets `work_mem = 64kB`, the smallest PostgreSQL allows, for one query only.)

**A hash join that spills.** Join all orders with all customers; the build side is `customer`, 118 kB of hash table in the default setting:

```text
$ python demo_l09.py pgbatches
Hash Join  (cost=58.00..777.92 rows=30000 width=17) (actual rows=30000 loops=1)
  Buffers: shared hit=354
        Buckets: 2048  Batches: 1  Memory Usage: 118kB
```

With `work_mem = 64kB` and `hash_mem_multiplier = 1` the same 118 kB do not fit:

```text
$ python demo_l09.py pgbatches
Hash Join  (cost=70.00..1037.92 rows=30000 width=17) (actual rows=30000 loops=1)
  Buffers: shared hit=354, temp read=56 written=56
        Buckets: 1024  Batches: 2  Memory Usage: 60kB
        Buffers: shared hit=13, temp written=4
```

Read it with section 12 in your head. `Batches: 2` is the number of **parts** `k`: the build side was split into two parts by a hash of the key; one stayed in memory (60 kB), the other went to disk (`temp written=4` on the Hash line: 4 pages). Then the probe side `orders` was read; rows that belong to the first batch were joined at once, rows of the second batch were written (together with the 4 pages, `temp written=56` for the whole join). In the end the second batch was read back, `temp read=56`. That is a **hybrid hash join**: one part resident, the rest spilled, each spilled page written once and read once (`written = read = 56`). The shared hits are unchanged (354): the tables are still read once. Notice that the spilled pages (56) are fewer than half of the 354 table pages; the temp files hold only the columns the join needs (8 bytes of `orders`), not the whole rows.

**A sort that spills.** `select * from orders order by amount, id`:

```text
$ python demo_l09.py pgbatches
Sort  (cost=2871.90..2946.90 rows=30000 width=63) (actual rows=30000 loops=1)
  Sort Method: quicksort  Memory: 3112kB
Sort  (cost=6263.40..6338.40 rows=30000 width=63) (actual rows=30000 loops=1)
  Sort Method: external merge  Disk: 2184kB
  Buffers: shared hit=344, temp read=809 written=867
```

With 4 MB the sort is done in memory (`quicksort`, 3,112 kB). With 64 kB it becomes an **external merge sort**: `Disk: 2184kB` is the amount of data in the runs, and the transfers are in `temp read=809 written=867`. Check them against section 5: the data is 2,184 / 8 = **273 pages**, memory is 64 / 8 = 8 frames, so pass 0 makes `ceil(273 / 8) = 35` runs, a merge pass with fan-in 7 leaves 5 runs, a second merge pass leaves 1. That is 3 passes, and `2 N × passes = 2 × 273 × 3 = 1,638` transfers. PostgreSQL measured `809 + 867 = 1,676`. The two numbers agree to 2%: PostgreSQL does not use exactly our fan-in and writes some bookkeeping blocks, but the shape (a few passes, each reading and writing the data) is the same. Note also the estimates: `cost=6263` against `2871` for the in-memory sort: the planner knows about the spill and charges for it.

**A hash aggregate that spills.** `select customer_id, count(*), sum(amount) from orders group by customer_id` has 2,000 groups:

```text
$ python demo_l09.py pgagg
HashAggregate  (cost=866.00..886.00 rows=2000 width=20) (actual rows=2000 loops=1)
  Batches: 1  Memory Usage: 369kB
  Buffers: shared hit=341
HashAggregate  (cost=3941.00..4429.75 rows=2000 width=20) (actual rows=2000 loops=1)
  Planned Partitions: 4  Batches: 21  Memory Usage: 109kB  Disk Usage: 912kB
  Buffers: shared hit=341, temp read=145 written=230
```

The first line is the cheap case of section 14.3: one pass over the 341 pages, 2,000 groups in 369 kB. The second is the same query with 64 kB and the other plans forbidden (so that the demo can show the spill): the groups do not fit, rows are written into partitions on disk (`Planned Partitions: 4`, 21 batches in all after splitting again), and read back: 145 reads and 230 writes. In sorting form (`python demo_l09.py pgagg` prints it as well) the same query is a `GroupAggregate` over a `Sort`, with 344 page accesses in memory.

| What you see in the plan | What it means in this lecture |
| --- | --- |
| `Batches: 1` in a Hash | the build side fit; one round, `N_R + N_S` |
| `Batches: n` with n > 1 | a hybrid or grace hash join; `temp written` = `temp read` = the pages that spilled |
| `Sort Method: quicksort  Memory: …` | the sort fit in `work_mem`: `N` pages, no extra I/O |
| `Sort Method: external merge  Disk: …` | runs and merge passes: about `2 N × passes` temp transfers |
| `HashAggregate … Batches: n  Disk Usage: …` | the groups did not fit; the input was split by hash |
| `temp read=… written=…` on any line | pages of temporary files: spilled runs or batches |

## 18. What this lecture did not cover, and what it did not measure

The tuple-at-a-time iterator of section 3 is the model PostgreSQL uses, and it pays a function call per row and per operator. Two ways to cut that cost are known and used in other systems: **vectorised execution** (each `next()` hands over a block of, say, 1,000 values of one column instead of one row, so the per-call cost is shared and the CPU can use its wide instructions) and **compiled execution** (the whole pipeline is turned into one piece of machine code for this query). Both change how many CPU cycles a row costs and not how many **pages** a plan moves, so none of this lecture's formulas change. They are a CPU-time topic, and this course measures no time, so **we have not measured either here**; if you meet them in a book or a product, the right question is "which part of the time was CPU and which was I/O?". PostgreSQL itself has a compiled-expression feature (`jit`), which is switched off on the course server for the sake of repeatable plans. Parallel execution (several workers scanning one table) is switched off for the same reason.

## 19. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| `LIMIT 10` is slow although "only 10 rows" are wanted | a blocking operator (sort, hash aggregate) sits below it, so everything is read first | `EXPLAIN`: a `Sort` under the `Limit`, with the scan below producing all rows | an index in the order of the `ORDER BY` (L08), so no sort is needed |
| A join is fast with 10,000 rows and very slow with 10 million | the build side stopped fitting in `work_mem` | `Batches: n` greater than 1 in the `Hash` node; `temp read` and `written` in `Buffers` | more `work_mem` for this query, a smaller build side (filter or project earlier), or an index so that the plan is a nested loop |
| The same query is fast on one customer and slow on another | a nested loop with one index lookup per row | `loops=` large in an inner `Index Scan`, `Buffers` far above the table size | check the row estimate (L10); a hash join is cheaper when many rows are needed |
| A merge join reads the table 50 times over | an index scan in an order that is not the order of the table | `Index Scan` under a `Merge Join` with `Buffers` many times the table's pages | let the planner sort instead, or `CLUSTER` the table (L08) |
| `NOT IN (select …)` returns nothing | the subquery returns one NULL | `select count(*) from … where col is null` on the subquery | `NOT EXISTS`, or `WHERE col IS NOT NULL` inside the subquery |
| A `GROUP BY` over many groups writes temp files | the hash table of groups does not fit | `HashAggregate` with `Disk Usage` and `Batches` > 1 | more memory, or sort-based aggregation if the order is wanted anyway |
| Estimates are right, plan is bad | the join method is limited by memory, not by the estimate | `Batches`, `Sort Method: external merge` | `work_mem` (per operator, not per query: a query with 10 sorts may use 10 × `work_mem`) |

## 20. The lecture on one page

| Idea | In one line | Cost |
| --- | --- | --- |
| Plan = tree of operators | rows flow up; each operator asks its child for one row (`next()`) | — |
| Pipelining vs blocking | filter/project/limit pass rows at once; sort, hash build, group-by wait for all | `LIMIT` helps only above a pipeline |
| External sort | runs of B pages, then merge B − 1 runs at a time | `2N × (1 + ceil(log_{B−1}(ceil(N/B))))` |
| Nested loop | S once per R row | `N_R + t_R N_S` |
| Block nested loop | S once per block of B − 1 pages of R | `N_R + ceil(N_R/(B−1)) N_S` |
| Index nested loop | one index lookup per R row | `N_R + Σ (descent + matches)` |
| Sort-merge | sort both, walk once; duplicates re-read the group | `sort(R) + sort(S) + N_R + N_S` |
| Hash join | build a table on the smaller side, probe with the other | `N_R + N_S` if `N_R ≤ B − 1` |
| Grace hash join | split both sides by the same hash, join the part pairs | about `3 (N_R + N_S)` if `N_R ≲ (B−1)²`; one popular key cannot be split |
| Semi, anti, outer joins | the same algorithms, a different output rule; `NOT IN` ≠ `NOT EXISTS` with NULL | — |
| Aggregation | by sorting (`sort(N) + N`) or by hashing (`N`, or `3N` if the groups do not fit) | — |
| In PostgreSQL | `Buffers` = pages; `loops` multiplies; `Batches` and `temp` = spills | — |

## 21. Can you explain it?

1. Why does `LIMIT 3` read 2 pages in one plan and 100 in another? Which operators decide it?
2. A table has 600 pages and memory has 21 frames. How many runs does pass 0 make, how many passes are there, and what is the total? What is the smallest memory that makes it two passes?
3. Why is the block nested loop's cost `N_R + ceil(N_R/(B − 1)) × N_S` and not `N_R × N_S`? What do you gain by putting the smaller table outside?
4. In the merge join of section 10, why does the key 2 cost 4 extra page reads, and when would they not appear?
5. Which join needs the build side in memory, and what do you do when it does not fit? What can no choice of hash function help?
6. Why does `x NOT IN (1, NULL)` return no row, though `x = 2`?
7. In a plan, `Batches: 4` and `temp read=100 written=100` appear under a `Hash`. What happened, in the words of section 12?
8. For two tables of 100 and 2,000 pages and 51 frames, which join is the cheapest, and what changes with 101 frames?

<details><summary>Hints</summary>

(1) the blocking sort; (2) `ceil(600/21) = 29` runs, 3 passes, `2 × 600 × 3 = 3,600`; `B = 25` gives two passes; (3) the block is `B − 1` pages so S is read once per block, not once per row; (4) the group of A has three rows, each rewinds B; not with unique keys on one side; (5) hash join; split by hash and join the pairs; one key; (6) one NULL makes every `<>` test unknown; (7) the build side was split into 4 parts, one resident and three spilled to disk and read back; (8) block nested loop 4,100; at 101 frames both hash join and block nested loop cost 2,100.

</details>

**Next:** [L10](L10_Query_Optimisation_Statistics_And_Plans.md). We have fixed the tree and priced each operator by counting pages. But who *chose* the tree, and how did it know that the filter would keep 100 rows and not 10,000? That guess, and what happens when it is wrong, is the subject of L10.

## Common misconceptions

Returning three rows does not prove only three source rows were inspected. Follow the plan below the limit.

## Key terms

A blocking operator needs some or all input before yielding. A spill moves intermediate data to temporary storage. The build side supplies the hash table.

## Self-test

Predict the result before opening the answers.

1. What does a parent ask an iterator for?
2. Why might a sort prevent a limit from stopping a scan?
3. If 45 outer pages fit in blocks of 20, how many inner scans are needed?
4. What extra I/O can a partitioned hash join add?
5. Why can repeated merge keys increase work?
6. What verifies a suspected spill in a PostgreSQL plan?

<details><summary>Worked answers</summary>

1. The next output row or an end signal.
2. The sort generally needs to inspect all input candidates first.
3. Three.
4. It writes partition pages and reads them back before producing matches.
5. One key may match many rows on both sides, so all required pairs must still be produced.
6. Check temporary blocks and operator evidence such as external sort or multiple hash batches.

</details>

## Reading

- DSC Ch 15 *Query Processing* (read before Lab 6).
- PG Ch 14 *Performance Tips* (the part on `EXPLAIN`), and the manual's section on resource consumption for `work_mem` (keep it open for Part 3).
- Practice chapters in this repository: [`08_SQL/14_Query_Optimization.md`](../../../../08_SQL/14_Query_Optimization.md) and [`08_SQL/49_SQL_Internals_Deep.md`](../../../../08_SQL/49_SQL_Internals_Deep.md) (use them for more plans to read; they are not part of this lecture's derivations).

Chapter numbers and titles were checked on 2026-12-10 against the book's own slide page and the PostgreSQL 17 manual; the explanations in this lecture are this course's own, not the books'.
