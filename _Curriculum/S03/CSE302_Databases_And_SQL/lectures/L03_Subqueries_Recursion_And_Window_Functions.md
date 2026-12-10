> **Navigation**: [← B3-DB syllabus](../README.md) · Week 3 · Previous: [L02](L02_SQL_Queries_Joins_Grouping_And_NULL.md) · Lab: [Lab 2](../labs/LAB2_Advanced_SQL.md) · Exercises: [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md)

# L03 — SQL II: Subqueries, Recursion and Window Functions

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) choose between scalar, `EXISTS`, `IN` and `ANY`/`ALL` subqueries and predict their behaviour with NULL and empty sets; (2) explain what correlation means for evaluation, measure its cost in rows examined, and decorrelate a query by hand; (3) derive a recursive query from fixpoint iteration, trace its working table iteration by iteration, and say when `UNION` and `UNION ALL` terminate; (4) detect and handle cycles with a path column and with the `CYCLE` clause; (5) state exactly which rows a window frame contains under `ROWS`, `RANGE` and `GROUPS`, in the presence of ties; (6) solve ranking, running-total, gaps-and-islands and top-N-per-group problems with window functions, and with `LATERAL`. |
| **Prerequisites** | L01, L02 (evaluation order, NULL, ties) |
| **Reading** | DSC Ch 4 *Intermediate SQL*, Ch 5 *Advanced SQL*; PG Ch 7 *Queries*. Repository background: [`08_SQL/08_Subqueries_CTEs.md`, section Reality Check](../../../../08_SQL/08_Subqueries_CTEs.md#reality-check) (its statements on CTE inlining, correlated subqueries and `NOT IN` were re-run in sections 1 and 2 above; one was corrected), [`08_SQL/09_Window_Functions.md`, section Running Totals and Moving Averages](../../../../08_SQL/09_Window_Functions.md#running-totals-and-moving-averages) (a note on the default frame was added after the check of section 4) |
| **Time** | 2 hours lecture, 4 hours reading, 4 hours for Lab 2 |
| **Verified on** | Windows 11 Home (10.0.26200), PostgreSQL 17.4 on the course's private server, Python 3.13.14. Every output below comes from [`../labs/lab2/demo_l03.py`](../labs/lab2/demo_l03.py) (`python demo_l03.py <command>`, command named above each output), on the university data of [L01 section 3](L01_Relational_Model_And_Algebra.md#3-the-relational-model-with-a-university-you-can-trace-by-hand). |

---

## 1. A query inside a query

Which exams are better than the average? You need the average before you can compare, and the average is itself a query. SQL lets you write that inner query in parentheses wherever a value, a list of values or a table is expected. Where it stands decides what it must return and how NULL and emptiness behave.

**Scalar subquery: exactly one value.** Used where a single value is expected:

```text
$ python demo_l03.py subqueries
scalar subquery: exams better than the average grade (avg of the 13 graded exams = 2.592)
  select sid, cid, grade from exam where grade < (select avg(grade) from exam) order by sid, cid
  sid | cid | grade
  ----+-----+------
  1   | C1  | 1.7
  1   | C2  | 2.3
  2   | C1  | 2.3
  3   | C1  | 2.3
  3   | C4  | 1.0
  3   | C5  | 1.7
  5   | C1  | 1.7
  7   | C4  | 2.3
  7   | C5  | 1.7
a scalar subquery that returns two rows is an error:
  ERROR: more than one row returned by a subquery used as an expression
```

The rules: zero rows give NULL (not an error); more than one row is an error, raised **at run time**, only if the data happens to have two rows. A query that works today can fail after the next insert. When you mean "one row", make it structurally true (an aggregate, or `limit 1` with a unique `order by`).

**`EXISTS`, `IN`, `= ANY`: is there a matching row?** The three questions "does the student have a failed exam", "is the student's id among the failed ones", "is the id equal to some failed one" are the same question:

```text
EXISTS, IN and = ANY say the same thing (students with a failed exam, grade 4.0 < g):
  select name from student s where exists (select 1 from exam x where x.sid = s.sid and x.grade > 4.0)           -> ['Jonas', 'Lukas']
  select name from student where sid in (select sid from exam where grade > 4.0)                                 -> ['Jonas', 'Lukas']
  select name from student where sid = any (select sid from exam where grade > 4.0)                              -> ['Jonas', 'Lukas']
```

`IN` is `= ANY`. `EXISTS` only asks whether the inner query returns *any row*, so what it selects is irrelevant (`select 1` is a habit). `EXISTS` is never unknown, which is why it is the safe form of the anti-join (L02 section 3). `ALL` is the dual of `ANY` and has two traps with the same root as `NOT IN`:

```text
> ALL on an empty set is true, > ALL with a NULL in the set is never true:
  courses with credits > all (credits of C9-courses, none): 7 of 7
  exam grades > all (grades of student 1, which include NULL): 0
  same with the NULL removed: 4
```

"Greater than all of an empty set" is true for everything, exactly as in the division discussion of L01; and one NULL makes `x > all(...)` unknown. **CTEs: giving a subquery a name.** A subquery in the middle of a long query is hard to read. A **common table expression** (CTE) puts it first and names it with `with`. Reading top to bottom, the query then tells its story in order:

```text
CTE: give a subquery a name, so that the main query reads top to bottom (students with at least 3 passed courses):
  with passed as (select distinct sid, cid from exam where grade <= 4.0)
  select s.name, count(*) as passed_courses from student s join passed p on p.sid = s.sid group by s.name having count(*) >= 3 order by 1
  name | passed_courses
  -----+---------------
  Kira | 3
```

A CTE is first of all a naming device: the answer is the same as with the nested subquery. What can differ is the work. Does the database compute the named result once and store it, or paste it into the main query and optimise the whole? Measure it. Table `x` has 5,000 rows and an index on `sid`; ask for the exams of student 5 four ways:

```text
$ python demo_l03.py ctes
5000 rows in x with an index on x(sid); the same question written four ways: the exams of student 5
  subquery in FROM         nodes: ['Bitmap Heap Scan', 'Bitmap Index Scan']                                rows read from x: 5
  CTE, default             nodes: ['Bitmap Heap Scan', 'Bitmap Index Scan']                                rows read from x: 5
  CTE, MATERIALIZED        nodes: ['CTE Scan', 'Seq Scan']                                                 rows read from x: 5000
  CTE used twice, default  nodes: ['Aggregate', 'Seq Scan', 'Nested Loop', 'CTE Scan', 'CTE Scan']         rows read from x: 5000
```

The default CTE got the same plan as the plain subquery: the planner pasted it into the main query ("inlined" it), so the filter `sid = 5` could use the index and 5 rows were read. With `as materialized` the CTE is computed completely first (5,000 rows from `x`, a `CTE Scan` on top) and the filter runs afterwards: the same answer for 1,000 times the reading. A CTE that the query uses **twice** is computed once and stored (the two `CTE Scan` nodes), which is the right choice when the work is expensive and wrong when only a few rows were needed. The rule of thumb: a CTE is for readability, `materialized` / `not materialized` are the switches to use when you have measured; in PostgreSQL 11 and older every CTE was materialised (not verified here: this course's server runs 17).

**In short:** a subquery produces a value, a set or a table; check three cases for each one you write: it is empty, it has two rows, it contains NULL.

## 2. Correlation: a subquery that looks at the outer row

"For every student, the number of exams." Written with a subquery:

```sql
select s.sid, (select count(*) from x where x.sid = s.sid) as n from s
```

The inner query mentions `s.sid`, a column of the *outer* query. It cannot be evaluated alone; it is a different query for each student. That is **correlation**. Read it as the nested loop it describes: for each row of `s`, run the inner query with that row's `sid`. Guess before you read the numbers: with 1,000 students and 5,000 exam rows and no index, how many exam rows does that process read? The tempting answer is "5,000, once for each exam". The loop says otherwise: the inner query is run per student and reads *all* of `x` each time.

```text
$ python demo_l03.py correlated
1000 students, 5000 exam rows, no index on x(sid).
correlated scalar subquery:
   plan nodes: ['Seq Scan', 'Aggregate x1000', 'Seq Scan x1000']
   rows examined by scans of s and x together: 5001000
decorrelated by hand (aggregate once, join):
   plan nodes: ['Hash Join', 'Aggregate', 'Seq Scan', 'Hash', 'Seq Scan']
   rows examined by scans of s and x together: 6000
same result: True ; ratio of rows examined: 834
```

The `x1000` in the plan is the executor's loop count: the aggregate and the scan below it were run 1,000 times, 1,000 × 5,000 = 5,000,000 exam rows, plus the 1,000 students. The by-hand rewrite computes the count of *every* student in one pass over `x` (`group by sid`), then joins. That is **decorrelation**: replace "run per row" by "compute for all keys at once and match". Do it in three steps:

1. The inner query is `select count(*) from x where x.sid = s.sid`. Replace the correlated column by a grouping: `select sid, count(*) from x group by sid`. This computes the inner answer for every value of `sid` that occurs.
2. Join it back to the outer table on that column.
3. Fix the empty case: a student without exams had no group, so the join finds no partner. A correlated `count(*)` would have given 0, so use a **left** join and `coalesce(c.n, 0)`. (For `sum` or `max` the empty answer is NULL, and no `coalesce` is needed.)

```mermaid
flowchart TB
    subgraph corr["Correlated: nested loop, 1000 runs of the inner query"]
        o1["for each row of s"] --> i1["inner query: scan all of x for this sid"]
        i1 --> o1
    end
    subgraph dec["Decorrelated: one pass, then a hash join"]
        x2["scan x once, group by sid"] --> h["hash join on sid"]
        s2["scan s once"] --> h
    end
```

**How to read this diagram.** The top box is a loop: the arrow back from the inner query to the outer row shows that the inner scan is repeated per row. The bottom box has no loop: each table is scanned once and the two streams meet in one join. The thing to notice is that both compute the same answer; they differ only in how often `x` is read.

The planner can do this rewrite for you in some cases. `EXISTS` and `IN` subqueries are turned into joins automatically; a correlated *scalar* subquery in the select list is not:

```text
EXISTS is decorrelated by the planner itself:
   select s.sid from s where exists (select 1 from x where x.sid = s.sid and x.grade = 5.0)
   plan nodes: ['Hash Join', 'Seq Scan', 'Hash', 'Seq Scan']
   rows examined by scans of s and x together: 6000
the correlated subquery with an index on x(sid):
   plan nodes: ['Seq Scan', 'Aggregate x1000', 'Bitmap Heap Scan x1000', 'Bitmap Index Scan x1000']
   rows examined by scans of s and x together: 11000 (1000 index probes, each reading about 5 rows)
```

So correlation is not "slow"; it means "cost depends on how cheaply the inner query can be repeated". With an index on `x(sid)`, each repetition reads about 5 rows and the nested loop costs 11,000 rows. Without it, 5,001,000. L08 builds that index; L10 teaches you to read this plan.

**In short:** a correlated subquery is a loop over the outer rows; make the repeated part cheap with an index, or compute it once for all keys and join.

🔬 **Section Challenge — subqueries**

**Challenge 1 (Debug):** `select name from student where sid not in (select sid from enrolment)` is supposed to return Pavel. Does it, on the university data? Would it if `enrolment.sid` were allowed to be NULL?

**Challenge 2 (Design):** Rewrite "exams that are better than the average of their own course" as a correlated query and as a decorrelated one. Where does the correlation go?

<details><summary>Answer</summary>

1. Yes: `enrolment.sid` is part of the primary key, hence not NULL, so the subquery has no NULL and `NOT IN` works. If the column allowed NULL, one NULL row would make the result empty (L02 section 3). The safe habit is `not exists` independent of what the schema says today.
2. Correlated: `select x.sid, x.cid from exam x where x.grade < (select avg(y.grade) from exam y where y.cid = x.cid)`. The correlation is `y.cid = x.cid`: the inner average depends on the course of the outer row. Decorrelated: compute `select cid, avg(grade) a from exam group by cid` once, and join `exam` to it on `cid` with `where x.grade < a`.

</details>

## 3. Recursion: asking "keep going until nothing new appears"

C7 requires C3 and C6. C3 requires C2 and C4. C2 requires C1. Which courses must you complete before C7? One join with `prereq` finds the requirements of the requirements, a second finds the next level, and so on, as many joins as the longest chain. L01 section 7 showed that no fixed algebra expression can do this, because the number of joins depends on the data. What we want is a loop.

**Derive the loop.** Say what you know in words: *a pair (c, r) is in the answer if r is a direct requirement of c, or if (c, m) is in the answer and r is a direct requirement of m.* Two rules: a **base** rule and a **step** rule that uses the answer itself. Start with the base rule's rows. Then apply the step rule to what you have, add what is new, and repeat until the step rule adds nothing. This is called **fixpoint iteration**, and SQL expresses it with a recursive common table expression:

```sql
with recursive need(cid, req) as (
    select cid, req from prereq                                   -- base rule
    union
    select n.cid, p.req from need n join prereq p on p.cid = n.req   -- step rule: uses `need` itself
)
select req from need where cid = 'C7' order by req
```

The database executes it with a **working table**. The precise algorithm: (1) run the base rule; its rows go both into the result and into the working table. (2) While the working table is not empty: run the step rule *with `need` meaning only the working table*, drop the rows already in the result (for `UNION`), add the rest to the result, and let them be the new working table. Trace it by hand; the demo does the same steps with queries of its own and compares with the server's answer:

```text
$ python demo_l03.py recursion
  result: ['C1', 'C2', 'C3', 'C4', 'C6']

the same computation by hand, iteration by iteration (working table = the rows found in the last round):
  iteration 0 (the base query): 6 rows [('C2', 'C1'), ('C3', 'C2'), ('C3', 'C4'), ('C5', 'C4'), ('C7', 'C3'), ('C7', 'C6')]
  iteration 1: join(working table, prereq) gives 3 new rows [('C3', 'C1'), ('C7', 'C2'), ('C7', 'C4')]
  iteration 2: join(working table, prereq) gives 1 new rows [('C7', 'C1')]
  iteration 3: join(working table, prereq) gives 0 new rows []
  the working table is empty: stop.  total 10 rows; SQL gives 10
```

Follow one row. (C3, C2) was found at iteration 0. In iteration 1 it is joined with the prereq rows whose `cid` is its `req` = C2: that is (C2, C1), giving the new pair (C3, C1). Likewise (C7, C3) joins (C3, C2) and (C3, C4) to give (C7, C2) and (C7, C4). In iteration 2 the working table is those three rows: (C7, C2) joins (C2, C1) and gives (C7, C1); the other two have no further requirement. Iteration 3 finds nothing, and the loop stops. The longest chain, C7 → C3 → C2 → C1, has length 3, and it took 3 rounds: one round per step of the longest path.

```mermaid
flowchart LR
    base["iteration 0: base rule gives 6 rows"] --> wt1["working table: 6 rows"]
    wt1 -->|"step rule"| n1["iteration 1: 3 new rows"]
    n1 -->|"step rule"| n2["iteration 2: 1 new row"]
    n2 -->|"step rule"| n3["iteration 3: 0 new rows"]
    n3 --> done["empty working table: stop, result has 10 rows"]
```

**How to read this diagram.** Each box is one round; the number is how many *new* rows that round contributed. The arrows say "feed these rows to the step rule". The first box uses the base rule; every later box uses only the step rule applied to the previous box. The thing to notice is that the loop stops because a round contributes nothing, not because anyone counted the depth.

Why must it stop? Treat the result as a set that only grows (the step rule only *adds* answers, never removes). The pairs are drawn from a finite set (at most 7 × 7), so it cannot grow forever. A **fixpoint** is a set that the step rule leaves unchanged; the iteration reaches the smallest one containing the base rows. This is also why the recursive part may not use aggregation or `NOT EXISTS` on the recursive table: those could remove or contradict earlier rows and the growth argument breaks.

**Depth and `UNION ALL`.** To also get the distance, carry a counter through the recursion:

```text
hierarchy with depth: all requirements of C7 with the number of steps (UNION ALL is fine: this graph has no cycle)
  with recursive need(req, depth) as (
           select req, 1 from prereq where cid = 'C7'
           union all
           select p.req, n.depth + 1 from need n join prereq p on p.cid = n.req
         )
         select req, depth from need order by depth, req
  req | depth
  ----+------
  C3  | 1
  C6  | 1
  C2  | 2
  C4  | 2
  C1  | 3
  C1 is reached once because only one path leads to it; a diamond would reach a course twice with UNION ALL
```

`UNION ALL` does not compare with earlier rows at all: it just appends every round. That is cheaper and keeps all paths, but its guarantee of termination is different: it stops only when the step rule itself yields no rows. On a graph without cycles that happens; on a graph with a cycle it never does.

**Cycles.** Suppose somebody enters the data error "C1 requires C7": now C7 needs C3 needs C2 needs C1 needs C7. What does the recursion do?

```text
$ python demo_l03.py cycles
data error: C1 requires C7, and C7 needs C3 needs C2 needs C1: a cycle
  UNION  (a row that is already there is not added again): terminates, rows = 25
  UNION ALL with a cycle: ERROR: canceling statement due to statement timeout
  UNION ALL with a depth limit shows what the iteration does (rows produced per depth, start C7):
  depth | rows
  ------+-----
  1     | 2
  2     | 2
  3     | 1
  4     | 1
  5     | 2
  6     | 2
  7     | 1
  8     | 1
```

With `UNION`, after a few rounds the step rule only re-derives rows that already exist, they are discarded, nothing new is left and it stops: 25 pairs. With `UNION ALL`, the same rows come back every four rounds (the cycle length), the working table never empties, and the statement runs until the timeout kills it. The query asks for something that has no end; the machine cannot know that. **Always put a safeguard on recursion over data you do not control:** a depth limit (`where n.depth < 20`), or detect repetition. PostgreSQL 14 added the standard `CYCLE` clause, which keeps the path and marks a row when it returns to a visited key:

```sql
with recursive need(cid, req) as (
    select cid, req from prereq where cid = 'C7'
    union all
    select n.req, p.req from need n join prereq p on p.cid = n.req
) cycle req set is_cycle using path
select req, is_cycle, path from need order by array_length(path, 1), req
```

```text
  a path column makes the cycle visible, and CYCLE (PostgreSQL 14+) does the bookkeeping:
    ['C3', 'f', '{(C3)}']
    ['C6', 'f', '{(C6)}']
    ['C2', 'f', '{(C3),(C2)}']
    ['C4', 'f', '{(C3),(C4)}']
    ['C1', 'f', '{(C3),(C2),(C1)}']
    ['C7', 'f', '{(C3),(C2),(C1),(C7)}']
    ['C3', 't', '{(C3),(C2),(C1),(C7),(C3)}']
    ['C6', 'f', '{(C3),(C2),(C1),(C7),(C6)}']
```

The row with `is_cycle` equal to `t` (true) is the one that stepped on its own tail, and the recursion does not continue from it. Unlike `UNION`, the path version keeps *which* path was found, which is what you want when the answer is a route (a bill of materials, a chain of managers) and not only a set.

**In short:** a recursive query is "base rule, then repeat the step rule on the new rows until nothing is new"; `UNION` stops by itself on cycles, `UNION ALL` needs a depth limit or `CYCLE`.

🔬 **Section Challenge — recursion**

**Challenge 3 (Trace):** For `prereq` as in the university data, start the same recursion but with the base rule `select cid, req from prereq where cid = 'C7'` and the step `select n.cid, p.req from need n join prereq p on p.cid = n.req` (UNION). List the working table in each iteration.

**Challenge 4 (Predict):** Why does the C7 query with `union all` and no cycle still return C1 exactly once, and when would it return a course twice?

<details><summary>Answer</summary>

3. Iteration 0: (C7, C3), (C7, C6). Iteration 1: join with prereq rows whose cid is C3 or C6: (C3, C2), (C3, C4) give (C7, C2), (C7, C4); C6 has no requirement. Iteration 2: from C2 and C4: (C2, C1) gives (C7, C1); C4 has none. Iteration 3: C1 has none: empty. Result 5 pairs, one per required course.
4. Only one path leads to C1 (C7 → C3 → C2 → C1). If C7 also required C2 directly, C1 would be reached by two paths and `union all` would return it twice, because it never compares with earlier rows. `union` or `select distinct` at the end removes the duplicate.

</details>

## 4. Window functions: a result row that can see its neighbours

The registrar wants each exam together with its rank among all exams. `GROUP BY` cannot do that: it collapses rows into one per group, and you would lose the exams. What we need is a calculation that looks at *other rows* but still returns *one row per input row*. That is a **window function**. It has three parts, written after `over`:

- **`partition by`**: which rows belong together (like `GROUP BY`, but nothing collapses). No partition means one partition for the whole result.
- **`order by`**: the order inside a partition.
- **a frame**: for each row, which rows of the partition the function may look at. The frame is a window that slides with the current row.

Evaluation order (L02 section 1): windows run after `WHERE`, `GROUP BY` and `HAVING`, and before `SELECT`'s `DISTINCT` and `ORDER BY`. You cannot filter on a window function in `WHERE`; you wrap the query and filter outside.

**Ranking functions and ties.** Guess first: if four exams share grade 1.7 and one exam has 1.0, what rank does the exam with 2.3 get? Three different answers are all in use:

```text
$ python demo_l03.py ranking
  sid | cid | grade | row_number | rank | dense_rank | ntile3
  3   | C4  | 1.0   | 1          | 1    | 1          | 1
  1   | C1  | 1.7   | 2          | 2    | 2          | 1
  3   | C5  | 1.7   | 3          | 2    | 2          | 1
  5   | C1  | 1.7   | 4          | 2    | 2          | 1
  7   | C5  | 1.7   | 5          | 2    | 2          | 1
  1   | C2  | 2.3   | 6          | 6    | 3          | 2
  2   | C1  | 2.3   | 7          | 6    | 3          | 2
  3   | C1  | 2.3   | 8          | 6    | 3          | 2
  7   | C4  | 2.3   | 9          | 6    | 3          | 2
  2   | C2  | 3.0   | 10         | 10   | 4          | 3
  4   | C4  | 3.7   | 11         | 11   | 5          | 3
  2   | C2  | 5.0   | 12         | 12   | 6          | 3
  4   | C1  | 5.0   | 13         | 12   | 6          | 3
```

`row_number` hands out 1, 2, 3, ... with no regard to ties (its order among equal rows is arbitrary unless you add a tie-break, as here with `sid, cid`). `rank` gives tied rows the same number and then *skips*: after four rows at rank 2 comes rank 6 (the position of the first row of the next group). `dense_rank` gives tied rows the same number and does not skip. `ntile(3)` cuts the sorted list into three groups of nearly equal size. The tempting wrong guess is "rank 3 for 2.3", the dense idea; the standard `rank` is the *competition* ranking (two silver medals, no bronze).

**Frames.** A frame answers "which rows does *this* row's calculation see?". It has a start and an end, and **three units** to measure them in: `ROWS` counts physical rows, `RANGE` counts by value of the sort key (and includes all **peers**, the rows that tie with the current one), `GROUPS` counts whole groups of peers. First the running count with the frame "from the start to the current row":

```text
$ python demo_l03.py frames
  sid | cid | grade | ROWS | RANGE
  3   | C4  | 1.0   | 1    | 1
  7   | C5  | 1.7   | 2    | 5
  3   | C5  | 1.7   | 3    | 5
  5   | C1  | 1.7   | 4    | 5
  1   | C1  | 1.7   | 5    | 5
  2   | C1  | 2.3   | 6    | 9
  1   | C2  | 2.3   | 7    | 9
  7   | C4  | 2.3   | 8    | 9
  3   | C1  | 2.3   | 9    | 9
  2   | C2  | 3.0   | 10   | 10
  4   | C4  | 3.7   | 11   | 11
  2   | C2  | 5.0   | 12   | 13
  4   | C1  | 5.0   | 13   | 13
```

The four 1.7 rows see 2, 3, 4, 5 under `ROWS` and all see 5 under `RANGE`. Under `ROWS` each row is a separate position, and the order among the four 1.7 rows is whatever the sort produced. Under `RANGE` a row sees *everything up to and including all its peers*, so equal rows get equal answers. **The default frame when you write `order by` is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`**, which surprises people who expected `ROWS`:

```text
  sid | cid | grade | sum, default frame | sum, ROWS (ties by sid, cid)
  3   | C4  | 1.0   | 1.0                | 1.0
  1   | C1  | 1.7   | 7.8                | 2.7
  3   | C5  | 1.7   | 7.8                | 4.4
  5   | C1  | 1.7   | 7.8                | 6.1
  7   | C5  | 1.7   | 7.8                | 7.8
  1   | C2  | 2.3   | 17.0               | 10.1
  ...
```

A "running total" with ties therefore jumps by the whole tie group at once unless you write `rows between unbounded preceding and current row` with a unique sort key. Now frames of the form "one step back":

```text
  sid | cid | grade | ROWS 1 | GROUPS 1 | RANGE 0.6
  3   | C4  | 1.0   | 1      | 1        | 1
  1   | C1  | 1.7   | 2      | 5        | 4
  3   | C5  | 1.7   | 2      | 5        | 4
  5   | C1  | 1.7   | 2      | 5        | 4
  7   | C5  | 1.7   | 2      | 5        | 4
  1   | C2  | 2.3   | 2      | 8        | 8
  ...
  2   | C2  | 3.0   | 2      | 5        | 1
  4   | C4  | 3.7   | 2      | 2        | 1
```

Read one row. For the first 1.7 row: `ROWS 1 PRECEDING` is this row and the single row before it (2 rows); `GROUPS 1 PRECEDING` is its whole peer group (4 rows) plus the whole previous group (the one 1.0 row), 5 rows; `RANGE 0.6 PRECEDING` is every row with grade from 1.1 up to 1.7 plus peers: the four 1.7 rows, but not the 1.0 (4 rows). For 3.0: `RANGE 0.6` covers 2.4 to 3.0, only itself (1 row), while `GROUPS 1` takes the 3.0 and the whole group before it (the four 2.3 rows), 5 rows. **In short:** `ROWS` is "this many rows", `RANGE` is "this far in value, ties included", `GROUPS` is "this many tie groups".

```mermaid
flowchart LR
    subgraph ROWS["ROWS 1 PRECEDING to CURRENT ROW (second 1.7 row)"]
        r1["1.7 first"] --> r2["1.7 current"]
    end
    subgraph GROUPS["GROUPS 1 PRECEDING to CURRENT ROW"]
        g0["1.0"] --> g1["1.7 x4 (all peers)"]
    end
    subgraph RANGE["RANGE 0.6 PRECEDING to CURRENT ROW"]
        v1["1.7 x4 (value in 1.1..1.7, all peers)"]
    end
```

**How to read this diagram.** Each box names a frame definition and the rows inside it for the same current row (a 1.7 exam). `ROWS` takes the current row and exactly one before it, splitting the tie group; `GROUPS` takes the full group of the current row and the whole group before it; `RANGE` takes everything whose value is in the interval and therefore the whole tie group again, but not the 1.0, which is 0.7 away. The thing to notice is that only `ROWS` can split a tie group; the other two always keep peers together.

**Running totals, `lag` and `lead`.** A running sum is a `sum` with the default or `ROWS` frame inside a partition: credits collected per student in the order of their enrolment term (ordering by `term, cid` is unique within a student):

```text
  sid | term  | cid | credits | running
  1   | 2023W | C1  | 4       | 4
  1   | 2024S | C2  | 5       | 9
  1   | 2024W | C3  | 5       | 14
  3   | 2022W | C4  | 6       | 6
  3   | 2023S | C5  | 6       | 12
  3   | 2023W | C1  | 4       | 16
```

`lag(x)` and `lead(x)` read the previous and next row's value inside the partition (NULL at the edge): the change from one exam to the next is `grade - lag(grade) over (partition by sid order by cid)`; a NULL grade (Ines, C3) makes both differences around it NULL.

**In short:** a window function computes per row over a frame of its partition; the frame's unit (`ROWS`, `RANGE`, `GROUPS`) decides what happens to ties, and the default frame is `RANGE`.

## 5. Patterns with windows: gaps and islands, top-N per group, and `LATERAL`

**Gaps and islands.** A site logs the days on which each user visited. Which are the longest streaks of consecutive days (islands), and on which days did the user stay away (gaps)? Think about what is constant inside a run of consecutive days: the day number goes up by 1 and so does the row number, so `day - row_number()` does not change. When a day is skipped the day number jumps and the difference changes. The difference is a label for the island:

```text
$ python demo_l03.py islands
visit(uid, day): user 1 came on days 1,2,3,5,6,9; user 2 on days 4,4,5 (a duplicate!)
gaps and islands: a run of consecutive days is an island.  day - row_number() is constant inside an island:
  select uid, day, row_number() over (partition by uid order by day) as rn,
                    day - row_number() over (partition by uid order by day) as grp
             from (select distinct uid, day from visit) v order by uid, day
  uid | day | rn | day - rn
  ----+-----+----+---------
  1   | 1   | 1  | 0
  1   | 2   | 2  | 0
  1   | 3   | 3  | 0
  1   | 5   | 4  | 1
  1   | 6   | 5  | 1
  1   | 9   | 6  | 3
  2   | 4   | 1  | 3
  2   | 5   | 2  | 3
the islands:
  uid | first | last | days
  ----+-------+------+-----
  1   | 1     | 3    | 3
  1   | 5     | 6    | 2
  1   | 9     | 9    | 1
  2   | 4     | 5    | 2
the gaps (with lag):
  uid | gap_start | gap_end
  ----+-----------+--------
  1   | 4         | 4
  1   | 7         | 8
without DISTINCT, user 2's duplicate day 4 gives row_number 1,2,3 for days 4,4,5: day - rn = 3,2,2 and the island splits wrongly:
  uid | first | last
  ----+-------+-----
  2   | 4     | 5
  2   | 4     | 4
```

Group by `(uid, day - rn)` and take `min(day)`, `max(day)`, `count(*)` to get the islands; use `lag(day)` and report `lag + 1` to `day - 1` wherever the difference exceeds 1 to get the gaps. The second half is the real lesson: the trick assumes **each day occurs once**. A duplicate row breaks the "day goes up by one when the row number does" rule, and the single island splits into two. Remove duplicates first (`select distinct`), or use `dense_rank` when the sort key can repeat.

**Top-N per group.** "The two best exams of each course." `LIMIT 2` cuts the whole result, not each course, so you need a ranking *per partition* and then a filter outside (windows cannot be filtered in `WHERE`):

```text
$ python demo_l03.py topn
the two best exams per course (by grade), row_number() with a tie-break:
  select cid, sid, grade from (
               select cid, sid, grade, row_number() over (partition by cid order by grade, sid) as rn
               from exam where grade is not null) t where rn <= 2 order by cid, rn
  cid | sid | grade
  ----+-----+------
  C1  | 1   | 1.7
  C1  | 5   | 1.7
  C2  | 1   | 2.3
  C2  | 2   | 3.0
  C4  | 3   | 1.0
  C4  | 7   | 2.3
  C5  | 3   | 1.7
  C5  | 7   | 1.7
the best exam per course with rank(): ties are all kept (C1 and C5 each have two 1.7):
  cid | sid | grade | rank
  ----+-----+-------+-----
  C1  | 1   | 1.7   | 1
  C1  | 5   | 1.7   | 1
  C2  | 1   | 2.3   | 1
  C4  | 3   | 1.0   | 1
  C5  | 3   | 1.7   | 1
  C5  | 7   | 1.7   | 1
the standard way to say it for one course: fetch first 1 row with ties:
  select sid, grade from exam where cid = 'C1' and grade is not null order by grade fetch first 1 row with ties
  sid | grade
  ----+------
  1   | 1.7
  5   | 1.7
```

The choice among `row_number`, `rank`, `dense_rank` is the choice of what to do with ties at the cut-off. `row_number` returns exactly N rows and picks among ties arbitrarily unless you add a tie-break; `rank` returns all tied rows, so more than N; `dense_rank <= 2` returns all rows of the two best *grades*. Decide first what the business question means.

**`LATERAL`: a subquery that may look left.** Normally a subquery in `FROM` cannot refer to the other tables of the same `FROM`. With `lateral` it can, like a correlated subquery that produces a *table*, so `limit` can be applied per outer row:

```text
$ python demo_l03.py lateral
top-2 per course with LATERAL: for every course, run a small LIMIT query that may refer to the course row
  select c.cid, t.sid, t.grade
             from course c cross join lateral (
                 select sid, grade from exam x where x.cid = c.cid and x.grade is not null order by grade, sid limit 2) t
             order by c.cid, t.grade, t.sid
  cid | sid | grade
  ----+-----+------
  C1  | 1   | 1.7
  C1  | 5   | 1.7
  C2  | 1   | 2.3
  C2  | 2   | 3.0
  C4  | 3   | 1.0
  C4  | 7   | 2.3
  C5  | 3   | 1.7
  C5  | 7   | 1.7
courses without exams vanish with CROSS JOIN LATERAL; LEFT JOIN LATERAL ... ON true keeps them:
  cid | sid  | grade
  ----+------+------
  C1  | 1    | 1.7
  C2  | 1    | 2.3
  C3  | NULL | NULL
  C4  | 3    | 1.0
  C5  | 3    | 1.7
  C6  | NULL | NULL
  C7  | NULL | NULL
the window version of the first query:
  rows: 8 (the same 8 rows as the first LATERAL query)
```

The result is the same 8 rows as the window version. The cross join drops C3, C6 and C7 (C3's only exam is ungraded); `left join lateral (...) on true` keeps them with NULLs, which is the outer-join rule of L02 again. When to use which: the window version reads the exam table once and is best when most groups are wanted; the lateral version runs the inner query once per outer row, which is the correlated loop of section 2 and wins when there are few outer rows and an index supports `where x.cid = c.cid order by grade limit N`.

**In short:** islands are runs with a constant `value - row_number`; top-N per group is a ranking window plus an outer filter, or a `LATERAL` with `limit`.

🔬 **Section Challenge — frames and patterns**

**Challenge 5 (Predict):** For the 13 graded exams, what does `sum(1) over (order by grade)` return for the two exams with grade 5.0, and what would it return with `rows between unbounded preceding and current row`?

**Challenge 6 (Choose):** You need "the number of exams within 0.3 grade points of this one, including itself". Which frame?

**Challenge 7 (Design):** Write the query for "for each student, the grade of the *previous* attempt of the same course and whether it improved". Which window?

**Challenge 8 (Debug):** A gaps-and-islands query returns an island that is too short for a user who visited twice on one day. Why, and what do you change?

<details><summary>Answer</summary>

5. Default frame (`RANGE`): both rows see all 13 rows, so 13 and 13. With `ROWS`: 12 and 13 (the order between the two tied rows is arbitrary, as in the table above).
6. `count(*) over (order by grade range between 0.3 preceding and 0.3 following)`. `ROWS` would count positions, `GROUPS` would count tie groups; only `RANGE` measures distance in grade.
7. `lag(grade) over (partition by sid, cid order by attempt)` gives the previous attempt's grade (NULL for the first attempt); compare `grade < lag(grade) over (...)` for improvement (lower is better). The partition is the pair `(sid, cid)`, because attempts of different courses must not see each other.
8. The duplicate row takes a row number but not a day, so `day - row_number()` changes inside the island and splits it. Deduplicate before numbering (`select distinct uid, day`), or number with `dense_rank() over (partition by uid order by day)`, which gives equal days equal numbers.

</details>

## 6. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| "more than one row returned by a subquery used as an expression" appears weeks after the query was written | A scalar subquery that was unique only by accident | `select ... group by ... having count(*) > 1` on the inner query | Make it structurally one row (aggregate, or `limit 1` with a unique order) |
| A report with a correlated subquery takes minutes | The inner query is repeated per outer row without a supporting index | `explain analyze`: loop counts such as `x1000` on the inner nodes (section 2) | Index the correlated column, or rewrite with one aggregation and a join |
| A recursive query runs until it is killed | `UNION ALL` over data with a cycle | Add `where depth < N`; look at the repeating rows | `UNION`, a depth limit, or the `CYCLE` clause |
| Running totals jump in blocks | Default frame is `RANGE`, which includes all peers | Compare with `rows between unbounded preceding and current row` | Explicit `ROWS` frame and a unique sort key |
| "Top 3 per group" returns 5 rows (or only 3 when ties matter) | `rank` keeps ties, `row_number` cuts them arbitrarily | Add a case with ties to the test data | Choose the function from the business meaning; add a tie-break |
| Islands split or merge incorrectly | Duplicate keys, or the ordering column is not the one whose gaps matter | Test with a duplicate row and a NULL | `select distinct` first, or `dense_rank` |
| Window function in `WHERE` raises an error | Windows are evaluated after `WHERE` | The error text of L02 section 1 | Wrap in a subquery or CTE and filter outside |
| `x > all (subquery)` returns nothing or everything | NULL in, or an empty subquery | Run the subquery alone and look for NULL and for zero rows | Filter NULL inside; handle the empty case on purpose |

## 7. Summary

- A subquery yields a value, a set or a table; always test it with zero rows, two rows and a NULL. `EXISTS` is never unknown.
- A correlated subquery is a loop over the outer rows; its cost is the loop count times the cost of one inner run. Decorrelate by aggregating for all keys and joining (left join plus `coalesce` for the empty case), or index the correlated column.
- A recursive CTE is a fixpoint iteration: a base rule, then a step rule on the working table until no new rows appear. `UNION` terminates on cycles; `UNION ALL` needs a depth limit or the `CYCLE` clause.
- A window function sees a frame of its partition for every row. `ROWS` counts rows, `RANGE` counts by value and keeps ties together, `GROUPS` counts tie groups; the default frame is `RANGE`.
- Gaps and islands use `value - row_number`; top-N per group uses a ranking window and an outer filter (or `LATERAL` with `limit`); ties decide which ranking function is right.

**Next:** L04 starts the design half of the course: how to turn a written requirement into tables, keys and constraints. Lab 2 is the practice for this lecture; [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md) covers L01 to L03.

## 8. Reading

- DSC Ch 4 *Intermediate SQL*, Ch 5 *Advanced SQL*; PG Ch 7 *Queries* (the syllabus lists the verified titles).
- Repository background, checked against this lecture's demos: [`08_SQL/08_Subqueries_CTEs.md`, section Reality Check](../../../../08_SQL/08_Subqueries_CTEs.md#reality-check) (its statements on CTE inlining, correlated subqueries and `NOT IN` were re-run in sections 1 and 2 above; one was corrected), [`08_SQL/09_Window_Functions.md`, section Running Totals and Moving Averages](../../../../08_SQL/09_Window_Functions.md#running-totals-and-moving-averages) (a note on the default frame was added after the check of section 4).
- Do next: [Lab 2](../labs/LAB2_Advanced_SQL.md), tasks t01-t10.
