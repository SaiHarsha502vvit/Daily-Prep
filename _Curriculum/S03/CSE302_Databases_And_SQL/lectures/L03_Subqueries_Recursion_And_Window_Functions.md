> **Navigation**: [← B3-DB syllabus](../README.md) · Week 3 · Previous: [L02](L02_SQL_Queries_Joins_Grouping_And_NULL.md) · Lab: [Lab 2](../labs/LAB2_Advanced_SQL.md) · Exercises: [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md) · Next: [L04](L04_Entity_Relationship_Design.md)

# L03 — SQL II: Subqueries, Recursion and Window Functions

| | |
| --- | --- |
| **Why this matters** | Choose a query form based on whether you need one result, a traversal, or a calculation that keeps every row. |
| **What you can do afterwards** | (1) choose between scalar, `EXISTS`, `IN` and `ANY`/`ALL` subqueries and predict their behaviour with NULL and empty sets; (2) explain what correlation means for evaluation, measure its cost in rows examined, and decorrelate a query by hand; (3) derive a recursive query from fixpoint iteration, trace its working table round by round, and say when `UNION` and `UNION ALL` terminate; (4) detect and handle cycles with a depth limit and with the `CYCLE` clause; (5) state exactly which rows a window frame contains under `ROWS`, `RANGE` and `GROUPS`, in the presence of ties; (6) solve ranking, running-total, gaps-and-islands and top-N-per-group problems with window functions, and with `LATERAL`. |
| **You need** | L01, L02 (the order in which a query is evaluated, NULL and unknown, ties in `ORDER BY`) |
| **Reading** | DSC Ch 4 *Intermediate SQL*, Ch 5 *Advanced SQL*; PG Ch 7 *Queries*. Repository background: [`08_SQL/08_Subqueries_CTEs.md`, section Reality Check](../../../../08_SQL/08_Subqueries_CTEs.md#reality-check) (its statements on CTE inlining, correlated subqueries and `NOT IN` were re-run in sections 5 to 11 below; one was corrected), [`08_SQL/09_Window_Functions.md`, section Running Totals and Moving Averages](../../../../08_SQL/09_Window_Functions.md#running-totals-and-moving-averages) (a note on the default frame was added after the check of section 28) |
| **Time and route** | Four sittings of about 90 minutes: sections 1–11, sections 12–19, sections 20–29, sections 30–35; then Lab 2. Sections 1–11 cover subqueries and plans. Sections 12–19 trace recursion. Sections 20–29 cover frames. Sections 30–35 apply them. Use Lab 2 for transfer. |
| **Verified on** | PostgreSQL 17.4 on the course's private server, Python 3.13. Every table and number below is printed by [`../labs/lab2/demo_l03.py`](../labs/lab2/demo_l03.py); the command to repeat it is given in each section. The data is the university of [L01 section 12](L01_Relational_Model_And_Algebra.md#12-what-is-a-table-exactly), apart from the few tables that a section creates itself. |

## Before you start

[L02](L02_SQL_Queries_Joins_Grouping_And_NULL.md) introduces grouping, duplicate handling and `NULL`. A correlated expression uses a value from the surrounding query.

## The big picture

**The whole lecture in five sentences.** A query may contain another query in parentheses, and what the inner one must return (a value, a list, a table) decides how NULL and emptiness behave. An inner query that mentions the outer row depends on that row. Repeated execution can be expensive, and the planner can sometimes rewrite the query into a join. A recursive query keeps applying one rule to the rows it found last time, until nothing new appears; that is the loop that plain algebra lacks. A window function looks at neighbouring rows without collapsing them, and the *frame* decides exactly which neighbours, ties included. With these four tools, ranking, running totals, streaks and "the best two of each group" become short queries.

```mermaid
flowchart LR
    A["Question on rows"] --> B["Subquery by shape"]
    A --> C["Traversal by rounds"]
    A --> D["Window by frame"]
```

**How to read this diagram.** Subqueries answer a nested question. Recursive terms add results over rounds. A window gives a calculation to a row that remains in the result.

---

# Part 1 — A query inside a query

## 1. Exams better than the average: write the inner query first

**The situation.** Which exams are better than the average? You need the average before you can compare, and the average is itself a query. Better means a smaller number: grade 1.0 is the best, 4.0 just passes (L01 section 12).

**Before.** The 14 exams (L01). Step 1 is to compute the average alone (`python demo_l03.py scalar`):

| count(grade) | sum(grade) | avg(grade) | rounded |
| --- | --- | --- | --- |
| 13 | 33.7 | 2.5923076923076923 | 2.5923 |

13 grades are known, their sum is 33.7, the average is 2.5923. (Ines's ungraded C3 exam is not in it: aggregates skip NULL, L02 section 18.)

**Step 2: use the number.** If we typed the number into the filter, we would write `where grade < 2.5923…`. SQL lets you put the query that computes the number in parentheses in the same place:

```sql
select sid, cid, grade from exam where grade < (select avg(grade) from exam)
```

For every exam row, the inner query gives the same number, and the comparison is evaluated:

| sid | cid | attempt | grade | grade < avg |
| --- | --- | --- | --- | --- |
| 1 | C1 | 1 | 1.7 | true |
| 1 | C2 | 1 | 2.3 | true |
| 1 | C3 | 1 | NULL | unknown |
| 2 | C1 | 1 | 2.3 | true |
| 2 | C2 | 1 | 5.0 | false |
| 2 | C2 | 2 | 3.0 | false |
| 3 | C1 | 1 | 2.3 | true |
| 3 | C4 | 1 | 1.0 | true |
| 3 | C5 | 1 | 1.7 | true |
| 4 | C1 | 1 | 5.0 | false |
| 4 | C4 | 1 | 3.7 | false |
| 5 | C1 | 1 | 1.7 | true |
| 7 | C4 | 1 | 2.3 | true |
| 7 | C5 | 1 | 1.7 | true |

**Step 3: keep the rows where it is true.** Nine rows. The ungraded exam is *unknown* and is dropped, as always:

| sid | cid | grade |
| --- | --- | --- |
| 1 | C1 | 1.7 |
| 1 | C2 | 2.3 |
| 2 | C1 | 2.3 |
| 3 | C1 | 2.3 |
| 3 | C4 | 1.0 |
| 3 | C5 | 1.7 |
| 5 | C1 | 1.7 |
| 7 | C4 | 2.3 |
| 7 | C5 | 1.7 |

**The name.** A query in parentheses that stands where one value is expected is a **scalar subquery**. The query in the parentheses is the *inner* query, the other the *outer* one.

**Do not mix these up.** "Better than the average" means a *smaller* number here. The query uses `<`, because the scale has 1.0 at the top.

## 2. What a scalar subquery must return: one row

A scalar subquery has to produce exactly one value. What if it does not?

**Zero rows.** The result is NULL, not an error. Look up each student's grade in C4, first attempt (the key `(sid, cid, attempt)` guarantees at most one row), `(select grade from exam x where x.sid = s.sid and x.cid = 'C4' and x.attempt = 1)`:

| sid | name | grade in C4, attempt 1 |
| --- | --- | --- |
| 1 | Ines | NULL |
| 2 | Jonas | NULL |
| 3 | Kira | 1.0 |
| 4 | Lukas | 3.7 |
| 5 | Mara | NULL |
| 6 | Nils | NULL |
| 7 | Olga | 2.3 |
| 8 | Pavel | NULL |

Ines, Jonas, Mara, Nils and Pavel did not take the C4 exam: the inner query found nothing, and the answer is NULL.

**Two rows or more.** Ask for the grade of each student, without saying which exam: `select name, (select grade from exam where sid = student.sid) from student`. How many exam rows does each student have?

| sid | name | exam rows |
| --- | --- | --- |
| 1 | Ines | 3 |
| 2 | Jonas | 3 |
| 3 | Kira | 3 |
| 4 | Lukas | 2 |
| 5 | Mara | 1 |
| 6 | Nils | 0 |
| 7 | Olga | 2 |
| 8 | Pavel | 0 |

Ines has three. The server answers:

```text
$ python demo_l03.py scalar
  ERROR: more than one row returned by a subquery used as an expression
```

**The danger.** The error is raised only when the data has two rows. A scalar subquery that is unique *by accident* works today and fails after the next insert. If you mean "one row", make that structurally true: an aggregate, a key as in the C4 example above, or `limit 1` with an `order by` that is unique.

**In short:** scalar subquery: one row gives the value, no row gives NULL, two rows give an error.

## 3. A subquery that returns a list: `IN`

**The situation.** Which students have a failed exam? First, the list of failed exams (`python demo_l03.py insets`):

| sid | cid | grade |
| --- | --- | --- |
| 2 | C2 | 5.0 |
| 4 | C1 | 5.0 |

The students involved are 2 and 4. A subquery can deliver such a list, and `IN` asks whether a value is in it:

```sql
select name from student where sid in (select sid from exam where grade > 4.0)
```

For each student, the test is "is my `sid` in the list (2, 4)?":

| sid | name | sid in (2, 4) | sid = any (2, 4) | failed exams of this student | exists |
| --- | --- | --- | --- | --- | --- |
| 1 | Ines | false | false | 0 | false |
| 2 | Jonas | true | true | 1 | true |
| 3 | Kira | false | false | 0 | false |
| 4 | Lukas | true | true | 1 | true |
| 5 | Mara | false | false | 0 | false |
| 6 | Nils | false | false | 0 | false |
| 7 | Olga | false | false | 0 | false |
| 8 | Pavel | false | false | 0 | false |

The second and fourth rows are true. Result: Jonas and Lukas.

## 4. `= ANY` and `EXISTS`: the same question in two other ways

**`= ANY`.** `sid = any (list)` means "equal to at least one of the list". It is the same as `IN`; the fourth column of the table above shows the same values. `IN` is `= ANY`.

**`EXISTS`.** This asks a different-looking question: for this student, *is there a failed exam row?* The inner query mentions the outer student (`x.sid = s.sid`), so by its meaning it is evaluated once for each student (section 8 explains this properly; the planner may find a cheaper way, section 11). Column 5 shows what the inner query finds for each student: 0 or 1 rows; column 6 is `exists`: true when there is at least one.

```sql
select name from student s where exists (select 1 from exam x where x.sid = s.sid and x.grade > 4.0)
```

What does `select 1` mean? `EXISTS` only asks whether the inner query returns *any row*, so what it selects does not matter. `select 1` is a habit.

The three forms give the same answer (`python demo_l03.py insets` prints it):

| Form | Result |
| --- | --- |
| `where exists (select 1 from exam x where x.sid = s.sid and x.grade > 4.0)` | Jonas, Lukas |
| `where sid in (select sid from exam where grade > 4.0)` | Jonas, Lukas |
| `where sid = any (select sid from exam where grade > 4.0)` | Jonas, Lukas |

**The difference.** `EXISTS` is *never unknown*: either a row exists or none does. That makes it the safe form of the anti-join (L02 sections 9 and 17).

## 5. `ALL`: an AND chain, an empty list, and a NULL

`x > all (list)` means "greater than every element of the list". Like `NOT IN` in L02, it is a chain of `AND`, and it has the same two traps.

**The situation.** Which exams are worse than *every* exam of student 1? Student 1's grades:

| cid | grade |
| --- | --- |
| C1 | 1.7 |
| C2 | 2.3 |
| C3 | NULL |

**Step 1: the chain.** `g > all (1.7, 2.3, NULL)` is `g > 1.7 AND g > 2.3 AND g > NULL`. Three sample values of `g`, with each factor (`python demo_l03.py allsteps`):

| g | g > 1.7 | g > 2.3 | g > NULL | g > all (the list with NULL) | g > all (NULL removed) |
| --- | --- | --- | --- | --- | --- |
| 1.0 | false | false | unknown | false | false |
| 2.0 | true | false | unknown | false | false |
| 5.0 | true | true | unknown | unknown | true |

The factor `g > NULL` is always unknown. By the rule of L02 section 13, an `AND` with a false is false, and an `AND` with only trues and an unknown is unknown. So **with a NULL in the list, `> all` is never true**. Run on the exams, the number of rows with `grade > all (the grades of student 1)` is 0.

**Step 2: take the NULL out.** Now it is `g > 1.7 AND g > 2.3`, and four exams pass:

| sid | cid | grade |
| --- | --- | --- |
| 2 | C2 | 5.0 |
| 2 | C2 | 3.0 |
| 4 | C1 | 5.0 |
| 4 | C4 | 3.7 |

**The second trap: an empty list.** An `AND` of nothing is true (there is no factor that could be false). So `> all` over an empty list is true for everything. Ask for courses with credits greater than all the credits of courses numbered C9, of which there are none:

| cid | credits | credits > all (empty list) |
| --- | --- | --- |
| C1 | 4 | true |
| C2 | 5 | true |
| C3 | 5 | true |
| C4 | 6 | true |
| C5 | 6 | true |
| C6 | 3 | true |
| C7 | 5 | true |

All 7 of 7 are true. It is the same fact as the empty divisor in L01 section 15: "for every element of the empty set" is always true.

**In short:** with `ALL`, one NULL in the list means never true, and an empty list means always true. Check both cases for every subquery you write.

## 6. Giving a subquery a name: the CTE

**The situation.** A subquery in the middle of a long query is hard to read. "Which students have passed at least three courses?" has two steps: first work out who passed what, then count. You want to write them in that order.

A **common table expression** (CTE) puts the first step at the top and gives it a name, with `with`:

```sql
with passed as (select distinct sid, cid from exam where grade <= 4.0)
select s.name, count(*) as passed_courses
from student s join passed p on p.sid = s.sid
group by s.name having count(*) >= 3
```

**Step 1: the CTE** `passed` (a table of 11 rows, one per student and passed course; `distinct` makes sure that a course passed twice would count once) (`python demo_l03.py ctesteps`):

| sid | cid |
| --- | --- |
| 1 | C1 |
| 1 | C2 |
| 2 | C1 |
| 2 | C2 |
| 3 | C1 |
| 3 | C4 |
| 3 | C5 |
| 4 | C4 |
| 5 | C1 |
| 7 | C4 |
| 7 | C5 |

**Step 2: the main query,** which uses `passed` like a table, groups it, before `having`:

| name | passed_courses |
| --- | --- |
| Ines | 2 |
| Jonas | 2 |
| Kira | 3 |
| Lukas | 1 |
| Mara | 1 |
| Olga | 2 |

**Step 3: `having count(*) >= 3`:**

| name | passed_courses |
| --- | --- |
| Kira | 3 |

Only Kira has passed three courses.

**What it is.** A CTE is first of all a naming device: the answer is the same as with the nested subquery. The next section asks whether it also changes the work.

## 7. Does a name cost anything? Inlined and materialised CTEs

**The situation.** Does the database compute the named result once and store it, or paste it into the main query and optimise the whole? Let us measure instead of guess. Table `x` has 5,000 rows and an index on `sid`. Ask for the exams of student 5, four ways (`python demo_l03.py ctemeasure`):

| written as | plan nodes | rows read from x |
| --- | --- | --- |
| subquery in FROM | Bitmap Heap Scan, Bitmap Index Scan | 5 |
| CTE, default | Bitmap Heap Scan, Bitmap Index Scan | 5 |
| CTE, MATERIALIZED | CTE Scan, Seq Scan | 5000 |
| CTE used twice, default | Aggregate, Seq Scan, Nested Loop, CTE Scan, CTE Scan | 5000 |

*Plan nodes* are the steps the database chose (L10 teaches you to read them); "rows read from x" is how many rows of `x` it had to look at.

- **Subquery in `FROM`** and **CTE, default**: the same plan, 5 rows read. The planner pasted the CTE into the main query (we say it **inlined** it), so the filter `sid = 5` could use the index.
- **CTE, `MATERIALIZED`:** the CTE is computed completely first (a `CTE Scan` on top, 5,000 rows read) and the filter runs afterwards. The same answer, for 1,000 times the reading.
- **CTE used twice:** a CTE that the main query uses twice is computed once and stored (the two `CTE Scan` nodes). That is the right choice when the work is expensive and wrong when only a few rows were needed.

The rule of thumb: a CTE is for readability. `materialized` and `not materialized` are switches to use when you have measured. (In PostgreSQL 11 and older every CTE was materialised; not verified here, this course's server runs 17.)

**In short:** a subquery produces a value, a list or a table. Check three cases for each one you write: it is empty, it has two rows, it contains NULL.

---

# Part 2 — Correlation: a subquery that looks at the outer row

## 8. The inner query that depends on the outer row: the first three rows

**The situation.** "For every student, the number of exams." Written with a subquery in the select list:

```sql
select s.sid, s.name, (select count(*) from exam x where x.sid = s.sid) as n from student s
```

**Look at the inner query.** It contains `s.sid`, a column of the *outer* query. On its own it makes no sense: which student? It is a different query for each student. This dependence is called **correlation**.

**Do it, row by row.** Read it as a loop: for each row of the outer table, put that row's `sid` into the inner query and run it. The first three rows (`python demo_l03.py corrsteps`):

| outer row: sid | name | inner query with the value filled in | exam rows (cid attempt) it finds | result |
| --- | --- | --- | --- | --- |
| 1 | Ines | select count(*) from exam where sid = 1 | C1 1, C2 1, C3 1 | 3 |
| 2 | Jonas | select count(*) from exam where sid = 2 | C1 1, C2 1, C2 2 | 3 |
| 3 | Kira | select count(*) from exam where sid = 3 | C1 1, C4 1, C5 1 | 3 |

For Ines (`sid` 1) the database runs `select count(*) from exam where sid = 1`, finds three exam rows and returns 3. Then it moves to Jonas and runs the inner query again, with 2. Then Kira. For all eight students:

| sid | name | n |
| --- | --- | --- |
| 1 | Ines | 3 |
| 2 | Jonas | 3 |
| 3 | Kira | 3 |
| 4 | Lukas | 2 |
| 5 | Mara | 1 |
| 6 | Nils | 0 |
| 7 | Olga | 2 |
| 8 | Pavel | 0 |

Eight students, eight runs of the inner query.

**What people mix up.** "A subquery in `WHERE` or `SELECT` runs once." Only a subquery that does *not* mention the outer row can run once. A correlated one runs once per outer row, at least by its meaning.

## 9. What correlation costs: count the repeats

**The situation.** Eight students are nothing. How bad is it with 1,000 students and 5,000 exam rows, and no index on `exam.sid`?

(An **index** is a separate, sorted list of the values of a column, with pointers to the rows. It lets the database jump to the rows with a given `sid` instead of reading the whole table. L08 builds one.)

**Guess first.** How many exam rows does the loop read in total? The tempting answer is 5,000, "once for each exam". The loop says otherwise: the inner query is run once *per student*, and without an index it reads **all** 5,000 rows each time.

**The arithmetic:** 1,000 runs × 5,000 rows = 5,000,000, plus the 1,000 student rows. The measurement (`python demo_l03.py corrcost`) says the same:

| query | plan nodes (x1000 = run 1000 times) | rows examined |
| --- | --- | --- |
| correlated, no index | Seq Scan, Aggregate x1000, Seq Scan x1000 | 5001000 |
| decorrelated by hand | Hash Join, Aggregate, Seq Scan, Hash, Seq Scan | 6000 |
| EXISTS (the planner decorrelates) | Hash Join, Seq Scan, Hash, Seq Scan | 6000 |
| correlated, with an index on x(sid) | Seq Scan, Aggregate x1000, Bitmap Heap Scan x1000, Bitmap Index Scan x1000 | 11000 |

First row: 5,001,000 rows examined. The `x1000` in the plan means the executor ran that part 1,000 times.

## 10. Decorrelation in three steps

**The idea.** Instead of "run the inner query for each student", compute the inner answer *for all students at once*, and then match. This rewrite is called **decorrelation**. We do it on the eight students (`python demo_l03.py corrsteps`):

**Step 1.** Replace the correlated column by a grouping. The inner query was `select count(*) … where x.sid = s.sid`. Compute it for every `sid` that occurs:

| sid | n |
| --- | --- |
| 1 | 3 |
| 2 | 3 |
| 3 | 3 |
| 4 | 2 |
| 5 | 1 |
| 7 | 2 |

**Step 2.** Join this table to the outer table on that column (`student s join (…) c on c.sid = s.sid`):

| sid | name | n |
| --- | --- | --- |
| 1 | Ines | 3 |
| 2 | Jonas | 3 |
| 3 | Kira | 3 |
| 4 | Lukas | 2 |
| 5 | Mara | 1 |
| 7 | Olga | 2 |

Six rows. Nils and Pavel are missing: they have no exams, so no pile was formed for them, and an inner join cannot find a partner.

**Step 3.** The correlated version returned 0 for them. To get that, use a **left** join and `coalesce(c.n, 0)`:

| sid | name | n |
| --- | --- | --- |
| 1 | Ines | 3 |
| 2 | Jonas | 3 |
| 3 | Kira | 3 |
| 4 | Lukas | 2 |
| 5 | Mara | 1 |
| 6 | Nils | 0 |
| 7 | Olga | 2 |
| 8 | Pavel | 0 |

This is the table of section 8. The demo confirms it (`same result as the correlated query: True`).

(For `sum` or `max` the empty answer is NULL, and the correlated version gives NULL as well, so no `coalesce` is needed.)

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

**How to read this diagram.** The top box is a loop: the arrow back from the inner query to the outer row shows that the inner scan is repeated per row. The bottom box has no loop: each table is scanned once, and the two streams meet in one join. The thing to notice is that both compute the same answer; they differ only in how often `x` is read.

The second row of the cost table: the decorrelated version reads 1,000 + 5,000 = 6,000 rows, **834 times fewer** than 5,001,000.

## 11. When the planner or an index does the work for you

Correlation is not always slow. Two cases from the cost table of section 9:

- **`EXISTS` and `IN`** subqueries are turned into joins by the planner itself (third row: 6,000 rows, a `Hash Join`, no `x1000`). A correlated *scalar* subquery in the select list is not, so there you have to decorrelate by hand.
- **With an index** on `x(sid)`, each of the 1,000 repetitions reads only about 5 rows: 1,000 × 5 + the 1,000 students = 11,000 rows (fourth row, `Bitmap Index Scan x1000`).

So correlation does not mean "slow". It means "the cost depends on how cheaply the inner query can be repeated". L08 builds that index; L10 teaches you to read these plans.

**In short:** a correlated subquery is a loop over the outer rows. Make the repeated part cheap with an index, or compute it once for all keys and join.

🔬 **Section Challenge — subqueries**

**Challenge 1 (Debug):** `select name from student where sid not in (select sid from enrolment)` is supposed to return Pavel. Does it, on the university data? Would it if `enrolment.sid` were allowed to be NULL?

**Challenge 2 (Design):** Rewrite "exams that are better than the average of their own course" as a correlated query and as a decorrelated one. Where does the correlation go? What happens to Ines's ungraded C3 exam?

<details><summary>Answer</summary>

**1.** Yes. `enrolment.sid` is part of the primary key, so it is never NULL; the subquery has no NULL, and `NOT IN` works. If the column allowed NULL, one NULL row would make the result empty (L02 section 17). The safe habit is `not exists`, whatever the schema says today.

**2.** Correlated: `select x.sid, x.cid from exam x where x.grade < (select avg(y.grade) from exam y where y.cid = x.cid)`. The correlation is `y.cid = x.cid`: the inner average depends on the course of the outer row. Decorrelated: compute `select cid, avg(grade) a from exam group by cid` once, join `exam` to it on `cid`, and filter `where x.grade < a`. Both return the same 8 rows (the demo checks it: `agree: True (8 rows)`; `python demo_l03.py corrsteps`). The correlated version, for each exam row (the table below), computes the average of the row's course:

| sid | cid | grade | average of the course | grade < average |
| --- | --- | --- | --- | --- |
| 1 | C1 | 1.7 | 2.600 | true |
| 2 | C1 | 2.3 | 2.600 | true |
| 3 | C1 | 2.3 | 2.600 | true |
| 4 | C1 | 5.0 | 2.600 | false |
| 5 | C1 | 1.7 | 2.600 | true |
| 1 | C2 | 2.3 | 3.433 | true |
| 2 | C2 | 5.0 | 3.433 | false |
| 2 | C2 | 3.0 | 3.433 | true |
| 1 | C3 | NULL | NULL | unknown |
| 3 | C4 | 1.0 | 2.333 | true |
| 4 | C4 | 3.7 | 2.333 | false |
| 7 | C4 | 2.3 | 2.333 | true |
| 3 | C5 | 1.7 | 1.700 | false |
| 7 | C5 | 1.7 | 1.700 | false |

Ines's C3 row: the average of C3 is NULL (its only grade is NULL), the comparison is unknown, and the row is dropped. The plan of the correlated version on the university data shows the loop count `x14`, one run of the inner query for each of the 14 exam rows.

</details>

---

# Part 3 — Recursion: "keep going until nothing new appears"

## 12. A question with no fixed number of joins

**The situation.** To take C7, which courses must you have completed, directly or indirectly? The table `prereq` lists direct requirements only (`python demo_l03.py rounds`):

| cid | req |
| --- | --- |
| C2 | C1 |
| C3 | C2 |
| C3 | C4 |
| C5 | C4 |
| C7 | C3 |
| C7 | C6 |

**By hand.** C7 requires C3 and C6. C3 requires C2 and C4. C2 requires C1. So C7 needs C1, C2, C3, C4 and C6. We found it in three steps, because the longest chain, C7 → C3 → C2 → C1, has three links.

**In SQL.** One join of `prereq` with itself finds the requirements of requirements: two links. Another join: three links. How many joins do you write? As many as the longest chain, and you do not know that without looking at the data. L01 section 19 showed that no fixed algebra expression can handle every chain. What we want is a loop.

## 13. The loop in words: a base rule and a step rule

Say what you know, in words:

> A pair (c, r), "c needs r", is an answer if **r is a direct requirement of c**, or if **(c, m) is an answer and r is a direct requirement of m**.

Two rules. The first needs no earlier answers: it is the **base rule**. The second uses the answers themselves: it is the **step rule**. To compute the answer:

1. Write down everything the base rule gives.
2. Apply the step rule to what you have, and add what is new.
3. Repeat step 2 until it adds nothing.

This procedure is called **fixpoint iteration**. Section 14 does it on the data.

## 14. The working table, round by round

The database keeps a **working table**: the rows found in the *last* round. Each round applies the step rule to the working table only. Let us run it by hand on `prereq`.

**Round 0: the base rule.** Every row of `prereq` is an answer. They are the result so far, and they are also the working table:

| cid | req |
| --- | --- |
| C2 | C1 |
| C3 | C2 |
| C3 | C4 |
| C5 | C4 |
| C7 | C3 |
| C7 | C6 |

**Round 1.** Take every row of the working table, and join it with the `prereq` rows whose `cid` is its `req`:

| working row (cid, req) | prereq rows with cid = req | pairs produced |
| --- | --- | --- |
| (C2, C1) | none | none |
| (C3, C2) | (C2, C1) | (C3, C1) |
| (C3, C4) | none | none |
| (C5, C4) | none | none |
| (C7, C3) | (C3, C2), (C3, C4) | (C7, C2), (C7, C4) |
| (C7, C6) | none | none |

(C3, C2) is joined with the `prereq` row (C2, C1) and gives the new pair (C3, C1): "C3 needs C2, C2 needs C1, so C3 needs C1". (C7, C3) is joined with two rows and gives two pairs. The other working rows find nothing. Three pairs are new, and they are the next working table:

| cid | req |
| --- | --- |
| C3 | C1 |
| C7 | C2 |
| C7 | C4 |

**Round 2.** Join the three new rows in the same way:

| working row (cid, req) | prereq rows with cid = req | pairs produced |
| --- | --- | --- |
| (C3, C1) | none | none |
| (C7, C2) | (C2, C1) | (C7, C1) |
| (C7, C4) | none | none |

Only (C7, C2) finds a partner, and its pair (C7, C1) is new:

| cid | req |
| --- | --- |
| C7 | C1 |

**Round 3.** The working table is the one row (C7, C1). C1 needs nothing, so:

| working row (cid, req) | prereq rows with cid = req | pairs produced |
| --- | --- | --- |
| (C7, C1) | none | none |

No pair is produced, so nothing is new. The next working table would be empty, and the loop stops. Here is the whole run in one table:

| round | working table | pairs produced | new rows | rows in the result |
| --- | --- | --- | --- | --- |
| 0 | (base rule) | 6 | 6 | 6 |
| 1 | 6 rows | 3 | 3 | 9 |
| 2 | 3 rows | 1 | 1 | 10 |
| 3 | 1 rows | 0 | 0 | 10 |

The result has 10 rows; the demo compares it with what the server's recursive query returns (`the server's recursive query returns 10 rows; the hand computation 10; equal: True`).

**Counting rounds.** The longest chain has three links. Round 0 found all chains of one link, round 1 those of two links, round 2 the chain of three links, and round 3 found nothing and ended the loop. So three rounds after the base: two that added rows and one that found nothing.

```mermaid
flowchart LR
    base["round 0: base rule gives 6 rows"] --> wt1["working table: 6 rows"]
    wt1 -->|"step rule"| n1["round 1: 3 new rows"]
    n1 -->|"step rule"| n2["round 2: 1 new row"]
    n2 -->|"step rule"| n3["round 3: 0 new rows"]
    n3 --> done["empty working table: stop, result has 10 rows"]
```

**How to read this diagram.** Each box is one round; the number is how many *new* rows that round contributed. The arrows say "feed these rows to the step rule". The first box uses the base rule; every later box uses only the step rule, applied to the previous box. The thing to notice is that the loop stops because a round contributes nothing, not because anyone counted the depth.

## 15. The same loop in SQL

The two rules, written as a recursive common table expression. `need(cid, req)` names the result and its two columns; `recursive` allows the second part to use `need` itself; `--` starts a comment:

```sql
with recursive need(cid, req) as (
    select cid, req from prereq                                   -- base rule
    union
    select n.cid, p.req from need n join prereq p on p.cid = n.req   -- step rule: uses `need` itself
)
select req from need where cid = 'C7' order by req
```

How the database runs it, in the words of section 14:

1. Run the base rule. Its rows go into the result and into the working table.
2. While the working table is not empty: run the step rule, in which `need` means *only the working table*. Drop the rows that are already in the result (that is what `UNION` does). Add the rest to the result, and let them be the new working table.

The result for C7:

| cid | req |
| --- | --- |
| C7 | C1 |
| C7 | C2 |
| C7 | C3 |
| C7 | C4 |
| C7 | C6 |

C1, C2, C3, C4 and C6, as we found by hand at the start of section 12.

## 16. Why the loop must stop

Treat the result as a set that only grows: the step rule adds rows and never removes any. The rows are pairs of courses, and there are only 7 × 7 = 49 possible pairs. A set that only grows inside a finite set cannot grow for ever. At some round nothing is new.

A **fixpoint** is a set that the step rule leaves unchanged (applying the rule adds nothing). The iteration reaches the smallest fixpoint that contains the base rows.

This is also why the recursive part may not use an aggregate or `NOT EXISTS` on the recursive table: those could remove or contradict earlier rows, and the argument "it only grows" would not hold.

## 17. Counting the steps with `UNION ALL`, and the diamond

**The situation.** We also want the *distance*: how many steps from C7 to each requirement. Carry a counter through the recursion:

```sql
with recursive need(req, depth) as (
    select req, 1 from prereq where cid = 'C7'
    union all
    select p.req, n.depth + 1 from need n join prereq p on p.cid = n.req
)
select req, depth from need order by depth, req
```

| req | depth |
| --- | --- |
| C3 | 1 |
| C6 | 1 |
| C2 | 2 |
| C4 | 2 |
| C1 | 3 |

C3 and C6 are one step away, C2 and C4 two, C1 three.

**What `UNION ALL` does differently.** It does not compare with earlier rows at all; it just appends every round. That is cheaper and keeps all paths. But its guarantee of termination is different: it stops only when the step rule *itself* yields no rows.

**A diamond.** What if there were two paths to the same course? Add one row, `insert into prereq values ('C7', 'C2')`: C7 now requires C2 directly, and also through C3. The same query:

| req | depth |
| --- | --- |
| C2 | 1 |
| C3 | 1 |
| C6 | 1 |
| C1 | 2 |
| C2 | 2 |
| C4 | 2 |
| C1 | 3 |

C2 appears twice (depth 1 and 2) and C1 twice (depth 2 and 3). With `UNION ALL` the query returns 7 rows for 5 different courses (`select distinct req` gives 5). With `union` instead of `union all` nothing changes, because `depth` is part of the row and the rows differ:

| req | depth |
| --- | --- |
| C2 | 1 |
| C3 | 1 |
| C6 | 1 |
| C1 | 2 |
| C2 | 2 |
| C4 | 2 |
| C1 | 3 |

So on a graph with several paths, `UNION ALL` returns one row per *path*. If you want one row per course, take `select distinct req` at the end, or keep the minimum depth with `group by`.

## 18. A cycle in the data

**The situation.** Somebody enters a data error: C1 requires C7. Now C7 needs C3, which needs C2, which needs C1, which needs C7. What does the recursion do? (`python demo_l03.py cyclesteps`)

With `UNION` (the version of section 15), round by round:

| round | pairs produced | new rows | rows in the result |
| --- | --- | --- | --- |
| 0 | 7 | 7 | 7 |
| 1 | 6 | 6 | 13 |
| 2 | 6 | 6 | 19 |
| 3 | 6 | 6 | 25 |
| 4 | 6 | 0 | 25 |

In rounds 1 to 3 six new pairs appear each time. In round 4 the step rule produces six pairs again, but all of them are already in the result. Nothing is new, the working table is empty, and the loop stops, with 25 rows (`final rows: 25`; 25 = 4 courses on the cycle × 6 courses each of them reaches, plus the one pair (C5, C4)).

With `UNION ALL`, nothing is dropped. The same pairs come back every fourth round, the working table never empties, and the statement runs until the timeout kills it:

```text
$ python demo_l03.py cyclesteps
UNION ALL with the cycle:
  ERROR: canceling statement due to statement timeout
```

The query asks for something that has no end, and the machine cannot know that. With a depth limit we can see what the iteration does. The requirements of C7, with `where n.depth < 8`:

| depth | req |
| --- | --- |
| 1 | C3 |
| 1 | C6 |
| 2 | C2 |
| 2 | C4 |
| 3 | C1 |
| 4 | C7 |
| 5 | C3 |
| 5 | C6 |
| 6 | C2 |
| 6 | C4 |
| 7 | C1 |
| 8 | C7 |

C3 and C6 at depth 1, and then the cycle: C7 itself at depth 4, C3 again at depth 5, and so on.

## 19. Two safeguards: a depth limit and the `CYCLE` clause

Always put a safeguard on recursion over data you do not control.

**Safeguard 1: a depth limit.** `where n.depth < 20` in the step rule, as in the table above. The query stops, but it may return repeated rows.

**Safeguard 2: `CYCLE`** (PostgreSQL 14 and later, the standard clause). It keeps the path of each row and marks a row when it returns to a place the path has already visited:

```sql
with recursive need(cid, req) as (
    select cid, req from prereq where cid = 'C7'
    union all
    select n.req, p.req from need n join prereq p on p.cid = n.req
) cycle req set is_cycle using path
select req, is_cycle, path from need order by array_length(path, 1), req
```

| req | is_cycle | path |
| --- | --- | --- |
| C3 | f | {(C3)} |
| C6 | f | {(C6)} |
| C2 | f | {(C3),(C2)} |
| C4 | f | {(C3),(C4)} |
| C1 | f | {(C3),(C2),(C1)} |
| C7 | f | {(C3),(C2),(C1),(C7)} |
| C3 | t | {(C3),(C2),(C1),(C7),(C3)} |
| C6 | f | {(C3),(C2),(C1),(C7),(C6)} |

Read the `path` column: for C1 it is `{(C3),(C2),(C1)}`: the route taken, from the first step to this row. In the row `C7 | f | {(C3),(C2),(C1),(C7)}` the cycle has been walked once and C7 is new on this path. In the next row `C3 | t | {(C3),(C2),(C1),(C7),(C3)}`, C3 is already on the path: `is_cycle` is true (`t`) and the recursion does not continue from this row. The other branch, `C6` with the path through C7, is a different path and goes on.

Unlike `UNION`, the path version keeps *which* path was found, which is what you want when the answer is a route (a bill of materials, a chain of managers) and not only a set.

**In short:** a recursive query is "base rule, then repeat the step rule on the new rows until nothing is new". `UNION` stops by itself on cycles; `UNION ALL` needs a depth limit or `CYCLE`.

🔬 **Section Challenge — recursion**

**Challenge 3 (Trace):** For `prereq` as in the university data, start the same recursion with the base rule `select cid, req from prereq where cid = 'C7'` and the step `select n.cid, p.req from need n join prereq p on p.cid = n.req` (`UNION`). List the working table in each round.

**Challenge 4 (Predict):** Why does the C7 query with `union all` and no cycle return C1 exactly once, and when would it return a course twice?

<details><summary>Answer</summary>

**3.** Round 0: (C7, C3), (C7, C6). Round 1: join with the `prereq` rows whose `cid` is C3 or C6: (C3, C2), (C3, C4) give (C7, C2), (C7, C4); C6 has no requirement. Round 2: from C2 and C4: (C2, C1) gives (C7, C1); C4 has none. Round 3: C1 has none, the working table is empty. Result: 5 pairs, one per required course.

**4.** Only one path leads to C1 (C7 → C3 → C2 → C1). If C7 also required C2 directly, C1 would be reached by two paths, and `union all` would return it twice, because it never compares with earlier rows (the table in section 17). `union` does not help when the rows carry a depth; `select distinct req` at the end removes the duplicate.

</details>

---

# Part 4 — Window functions: a row that can see its neighbours

## 20. Keeping the rows: `partition by` instead of `group by`

**The situation.** The registrar wants every exam, together with the number of exams in the same course. The number belongs to the *course*, but each *exam* should stay in the list.

**Try `group by`.** It makes one row per course (`python demo_l03.py windowintro`):

| cid | count(*) |
| --- | --- |
| C1 | 5 |
| C2 | 3 |
| C3 | 1 |
| C4 | 3 |
| C5 | 2 |

The exams are gone. 14 rows have become five. `group by` collapses.

**What we need** is a calculation that looks at other rows, but still returns *one row per input row*. That is a **window function**. It is written as an aggregate followed by `over (…)`:

```sql
select sid, cid, attempt, grade, count(*) over (partition by cid) from exam
```

| sid | cid | attempt | grade | exams in this course |
| --- | --- | --- | --- | --- |
| 1 | C1 | 1 | 1.7 | 5 |
| 2 | C1 | 1 | 2.3 | 5 |
| 3 | C1 | 1 | 2.3 | 5 |
| 4 | C1 | 1 | 5.0 | 5 |
| 5 | C1 | 1 | 1.7 | 5 |
| 1 | C2 | 1 | 2.3 | 3 |
| 2 | C2 | 1 | 5.0 | 3 |
| 2 | C2 | 2 | 3.0 | 3 |
| 1 | C3 | 1 | NULL | 1 |
| 3 | C4 | 1 | 1.0 | 3 |
| 4 | C4 | 1 | 3.7 | 3 |
| 7 | C4 | 1 | 2.3 | 3 |
| 3 | C5 | 1 | 1.7 | 2 |
| 7 | C5 | 1 | 1.7 | 2 |

Every exam kept its row, and next to it stands the number of rows of its course: 5 for every C1 row, 3 for C2, 1 for C3.

**The name.** `partition by cid` splits the rows into **partitions** (here one per course), as `group by` would, but nothing collapses. The function is calculated for each row, over the partition that row belongs to. If you write no `partition by`, the whole result is one partition.

## 21. Putting the rows in order inside the window

**The situation.** Not "how many exams does the course have", but "which exam of the course is this one, counting from the first"? A running count needs an order. That is the second part of the window, `order by`:

```sql
count(*) over (partition by cid order by sid, attempt)
```

| sid | cid | attempt | grade | running count in the course |
| --- | --- | --- | --- | --- |
| 1 | C1 | 1 | 1.7 | 1 |
| 2 | C1 | 1 | 2.3 | 2 |
| 3 | C1 | 1 | 2.3 | 3 |
| 4 | C1 | 1 | 5.0 | 4 |
| 5 | C1 | 1 | 1.7 | 5 |
| 1 | C2 | 1 | 2.3 | 1 |
| 2 | C2 | 1 | 5.0 | 2 |
| 2 | C2 | 2 | 3.0 | 3 |

Inside C1: 1, 2, 3, 4, 5; then C2 starts again at 1. The count at each row is the number of rows from the start of the partition up to this row. How does the function know which rows to count? By the third part of the window, the frame (section 23). First, where windows sit in the evaluation order of [L02 section 3](L02_SQL_Queries_Joins_Grouping_And_NULL.md#3-why-this-order-ask-what-each-clause-needs): after `WHERE`, `GROUP BY` and `HAVING`, before `DISTINCT` and `ORDER BY`. That is why you cannot filter on a window function in `WHERE` (L02), and must wrap the query (section 33).

## 22. Ranking: `row_number`, `rank`, `dense_rank`, `ntile`

**The situation.** Give every graded exam a rank, best grade first. Four exams have 1.7 and four have 2.3, so ties matter.

**Guess first.** One exam has 1.0, four have 1.7. What rank does the first 2.3 get? Two answers are in common use: 3 (count the different grades) and 6 (count the rows). The server (`python demo_l03.py rankingsteps`):

| sid | cid | grade | row_number | rank | dense_rank | ntile(3) |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | C4 | 1.0 | 1 | 1 | 1 | 1 |
| 1 | C1 | 1.7 | 2 | 2 | 2 | 1 |
| 3 | C5 | 1.7 | 3 | 2 | 2 | 1 |
| 5 | C1 | 1.7 | 4 | 2 | 2 | 1 |
| 7 | C5 | 1.7 | 5 | 2 | 2 | 1 |
| 1 | C2 | 2.3 | 6 | 6 | 3 | 2 |
| 2 | C1 | 2.3 | 7 | 6 | 3 | 2 |
| 3 | C1 | 2.3 | 8 | 6 | 3 | 2 |
| 7 | C4 | 2.3 | 9 | 6 | 3 | 2 |
| 2 | C2 | 3.0 | 10 | 10 | 4 | 3 |
| 4 | C4 | 3.7 | 11 | 11 | 5 | 3 |
| 2 | C2 | 5.0 | 12 | 12 | 6 | 3 |
| 4 | C1 | 5.0 | 13 | 12 | 6 | 3 |

The four columns, one by one:

- **`row_number`** hands out 1, 2, 3, … with no regard to ties. The order among equal rows is arbitrary unless you add a tie-break (here `sid, cid` in the `order by`).
- **`rank`** gives tied rows the same number, and then *skips*: after four rows at rank 2 comes rank 6.
- **`dense_rank`** gives tied rows the same number and does not skip.
- **`ntile(3)`** cuts the sorted list into three groups of nearly equal size: 5, 4 and 4 rows.

**Where do the numbers come from?** One row per distinct grade:

| grade | rows with this grade | rows with a smaller grade | 1 + rows with a smaller grade = rank | different grades up to this one = dense_rank |
| --- | --- | --- | --- | --- |
| 1.0 | 1 | 0 | 1 | 1 |
| 1.7 | 4 | 1 | 2 | 2 |
| 2.3 | 4 | 5 | 6 | 3 |
| 3.0 | 1 | 9 | 10 | 4 |
| 3.7 | 1 | 10 | 11 | 5 |
| 5.0 | 2 | 11 | 12 | 6 |

`rank` = 1 + the number of rows with a *smaller* grade. For 2.3 there are five such rows (the 1.0 and the four 1.7), so the rank is 6. `dense_rank` = the number of *different* grades up to this one: for 2.3 these are 1.0, 1.7, 2.3, so 3. Ntile buckets:

| bucket | rows |
| --- | --- |
| 1 | 5 |
| 2 | 4 |
| 3 | 4 |

**The tempting wrong guess** is "rank 3 for the 2.3". That is the dense idea. `rank` is the *competition* ranking: two silver medals, then no bronze, and the next athlete is fourth.

## 23. A frame: which rows may this row look at?

**The situation.** At the row of the second 1.7 exam, a window function has to decide which of the other rows it may use. `partition by` gave the group; `order by` gave the order; the **frame** says, for *each* row, which part of the ordered partition is in play. The frame has a start and an end, both relative to the current row. It slides along with the row.

We need rows in a fixed order, so that we can speak of "the row before". Here are the 13 graded exams, sorted by grade and then by `sid, cid`, each with its position (`python demo_l03.py framesteps`):

| pos | sid | cid | grade |
| --- | --- | --- | --- |
| 1 | 3 | C4 | 1.0 |
| 2 | 1 | C1 | 1.7 |
| 3 | 3 | C5 | 1.7 |
| 4 | 5 | C1 | 1.7 |
| 5 | 7 | C5 | 1.7 |
| 6 | 1 | C2 | 2.3 |
| 7 | 2 | C1 | 2.3 |
| 8 | 3 | C1 | 2.3 |
| 9 | 7 | C4 | 2.3 |
| 10 | 2 | C2 | 3.0 |
| 11 | 4 | C4 | 3.7 |
| 12 | 2 | C2 | 5.0 |
| 13 | 4 | C1 | 5.0 |

Besides a number, a boundary of the frame can be `unbounded preceding` (the first row of the partition) or `current row` (the row itself). Section 28 uses both.

**Three ways to measure the start and the end.** For the same words "1 preceding", there are three units:

- **`ROWS`** counts rows: "the one row before me".
- **`RANGE`** counts in *values* of the sort key: "every row whose grade is within 0.6 below mine".
- **`GROUPS`** counts groups of ties: "my group of equal grades, and the one group before it".

The word *group of ties* needs a name. Rows with equal sort key are **peers**. Here are the peer groups:

| group | grade | rows | positions |
| --- | --- | --- | --- |
| 1 | 1.0 | 1 | 1 |
| 2 | 1.7 | 4 | 2, 3, 4, 5 |
| 3 | 2.3 | 4 | 6, 7, 8, 9 |
| 4 | 3.0 | 1 | 10 |
| 5 | 3.7 | 1 | 11 |
| 6 | 5.0 | 2 | 12, 13 |

Six groups. `ROWS` ignores groups, `RANGE` and `GROUPS` never cut through one. We will draw all three for the same current row: position 3, the exam of student 3 in C5, grade 1.7.

## 24. `ROWS`: counting rows

`rows between 1 preceding and current row`: the current row and the one row before it. For position 3, the rows with positions 2 and 3:

| pos | sid | cid | grade |
| --- | --- | --- | --- |
| 2 | 1 | C1 | 1.7 |
| 3 | 3 | C5 | 1.7 |

Two rows, and `count(*)` over this frame is 2. Notice that positions 4 and 5, which have the same grade 1.7, are **not** in the frame. `ROWS` cuts through the group of ties.

That makes `ROWS` depend on the order of the tied rows, and `order by grade` alone does not fix it. We sorted by `grade, sid, cid`. If you sort only by `grade`, the server may hand out the four 1.7 rows in any order: the older demo (`python demo_l03.py frames`, which sorts by `grade` only) prints them as 7-C5, 3-C5, 5-C1, 1-C1, the reverse of the table above. Both are legal. With `ROWS`, add a tie-break to the `order by`.

## 25. `RANGE`: measuring in values

`range between 0.6 preceding and current row`: all rows whose grade is at least 0.6 below the current grade and not above it, *and all peers of the current row*. For the current grade 1.7: from 1.1 to 1.7.

| pos | sid | cid | grade |
| --- | --- | --- | --- |
| 2 | 1 | C1 | 1.7 |
| 3 | 3 | C5 | 1.7 |
| 4 | 5 | C1 | 1.7 |
| 5 | 7 | C5 | 1.7 |

Four rows, the four peers with grade 1.7. The row with grade 1.0 is 0.7 below, outside the 0.6. `RANGE` with a number needs exactly one numeric sort column, because it measures a distance.

Peers are always inside a `RANGE` frame. So equal rows get equal answers.

## 26. `GROUPS`: counting groups of ties

`groups between 1 preceding and current row`: the current row's whole peer group, and the whole group before it. For position 3 the group is the four 1.7 rows (group 2), the group before it is the single 1.0 row (group 1):

| pos | sid | cid | grade |
| --- | --- | --- | --- |
| 1 | 3 | C4 | 1.0 |
| 2 | 1 | C1 | 1.7 |
| 3 | 3 | C5 | 1.7 |
| 4 | 5 | C1 | 1.7 |
| 5 | 7 | C5 | 1.7 |

Five rows. `GROUPS` always keeps peers together, like `RANGE`, but its unit is the number of groups, not a distance.

## 27. The three frames side by side

The same current row, position 3, with all three frames in one table (`X` marks a row inside the frame):

| pos | sid | cid | grade | current row | ROWS 1 PRECEDING | GROUPS 1 PRECEDING | RANGE 0.6 PRECEDING |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 3 | C4 | 1.0 |  |  | X |  |
| 2 | 1 | C1 | 1.7 |  | X | X | X |
| 3 | 3 | C5 | 1.7 | current | X | X | X |
| 4 | 5 | C1 | 1.7 |  |  | X | X |
| 5 | 7 | C5 | 1.7 |  |  | X | X |
| 6 | 1 | C2 | 2.3 |  |  |  |  |
| 7 | 2 | C1 | 2.3 |  |  |  |  |
| 8 | 3 | C1 | 2.3 |  |  |  |  |
| 9 | 7 | C4 | 2.3 |  |  |  |  |
| 10 | 2 | C2 | 3.0 |  |  |  |  |
| 11 | 4 | C4 | 3.7 |  |  |  |  |
| 12 | 2 | C2 | 5.0 |  |  |  |  |
| 13 | 4 | C1 | 5.0 |  |  |  |  |

Sizes: ROWS 2, GROUPS 5, RANGE 4. Now a current row at the first 2.3 (position 6):

| pos | sid | cid | grade | current row | ROWS 1 PRECEDING | GROUPS 1 PRECEDING | RANGE 0.6 PRECEDING |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 3 | C4 | 1.0 |  |  |  |  |
| 2 | 1 | C1 | 1.7 |  |  | X | X |
| 3 | 3 | C5 | 1.7 |  |  | X | X |
| 4 | 5 | C1 | 1.7 |  |  | X | X |
| 5 | 7 | C5 | 1.7 |  | X | X | X |
| 6 | 1 | C2 | 2.3 | current | X | X | X |
| 7 | 2 | C1 | 2.3 |  |  | X | X |
| 8 | 3 | C1 | 2.3 |  |  | X | X |
| 9 | 7 | C4 | 2.3 |  |  | X | X |
| 10 | 2 | C2 | 3.0 |  |  |  |  |
| 11 | 4 | C4 | 3.7 |  |  |  |  |
| 12 | 2 | C2 | 5.0 |  |  |  |  |
| 13 | 4 | C1 | 5.0 |  |  |  |  |

`ROWS` takes position 5 (a 1.7) and itself, 2 rows. It does not see the other 2.3 rows, its own peers. `GROUPS` takes the 2.3 group and the 1.7 group: 4 + 4 = 8 rows. `RANGE` takes grades from 1.7 to 2.3, the same 8 rows. And at the exam with grade 3.0 (position 10):

| pos | sid | cid | grade | current row | ROWS 1 PRECEDING | GROUPS 1 PRECEDING | RANGE 0.6 PRECEDING |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 3 | C4 | 1.0 |  |  |  |  |
| 2 | 1 | C1 | 1.7 |  |  |  |  |
| 3 | 3 | C5 | 1.7 |  |  |  |  |
| 4 | 5 | C1 | 1.7 |  |  |  |  |
| 5 | 7 | C5 | 1.7 |  |  |  |  |
| 6 | 1 | C2 | 2.3 |  |  | X |  |
| 7 | 2 | C1 | 2.3 |  |  | X |  |
| 8 | 3 | C1 | 2.3 |  |  | X |  |
| 9 | 7 | C4 | 2.3 |  | X | X |  |
| 10 | 2 | C2 | 3.0 | current | X | X | X |
| 11 | 4 | C4 | 3.7 |  |  |  |  |
| 12 | 2 | C2 | 5.0 |  |  |  |  |
| 13 | 4 | C1 | 5.0 |  |  |  |  |

`ROWS`: positions 9 and 10 (two rows). `GROUPS`: the 2.3 group (four rows) and itself: 5 rows. `RANGE`: grades 2.4 to 3.0, only itself: 1 row. The size of all three frames for every row:

| pos | sid | cid | grade | ROWS 1 | GROUPS 1 | RANGE 0.6 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 3 | C4 | 1.0 | 1 | 1 | 1 |
| 2 | 1 | C1 | 1.7 | 2 | 5 | 4 |
| 3 | 3 | C5 | 1.7 | 2 | 5 | 4 |
| 4 | 5 | C1 | 1.7 | 2 | 5 | 4 |
| 5 | 7 | C5 | 1.7 | 2 | 5 | 4 |
| 6 | 1 | C2 | 2.3 | 2 | 8 | 8 |
| 7 | 2 | C1 | 2.3 | 2 | 8 | 8 |
| 8 | 3 | C1 | 2.3 | 2 | 8 | 8 |
| 9 | 7 | C4 | 2.3 | 2 | 8 | 8 |
| 10 | 2 | C2 | 3.0 | 2 | 5 | 1 |
| 11 | 4 | C4 | 3.7 | 2 | 2 | 1 |
| 12 | 2 | C2 | 5.0 | 2 | 3 | 2 |
| 13 | 4 | C1 | 5.0 | 2 | 3 | 2 |

```mermaid
flowchart LR
    subgraph ROWS["ROWS 1 PRECEDING to CURRENT ROW (position 3)"]
        r1["1.7 position 2"] --> r2["1.7 position 3, current"]
    end
    subgraph GROUPS["GROUPS 1 PRECEDING to CURRENT ROW"]
        g0["1.0"] --> g1["1.7 x4 (all peers)"]
    end
    subgraph RANGE["RANGE 0.6 PRECEDING to CURRENT ROW"]
        v1["1.7 x4 (value in 1.1..1.7, all peers)"]
    end
```

**How to read this diagram.** Each box names a frame definition and the rows inside it, for the same current row (a 1.7 exam). `ROWS` takes the current row and exactly one before it, which cuts the tie group. `GROUPS` takes the full group of the current row and the whole group before it. `RANGE` takes everything whose value is in the interval, so the whole tie group again, but not the 1.0, which is 0.7 away. The thing to notice is that only `ROWS` can cut through a tie group; the other two always keep peers together.

**In short:** `ROWS` is "this many rows", `RANGE` is "this far in value, ties included", `GROUPS` is "this many tie groups".

## 28. The default frame, and a running total that jumps

**The situation.** You write `sum(grade) over (order by grade)` and expect a running total, one row more at each step. What does the server do when you give *no* frame?

**The default.** When there is an `order by` and no frame, the frame is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`. Not `ROWS`. That surprises people. First the running *count* with both frames (`ROWS` sorted by `grade, sid, cid`, `RANGE` by `grade`):

| pos | sid | cid | grade | ROWS (order by grade, sid, cid) | RANGE (order by grade) |
| --- | --- | --- | --- | --- | --- |
| 1 | 3 | C4 | 1.0 | 1 | 1 |
| 2 | 1 | C1 | 1.7 | 2 | 5 |
| 3 | 3 | C5 | 1.7 | 3 | 5 |
| 4 | 5 | C1 | 1.7 | 4 | 5 |
| 5 | 7 | C5 | 1.7 | 5 | 5 |
| 6 | 1 | C2 | 2.3 | 6 | 9 |
| 7 | 2 | C1 | 2.3 | 7 | 9 |
| 8 | 3 | C1 | 2.3 | 8 | 9 |
| 9 | 7 | C4 | 2.3 | 9 | 9 |
| 10 | 2 | C2 | 3.0 | 10 | 10 |
| 11 | 4 | C4 | 3.7 | 11 | 11 |
| 12 | 2 | C2 | 5.0 | 12 | 13 |
| 13 | 4 | C1 | 5.0 | 13 | 13 |

The four 1.7 rows: under `ROWS` they count 2, 3, 4, 5; under `RANGE` each of them sees *everything up to and including all its peers*, so all four see 5. A running count that moves in jumps.

**With a sum,** the jump is the whole tie group at once (grades up to 2.3):

| pos | sid | cid | grade | sum, default frame | sum, ROWS |
| --- | --- | --- | --- | --- | --- |
| 1 | 3 | C4 | 1.0 | 1.0 | 1.0 |
| 2 | 1 | C1 | 1.7 | 7.8 | 2.7 |
| 3 | 3 | C5 | 1.7 | 7.8 | 4.4 |
| 4 | 5 | C1 | 1.7 | 7.8 | 6.1 |
| 5 | 7 | C5 | 1.7 | 7.8 | 7.8 |
| 6 | 1 | C2 | 2.3 | 17.0 | 10.1 |
| 7 | 2 | C1 | 2.3 | 17.0 | 12.4 |
| 8 | 3 | C1 | 2.3 | 17.0 | 14.7 |
| 9 | 7 | C4 | 2.3 | 17.0 | 17.0 |

The four 1.7 rows all show 7.8 under the default frame, a balance that never existed after any single row. The explicit `ROWS` frame with a unique sort key (`order by grade, sid, cid rows between unbounded preceding and current row`) counts them one by one: 2.7, 4.4, 6.1, 7.8.

**The repair, run on the same data:** that is the last column. Rule: a running total needs `rows between unbounded preceding and current row` and a sort key that is unique.

## 29. Running totals per partition, `lag` and `lead`

**A running sum inside each partition.** Credits collected by each student in the order of their enrolment term. Ordering by `term, cid` is unique within a student (`python demo_l03.py runningsteps`):

| sid | term | cid | credits | running |
| --- | --- | --- | --- | --- |
| 1 | 2023W | C1 | 4 | 4 |
| 1 | 2024S | C2 | 5 | 9 |
| 1 | 2024W | C3 | 5 | 14 |
| 3 | 2022W | C4 | 6 | 6 |
| 3 | 2023S | C5 | 6 | 12 |
| 3 | 2023W | C1 | 4 | 16 |

Student 1: 4, 4 + 5 = 9, 9 + 5 = 14. At student 3 the sum starts again at 6: that is `partition by`.

**`lag` and `lead`** read the value of the previous and the next row inside the partition (NULL at the edge). The change from one exam to the next is `grade - lag(grade) over (partition by sid order by cid, attempt)`:

| sid | cid | grade | prev | change |
| --- | --- | --- | --- | --- |
| 1 | C1 | 1.7 | NULL | NULL |
| 1 | C2 | 2.3 | 1.7 | 0.6 |
| 1 | C3 | NULL | 2.3 | NULL |
| 3 | C1 | 2.3 | NULL | NULL |
| 3 | C4 | 1.0 | 2.3 | -1.3 |
| 3 | C5 | 1.7 | 1.0 | 0.7 |

Ines (student 1): her C2 grade is 0.6 higher than the C1 grade before it (worse; lower is better). A NULL grade makes both differences around it NULL: for C3 the grade is NULL, so its own `change` is NULL, and the change of a row *after* it would be NULL too, because it would subtract the NULL. `lead` looks forwards:

| sid | cid | grade | next |
| --- | --- | --- | --- |
| 1 | C1 | 1.7 | 2.3 |
| 1 | C2 | 2.3 | NULL |
| 1 | C3 | NULL | NULL |

**In short:** a window function computes a value for each row over a frame of its partition; the unit of the frame decides what happens to ties, and the default frame is `RANGE`.

---

# Part 5 — Patterns that use windows

## 30. Islands: streaks of consecutive days

**The situation.** A site logs the days on which each user visited. Which are the longest streaks of consecutive days? Such a streak is called an **island**. The table `visit(uid, day)` (`python demo_l03.py islandsteps`):

| uid | day |
| --- | --- |
| 1 | 1 |
| 1 | 2 |
| 1 | 3 |
| 1 | 5 |
| 1 | 6 |
| 1 | 9 |
| 2 | 4 |
| 2 | 4 |
| 2 | 5 |

User 2 appears twice on day 4. Keep that in mind; it breaks something in section 32. First the normal case.

**The idea.** What stays the same along a run of consecutive days? The day number goes up by 1 from row to row, and so does the row number. So `day − row_number` does not change inside a run. When a day is skipped, the day number jumps by more than 1 and the difference grows. The difference is a *label* for the island.

**Step 1.** Remove duplicate rows, `select distinct uid, day`:

| uid | day |
| --- | --- |
| 1 | 1 |
| 1 | 2 |
| 1 | 3 |
| 1 | 5 |
| 1 | 6 |
| 1 | 9 |
| 2 | 4 |
| 2 | 5 |

**Step 2.** Number the rows inside each user, in the order of the days, `row_number() over (partition by uid order by day)`:

| uid | day | rn |
| --- | --- | --- |
| 1 | 1 | 1 |
| 1 | 2 | 2 |
| 1 | 3 | 3 |
| 1 | 5 | 4 |
| 1 | 6 | 5 |
| 1 | 9 | 6 |
| 2 | 4 | 1 |
| 2 | 5 | 2 |

**Step 3.** Subtract: `day - rn`:

| uid | day | rn | day - rn |
| --- | --- | --- | --- |
| 1 | 1 | 1 | 0 |
| 1 | 2 | 2 | 0 |
| 1 | 3 | 3 | 0 |
| 1 | 5 | 4 | 1 |
| 1 | 6 | 5 | 1 |
| 1 | 9 | 6 | 3 |
| 2 | 4 | 1 | 3 |
| 2 | 5 | 2 | 3 |

User 1: days 1, 2, 3 have the label 0; days 5, 6 have 1; day 9 has 3. Each label is one island. (User 2's days 4 and 5 have the same label 3, which happens to equal user 1's label for day 9, but the partition by user keeps the two apart.)

**Step 4.** Group by `uid` and the label, and take the first day, the last day and the count:

| uid | day - rn | first | last | days |
| --- | --- | --- | --- | --- |
| 1 | 0 | 1 | 3 | 3 |
| 1 | 1 | 5 | 6 | 2 |
| 1 | 3 | 9 | 9 | 1 |
| 2 | 3 | 4 | 5 | 2 |

Four islands. User 1 has streaks of 3, 2 and 1 days; user 2 has one of 2 days.

## 31. Gaps: the days in between

**The situation.** Now the opposite: on which days did the user stay away? A gap starts the day after the last visit before it, and ends the day before the next visit. So each row needs to know the day of the row before it, which is `lag`:

| uid | day | prev |
| --- | --- | --- |
| 1 | 1 | NULL |
| 1 | 2 | 1 |
| 1 | 3 | 2 |
| 1 | 5 | 3 |
| 1 | 6 | 5 |
| 1 | 9 | 6 |
| 2 | 4 | NULL |
| 2 | 5 | 4 |

**Step.** Keep only the rows where the jump `day - prev` is greater than 1. Then the gap is `prev + 1` to `day - 1`:

| uid | gap start | gap end | day - prev |
| --- | --- | --- | --- |
| 1 | 4 | 4 | 2 |
| 1 | 7 | 8 | 3 |

User 1 stayed away on day 4, and on days 7 and 8. The first row of each user has `prev` NULL: `NULL` is unknown, so the filter drops it, which is what we want (a first visit is not the end of a gap).

## 32. A duplicate breaks the trick

User 2 visited twice on day 4. Skip the `distinct` and number the raw rows:

| uid | day | rn | day - rn |
| --- | --- | --- | --- |
| 2 | 4 | 1 | 3 |
| 2 | 4 | 2 | 2 |
| 2 | 5 | 3 | 2 |

The duplicate takes a row number but not a day, so `day - rn` changes from 3 to 2 *inside* the island, and the island splits in two:

| uid | first | last |
| --- | --- | --- |
| 2 | 4 | 5 |
| 2 | 4 | 4 |

**The trick assumes each day occurs once.** Two repairs:

1. Remove duplicates first (`select distinct uid, day`), as in the steps above.
2. Number with `dense_rank() over (partition by uid order by day)`, which gives equal days the same number. The island is then right, but the plain `count(*)` counts the duplicate:

| uid | first | last | count(*) | count(distinct day) |
| --- | --- | --- | --- | --- |
| 2 | 4 | 5 | 3 | 2 |

`first` and `last` are right (4 to 5), `count(*)` says 3 days, and the correct number of days is `count(distinct day)`, 2. So `dense_rank` repairs the boundaries, not the count.

## 33. Top-N per group, step by step

**The situation.** "The two best exams of each course." `limit 2` cuts the whole result, not each course. What we need is a ranking *inside each course*, and then a cut.

**Step 1: number the exams inside each course,** best first. The tie-break is the key of the row, `sid, attempt` (within a course, a student and an attempt identify one exam):

| cid | sid | attempt | grade | rn |
| --- | --- | --- | --- | --- |
| C1 | 1 | 1 | 1.7 | 1 |
| C1 | 5 | 1 | 1.7 | 2 |
| C1 | 2 | 1 | 2.3 | 3 |
| C1 | 3 | 1 | 2.3 | 4 |
| C1 | 4 | 1 | 5.0 | 5 |
| C2 | 1 | 1 | 2.3 | 1 |
| C2 | 2 | 2 | 3.0 | 2 |
| C2 | 2 | 1 | 5.0 | 3 |
| C4 | 3 | 1 | 1.0 | 1 |
| C4 | 7 | 1 | 2.3 | 2 |
| C4 | 4 | 1 | 3.7 | 3 |
| C5 | 3 | 1 | 1.7 | 1 |
| C5 | 7 | 1 | 1.7 | 2 |

**Step 2: keep the rows with `rn <= 2`.** The obvious attempt `where row_number() over (…) <= 2` fails:

```text
$ python demo_l03.py topnsteps
  ERROR: window functions are not allowed in WHERE
```

The window is computed after `WHERE` (section 21), so `WHERE` cannot see the number. The fix is to **wrap** the query: the number becomes a column of a subquery in `FROM` (which needs a name; here `t`), and the outer `WHERE` can filter on it:

```sql
select cid, sid, grade from (
    select cid, sid, attempt, grade,
           row_number() over (partition by cid order by grade, sid, attempt) as rn
    from exam where grade is not null) t
where rn <= 2
```

| cid | sid | grade |
| --- | --- | --- |
| C1 | 1 | 1.7 |
| C1 | 5 | 1.7 |
| C2 | 1 | 2.3 |
| C2 | 2 | 3.0 |
| C4 | 3 | 1.0 |
| C4 | 7 | 2.3 |
| C5 | 3 | 1.7 |
| C5 | 7 | 1.7 |

Eight rows: two for C1, C2, C4 and C5 each. C3 has no graded exam and does not appear.

## 34. Which ranking function? Ties at the cut

At the cut-off there may be ties, and the three ranking functions of section 22 treat them differently. Take course C1, whose grades are 1.7, 1.7, 2.3, 2.3, 5.0:

| sid | grade | row_number | rank | dense_rank |
| --- | --- | --- | --- | --- |
| 1 | 1.7 | 1 | 1 | 1 |
| 5 | 1.7 | 2 | 1 | 1 |
| 2 | 2.3 | 3 | 3 | 2 |
| 3 | 2.3 | 4 | 3 | 2 |
| 4 | 5.0 | 5 | 5 | 3 |

Filtering on each, over all four courses together:

| filter | rows returned |
| --- | --- |
| row_number <= 1 | 4 |
| rank <= 1 | 6 |
| row_number <= 2 | 8 |
| rank <= 2 | 8 |
| dense_rank <= 2 | 10 |

- `row_number <= 1` returns exactly one row per course (4), and picks among tied rows by your tie-break.
- `rank <= 1` returns every tied best row: 6 rows for 4 courses, because C1 and C5 each have two 1.7.
- `dense_rank <= 2` returns every row of the two best *grades*: 10 rows.

The choice among them is the choice of what to do with ties at the cut-off. Decide what the business question means first.

The best exam per course with `rank() <= 1`:

| cid | sid | grade | rank |
| --- | --- | --- | --- |
| C1 | 1 | 1.7 | 1 |
| C1 | 5 | 1.7 | 1 |
| C2 | 1 | 2.3 | 1 |
| C4 | 3 | 1.0 | 1 |
| C5 | 3 | 1.7 | 1 |
| C5 | 7 | 1.7 | 1 |

There is also a standard clause for one course: `fetch first 1 row with ties`:

| sid | grade |
| --- | --- |
| 1 | 1.7 |
| 5 | 1.7 |

## 35. `LATERAL`: a subquery that may look left

**The situation.** Section 33 ranked *all* exams and then threw most of them away. Is there a way to ask the "best two" for each course directly? A subquery in `FROM` normally cannot mention the other tables of the same `FROM`. With the keyword `lateral` it can, like a correlated subquery that produces a *table*. Then `limit` can be applied per outer row.

**Do it for one course.** For `c.cid = 'C1'`, the inner query is:

| sid | grade |
| --- | --- |
| 1 | 1.7 |
| 5 | 1.7 |

**For every course.** `cross join lateral` runs this inner query once for each row of `course`, and puts each course next to what its inner query returned:

```sql
select c.cid, t.sid, t.grade
from course c cross join lateral (
    select sid, grade from exam x
    where x.cid = c.cid and x.grade is not null order by grade, sid, attempt limit 2) t
```

| cid | sid | grade |
| --- | --- | --- |
| C1 | 1 | 1.7 |
| C1 | 5 | 1.7 |
| C2 | 1 | 2.3 |
| C2 | 2 | 3.0 |
| C4 | 3 | 1.0 |
| C4 | 7 | 2.3 |
| C5 | 3 | 1.7 |
| C5 | 7 | 1.7 |

The same eight rows as the window version (the demo checks: `the window version returns the same rows as the cross join lateral version: True`). C3, C6 and C7 do not appear: a cross join with an empty table gives nothing.

**Keeping the courses without a result.** `left join lateral (…) on true` is the outer join of L02 again (`on true` because the matching is already done inside the inner query, so the join condition has nothing left to say):

| cid | sid | grade |
| --- | --- | --- |
| C1 | 1 | 1.7 |
| C2 | 1 | 2.3 |
| C3 | NULL | NULL |
| C4 | 3 | 1.0 |
| C5 | 3 | 1.7 |
| C6 | NULL | NULL |
| C7 | NULL | NULL |

**When to use which.** The window version reads the exam table once, and is best when most groups are wanted. The lateral version runs the inner query once per outer row, which is the correlated loop of section 8, and wins when there are few outer rows and an index supports `where x.cid = c.cid order by grade limit N`.

**In short:** islands are runs with a constant `value − row_number`. Top-N per group is a ranking window plus an outer filter, or a `LATERAL` with `limit`.

🔬 **Section Challenge — frames and patterns**

**Challenge 5 (Predict):** For the 13 graded exams, what does `sum(1) over (order by grade)` return for the two exams with grade 5.0, and what would it return with `rows between unbounded preceding and current row`?

**Challenge 6 (Choose):** You need "the number of exams within 0.3 grade points of this one, including itself". Which frame?

**Challenge 7 (Design):** Write the query for "for each student, the grade of the *previous* attempt of the same course, and whether it improved". Which window? What does it return on the university data?

**Challenge 8 (Debug):** A gaps-and-islands query returns an island that is too short for a user who visited twice on one day. Why, and what do you change? What does `dense_rank` still get wrong?

<details><summary>Answer</summary>

**5.** Default frame (`RANGE`): both rows see all 13 rows, so 13 and 13 (the table `running` of section 28). With `ROWS`: 12 and 13; which of the two rows gets the 12 is arbitrary (the same table).

**6.** `count(*) over (order by grade range between 0.3 preceding and 0.3 following)`. `ROWS` would count positions, `GROUPS` would count tie groups; only `RANGE` measures a distance in grade points.

**7.** `lag(grade) over (partition by sid, cid order by attempt)` gives the previous attempt's grade (NULL for the first attempt). `grade < prev` means improved (lower is better). The partition is the pair `(sid, cid)`, because attempts at different courses must not see each other. On the university data only Jonas has a second attempt:

| sid | cid | attempt | grade | previous grade | verdict |
| --- | --- | --- | --- | --- | --- |
| 2 | C2 | 2 | 3.0 | 5.0 | improved |

**8.** The duplicate row takes a row number but not a day, so `day - row_number()` changes inside the island and splits it (section 32). Deduplicate before numbering (`select distinct uid, day`), or number with `dense_rank() over (partition by uid order by day)`. The second repair gets the boundaries right but not the length: `count(*)` counts 3 rows for 2 days, so count `count(distinct day)`.

</details>

## 36. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| "more than one row returned by a subquery used as an expression" appears weeks after the query was written | A scalar subquery that was unique only by accident | `select … group by … having count(*) > 1` on the inner query | Make it structurally one row (aggregate, or `limit 1` with a unique order) |
| A report with a correlated subquery takes minutes | The inner query is repeated per outer row without a supporting index | `explain analyze`: loop counts such as `x1000` on the inner nodes (section 9) | Index the correlated column, or rewrite with one aggregation and a join |
| A recursive query runs until it is killed | `UNION ALL` over data with a cycle | Add `where depth < N`; look at the repeating rows | `UNION`, a depth limit, or the `CYCLE` clause |
| A recursive query returns a course several times | Several paths lead to it, and `UNION ALL` keeps every path | Compare `count(*)` with `count(distinct …)` | `select distinct`, or aggregate the depth |
| Running totals jump in blocks | The default frame is `RANGE`, which includes all peers | Compare with `rows between unbounded preceding and current row` | An explicit `ROWS` frame and a unique sort key |
| "Top 3 per group" returns 5 rows (or only 3 when ties matter) | `rank` keeps ties, `row_number` cuts them arbitrarily | Add a case with ties to the test data | Choose the function from the business meaning; add a tie-break |
| Islands split or merge incorrectly | Duplicate keys, or the ordering column is not the one whose gaps matter | Test with a duplicate row and a NULL | `select distinct` first (or `dense_rank` with `count(distinct …)`) |
| Window function in `WHERE` raises an error | Windows are evaluated after `WHERE` | The error text, and L02 section 3 | Wrap in a subquery or CTE and filter outside |
| `x > all (subquery)` returns nothing or everything | NULL in the list, or an empty list | Run the subquery alone and look for NULL and for zero rows | Filter NULL inside; handle the empty case on purpose |

## 37. The lecture on one page

- **Subqueries.** A subquery yields a value, a list or a table; always test it with zero rows, two rows and a NULL. `EXISTS` is never unknown.
- **Correlation.** A correlated subquery is a loop over the outer rows; its cost is the loop count times the cost of one inner run. Decorrelate by aggregating for all keys and joining (left join plus `coalesce` for the empty case), or index the correlated column.
- **Recursion.** A recursive CTE is a fixpoint iteration: a base rule, then a step rule on the working table until no new rows appear. `UNION` terminates on cycles; `UNION ALL` needs a depth limit or the `CYCLE` clause.
- **Windows.** A window function sees a frame of its partition for every row. `ROWS` counts rows, `RANGE` counts by value and keeps ties together, `GROUPS` counts tie groups; the default frame is `RANGE`.
- **Patterns.** Islands use `value − row_number`; top-N per group uses a ranking window and an outer filter (or `LATERAL` with `limit`); ties decide which ranking function is right.

**Can you explain it?** Close the page and tell somebody, or the wall: What is a correlated subquery, and why is it run once per outer row? Why does the recursion of section 14 stop after three rounds, and what would a cycle in the data do to `UNION` and to `UNION ALL`? For the exam in position 3, which rows are in the frame under `ROWS 1 PRECEDING`, under `GROUPS 1 PRECEDING` and under `RANGE 0.6 PRECEDING`? If you get stuck on one, go back to that section. If not, do [Lab 2](../labs/LAB2_Advanced_SQL.md), tasks t01–t10.

**Next:** [L04](L04_Entity_Relationship_Design.md) starts the design half of the course: how to turn a written requirement into tables, keys and constraints. Lab 2 is the practice for this lecture; [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md) covers L01 to L03.

## Common misconceptions

A window's ordering does not order the final output. The final query needs its own `ORDER BY`. A window frame can include peers that share its ordering key.

## Key terms

An anchor seeds recursion. A partition groups rows for a window. A frame selects which nearby rows take part for the current row.

## Self-test

Predict the result before opening the answers.

1. What happens in PostgreSQL if a scalar subquery returns two rows?
2. What value does a scalar subquery yield for zero rows?
3. A recursive query reaches B by two paths and carries B as its only column. What does `UNION` change?
4. Does an aggregate window remove individual payment rows?
5. Two payments share the ordering key. What distinguishes their running totals when you want to advance one row at a time?
6. A top-two report should include every row tied at the second position. Which ranking tool fits?

<details><summary>Worked answers</summary>

1. The query errors because the scalar position can receive at most one row.
2. `NULL`.
3. It removes duplicate B rows before they can expand the working set again.
4. No. Each retained payment row receives a window result.
5. Use a unique tie-breaker and an explicit `ROWS` frame.
6. Use `RANK()` and filter to rank at most two. `ROW_NUMBER()` selects exactly two at most.

</details>

## Reading

- DSC Ch 4 *Intermediate SQL*, Ch 5 *Advanced SQL*; PG Ch 7 *Queries* (the syllabus lists the verified titles).
- Repository background, checked against this lecture's demos: [`08_SQL/08_Subqueries_CTEs.md`, section Reality Check](../../../../08_SQL/08_Subqueries_CTEs.md#reality-check) (its statements on CTE inlining, correlated subqueries and `NOT IN` were re-run in sections 5 to 11; one was corrected), [`08_SQL/09_Window_Functions.md`, section Running Totals and Moving Averages](../../../../08_SQL/09_Window_Functions.md#running-totals-and-moving-averages) (a note on the default frame was added after the check of section 28).
- Do next: [Lab 2](../labs/LAB2_Advanced_SQL.md), tasks t01–t10.
