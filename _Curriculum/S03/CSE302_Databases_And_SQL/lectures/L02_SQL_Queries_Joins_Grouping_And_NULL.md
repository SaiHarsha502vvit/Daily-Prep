> **Navigation**: [← B3-DB syllabus](../README.md) · Week 2 · Previous: [L01](L01_Relational_Model_And_Algebra.md) · Lab: [Lab 1](../labs/LAB1_SQL_Queries.md) · Exercises: [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md) · Next: [L03](L03_Subqueries_Recursion_And_Window_Functions.md)

# L02 — SQL I: Queries, Joins, Grouping and NULL

| | |
| --- | --- |
| **Why this matters** | Trace the query before running it so a missing match or a duplicate does not silently change your totals. |
| **What you can do afterwards** | (1) say in which order a `SELECT` is evaluated, derive that order from what each clause needs, and use it to explain which names are visible where; (2) choose between inner and outer joins, and say what a condition in `ON` versus `WHERE` does to an outer join; (3) fill in the truth tables of three-valued logic and predict its effect on `WHERE`, `CHECK`, `NOT IN`, aggregates, `UNIQUE` and `DISTINCT`; (4) recognise fan-out after a join to two child tables, and repair the query in at least two ways; (5) state the multiplicity rules of `UNION`, `INTERSECT`, `EXCEPT` with and without `ALL`; (6) write `ORDER BY` so that the result is deterministic, and page through a changing table without skipping or repeating rows. |
| **You need** | L01 (tables, keys, NULL, the join and the outer join, why the system may reorder a query), B1-PROG |
| **Reading** | DSC Ch 3 *Introduction to SQL*; PG Ch 7 *Queries*. Repository background: [`08_SQL/01_Foundations_Database_Basics.md`, section SQL Query Execution Order](../../../../08_SQL/01_Foundations_Database_Basics.md#-sql-query-execution-order--the-most-critical-mental-model) (its claims about aliases, `WHERE` and `HAVING` were re-run in sections 1 to 4 below) |
| **Time and route** | Three sittings of about 90 minutes: Parts 1 and 2 (sections 1–11), Parts 3 and 4 (sections 12–27), Part 5 (sections 28–35); then Lab 1. Sections 1–11 cover clauses and joins. Sections 12–27 cover `NULL` and fan-out. Sections 28–37 cover set operations and paging. Finish with Lab 1. |
| **Verified on** | PostgreSQL 17.4 on the course's private server, Python 3.13. Every table and number below is printed by [`../labs/lab1/demo_l02.py`](../labs/lab1/demo_l02.py); the command to repeat it is given in each section. The data is the university of [L01 section 12](L01_Relational_Model_And_Algebra.md#12-what-is-a-table-exactly): `student` (8 rows), `course` (7), `professor` (4), `enrolment` (16), `exam` (14), `prereq` (6). |

## Before you start

[L01](L01_Relational_Model_And_Algebra.md) introduces keys, joins and the difference between relations and SQL results that can contain duplicates.

## The big picture

**The whole lecture in five sentences.** To predict a query's result, follow the logical order of its clauses. Each stage takes the result of the previous stage. The planner can choose a different physical order when the result stays the same. That is why a condition in `ON` and the same condition in `WHERE` can give different answers for an outer join. A comparison with NULL is neither true nor false, and five everyday situations (a filter, a `CHECK`, `NOT IN`, an average, a `UNIQUE` column) each treat that third answer differently. Joining a parent to two child tables multiplies rows, and the numbers that come out look plausible and are wrong. Finally, sorting ties and paging through a table that changes are two places where "it worked yesterday" is an accident.

```mermaid
flowchart LR
    A["Input tables"] --> B["Join and filter"]
    B --> C["Group and count"]
    C --> D["Ordered rows"]
```

**How to read this diagram.** Follow the joined rows into the filter and then the grouping step. Pause wherever one input row produces several result rows.

---

# Part 1 — The order in which a query is carried out

## 1. A query that PostgreSQL refuses

**The situation.** The registrar wants every course whose credits, doubled, exceed 8. You give the doubled number a name, `double` (the name after `as` is called an **alias**), and use that name in the filter. The alias is right there, two words to the left of where you use it.

```sql
select credits * 2 as double from course where double > 8
```

**Guess before you run it.** Does PostgreSQL accept this? Run `python demo_l02.py order`:

```text
$ python demo_l02.py order
  ERROR: column "double" does not exist
```

Refused. The name was defined in the same query, so why does the server claim it does not exist?

**The tempting guess** is that SQL reads like a program, from top to bottom, and that a name introduced earlier on the page can be used later. For SQL that is wrong, because the *written* order of a query has nothing to do with the order in which the work is *done*. The written order was chosen so that the query reads like English: "select this from that where…".

The same name does work somewhere else. Put it in `ORDER BY`, and the server accepts it (`select cid, credits * 2 as double from course order by double desc, cid limit 3`):

| cid | double |
| --- | --- |
| C4 | 12 |
| C5 | 12 |
| C2 | 10 |

So `WHERE` cannot see the name, and `ORDER BY` can. The next three sections find out why, by looking at what a query actually does.

## 2. Follow one query through every stage

**The situation.** Which courses have at least three passing exams? Passing means a grade of 4.0 or better. For each such course we want its title and the number of passes, the course with the most passes first.

```sql
select c.title, count(*) as passes
from exam e join course c on c.cid = e.cid
where e.grade <= 4.0
group by c.title
having count(*) >= 3
order by passes desc, c.title
```

A few words about the notation. `exam e` gives the table `exam` the short name `e` (and `course c` the name `c`), so that `e.grade` means "the column `grade` of `e`". `count(*)` is an **aggregate**: it counts the rows of a group, and you will see in stage 3 what a group is. `as passes` names the output column.

We will not run this in one go. We will stop after every clause and look at the table it hands on (`python demo_l02.py stages` prints every table of this section).

**Stage 1: `FROM … JOIN`.** Put `exam` and `course` together, so that every exam row also knows its course title. This is the join of L01. The result has one row per exam:

| sid | cid | attempt | grade | title |
| --- | --- | --- | --- | --- |
| 1 | C1 | 1 | 1.7 | Programming |
| 1 | C2 | 1 | 2.3 | Data Structures |
| 1 | C3 | 1 | NULL | Databases |
| 2 | C1 | 1 | 2.3 | Programming |
| 2 | C2 | 1 | 5.0 | Data Structures |
| 2 | C2 | 2 | 3.0 | Data Structures |
| 3 | C1 | 1 | 2.3 | Programming |
| 3 | C4 | 1 | 1.0 | Linear Algebra |
| 3 | C5 | 1 | 1.7 | Analysis |
| 4 | C1 | 1 | 5.0 | Programming |
| 4 | C4 | 1 | 3.7 | Linear Algebra |
| 5 | C1 | 1 | 1.7 | Programming |
| 7 | C4 | 1 | 2.3 | Linear Algebra |
| 7 | C5 | 1 | 1.7 | Analysis |

14 rows, as many as `exam` had, because every exam belongs to exactly one course.

**Stage 2: `WHERE`.** Now the filter looks at the rows one by one and keeps those for which the condition is **true**. Three rows do not pass:

| sid | cid | attempt | grade | title | grade <= 4.0 |
| --- | --- | --- | --- | --- | --- |
| 1 | C3 | 1 | NULL | Databases | unknown |
| 2 | C2 | 1 | 5.0 | Data Structures | false |
| 4 | C1 | 1 | 5.0 | Programming | false |

Ines's C3 exam has no grade yet, so `NULL <= 4.0` is not true (it is *unknown*, section 12); the two 5.0 are failures. Eleven rows are left:

| sid | cid | attempt | grade | title |
| --- | --- | --- | --- | --- |
| 1 | C1 | 1 | 1.7 | Programming |
| 1 | C2 | 1 | 2.3 | Data Structures |
| 2 | C1 | 1 | 2.3 | Programming |
| 2 | C2 | 2 | 3.0 | Data Structures |
| 3 | C1 | 1 | 2.3 | Programming |
| 3 | C4 | 1 | 1.0 | Linear Algebra |
| 3 | C5 | 1 | 1.7 | Analysis |
| 4 | C4 | 1 | 3.7 | Linear Algebra |
| 5 | C1 | 1 | 1.7 | Programming |
| 7 | C4 | 1 | 2.3 | Linear Algebra |
| 7 | C5 | 1 | 1.7 | Analysis |

**Stage 3: `GROUP BY title`.** Rows with the same title are put into one pile, and from now on the table has one row *per pile*. The middle column shows what is inside each pile:

| title | rows (sid, grade) in the group | count(*) |
| --- | --- | --- |
| Analysis | (3, 1.7) (7, 1.7) | 2 |
| Data Structures | (1, 2.3) (2, 3.0) | 2 |
| Linear Algebra | (3, 1.0) (4, 3.7) (7, 2.3) | 3 |
| Programming | (1, 1.7) (2, 2.3) (3, 2.3) (5, 1.7) | 4 |

Eleven rows have become four. Notice what happened to the columns: `sid` and `grade` no longer have one value per row, they have *several* per pile. Only the grouping column `title` still has exactly one value.

**Stage 4: `HAVING`.** `HAVING` is a filter like `WHERE`, but it asks its question of each pile, not of each row. The question here is "does the pile have at least three rows?":

| title | count(*) | count(*) >= 3 |
| --- | --- | --- |
| Analysis | 2 | drop |
| Data Structures | 2 | drop |
| Linear Algebra | 3 | keep |
| Programming | 4 | keep |

Two piles are dropped, two remain.

**Stage 5: `SELECT`.** Only now are the output columns computed, from what is left. This is the moment the name `passes` is born. Nothing promises an order yet; the table below happens to come out by title:

| title | passes |
| --- | --- |
| Linear Algebra | 3 |
| Programming | 4 |

**Stage 6: `ORDER BY`.** The rows are sorted, here by `passes` in descending order, and that is the answer:

| title | passes |
| --- | --- |
| Programming | 4 |
| Linear Algebra | 3 |

The demo also confirms that these six stages give exactly what the full query returns (`same as the full query: True`).

**The name.** The order in which the clauses do their work is called the **logical order of evaluation**:

| Stage | Clause | What it does to the table |
| --- | --- | --- |
| 1 | `FROM`, `JOIN` | builds the rows (14) |
| 2 | `WHERE` | throws away rows (11 left) |
| 3 | `GROUP BY` | turns rows into piles (4 rows) |
| 4 | `HAVING` | throws away piles (2 left) |
| 5 | `SELECT` | computes the output columns |
| 6 | `ORDER BY`, then `LIMIT` | sorts, then cuts |

**An everyday comparison.** An assembly line: each station gets the box from the previous station, does one job to it, and passes it on. Nobody at station 4 can use something that only station 5 makes. Where the picture stops being true: the real system (the *optimiser*, L10) is free to rearrange the stations, as long as the box that comes out at the end is the same. The logical order defines the *meaning*; it does not say what the machine does.

**In short:** a query is a row of tables; each clause takes the table before it and hands on a new one.

## 3. Why this order? Ask what each clause needs

The order of section 2 is not a rule somebody invented. You can work it out, by asking of each clause: *what does it need before it can do its job?*

| Clause | What it needs | So it cannot use |
| --- | --- | --- |
| `FROM` | only the tables | anything computed later |
| `WHERE` | the values of **one row** | an aggregate (needs many rows), an alias (not computed yet) |
| `GROUP BY` | the rows that survived `WHERE` | |
| `HAVING` | the piles | a single row's column, unless it is a grouping column |
| `SELECT` | the piles, or the rows if there is no grouping | |
| `ORDER BY` | the output of `SELECT` | nothing: aliases exist now |

Each "cannot" is an error message you can provoke. These are the three that beginners meet first (`python demo_l02.py order`):

| You write | Server answer | Why |
| --- | --- | --- |
| `where count(*) > 1` | `aggregate functions are not allowed in WHERE` | `WHERE` works on one row; a count needs a pile, and the piles do not exist before stage 3 |
| `select cid, grade … group by cid` | `column "exam.grade" must appear in the GROUP BY clause or be used in an aggregate function` | after stage 3 the pile of C1 holds five grades; which one should the single output row show? The server refuses to pick |
| `where rank() over (order by grade) = 1` | `window functions are not allowed in WHERE` | a window function (L03) looks at the other rows next to this one, so it needs the rows that are left after stage 4 |

The first row also explains the puzzle of section 1: `double` is computed in `SELECT`, and `WHERE` runs before it. When `WHERE` works, the name does not exist yet. `ORDER BY` runs after `SELECT`, so there the name exists.

```mermaid
flowchart LR
    f["1 FROM + JOIN: build rows"] --> w["2 WHERE: filter rows"]
    w --> g["3 GROUP BY: form piles"]
    g --> h["4 HAVING: filter piles"]
    h --> win["5 window functions (L03)"]
    win --> s["6 SELECT: compute output columns, aliases are born here"]
    s --> d["7 DISTINCT"]
    d --> o["8 ORDER BY: aliases usable"]
    o --> l["9 LIMIT and OFFSET"]
```

**How to read this diagram.** Each box is one logical step, and the arrow says which step feeds which. Anything a step needs must come from a box to its left. The thing to notice is the box "SELECT": everything to its left (`WHERE`, `GROUP BY`, `HAVING`) cannot see aliases, and everything to its right (`ORDER BY`) can. The diagram has nine boxes and section 2 had six stages, so the numbers differ: window functions, `DISTINCT` and `LIMIT` were not needed there.

**Do not mix these up.** The logical order is not the order in which the machine works. The optimiser may run the steps in any order that gives the same table at the end. That is exactly the freedom that [L01 sections 16 and 17](L01_Relational_Model_And_Algebra.md#16-same-answer-different-amount-of-work) earned for it. The logical order is the order in which you must *think*.

## 4. `WHERE` for rows, `HAVING` for piles

**The situation.** Which courses have at least *two* passing exams? One condition is about a row ("this exam is a pass"), one is about a pile ("this pile has two rows or more"). Which clause takes which?

Take course C2 and follow it. It has three exam rows (`python demo_l02.py stages`):

| sid | cid | attempt | grade | grade <= 4.0 |
| --- | --- | --- | --- | --- |
| 1 | C2 | 1 | 2.3 | true |
| 2 | C2 | 1 | 5.0 | false |
| 2 | C2 | 2 | 3.0 | true |

`WHERE grade <= 4.0` removes the 5.0 row. The pile for C2 then has two rows, and `HAVING count(*) >= 2` looks at the pile and keeps it. Run for all courses (`select cid, count(*) n from exam where grade <= 4.0 group by cid having count(*) >= 2`):

| cid | n |
| --- | --- |
| C1 | 4 |
| C2 | 2 |
| C4 | 3 |
| C5 | 2 |

**Now swap the two conditions**, and the server tells you why each belongs where it is. First `having grade <= 4.0`, then `where count(*) >= 2` (`python demo_l02.py stages`):

```text
$ python demo_l02.py stages
  ERROR: column "exam.grade" must appear in the GROUP BY clause or be used in an aggregate function
  ERROR: aggregate functions are not allowed in WHERE
```

At the `HAVING` stage the table has piles, and a pile has many grades. At the `WHERE` stage there are no piles yet, so nothing can be counted.

**In short:** `WHERE` asks about one row, `HAVING` about one pile, and a name given in `SELECT` exists only after both.

---

# Part 2 — Joins, and the two places where a condition can live

## 5. Four joins on the same two tables

**The situation.** List each course with its professor. Two things are special in our data: course C6 (Logic) has no professor yet (`pid` is NULL), and professor Ilves teaches nothing. What should the list do with them?

That is the difference between the four joins of L01, now written in SQL. Here is every row any of them can produce, taken from the **full join** (`python demo_l02.py jointables`). The last three columns say whether the row survives in each kind:

| cid | title | course.pid | professor.pid | name | inner | left | right |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | Programming | 1 | 1 | Kern | yes | yes | yes |
| C2 | Data Structures | 1 | 1 | Kern | yes | yes | yes |
| C3 | Databases | 2 | 2 | Lund | yes | yes | yes |
| C4 | Linear Algebra | 3 | 3 | Wu | yes | yes | yes |
| C5 | Analysis | 3 | 3 | Wu | yes | yes | yes |
| C6 | Logic | NULL | NULL | NULL | no | yes | no |
| C7 | Compilers | 2 | 2 | Lund | yes | yes | yes |
| NULL | NULL | NULL | 4 | Ilves | no | no | yes |

- `join` (the **inner** join) keeps the rows where both sides exist: column *inner*.
- `left join` keeps every row of the left table, `course`; a missing partner is filled with NULL: column *left*.
- `right join` does the same for the right table, `professor`: column *right*.
- `full join` keeps everything: 8 rows.

The server's counts agree with the columns:

```text
$ python demo_l02.py jointables
  course join       professor: 6 rows
  course left join  professor: 7 rows
  course right join professor: 7 rows
  course full join  professor: 8 rows
```

**Why this matters.** An inner join drops C6 and Ilves *without a warning*. If you count courses afterwards, you are one off, and nothing tells you so (L01 section 14).

## 6. A condition in `ON`: follow every student

**The situation.** The registrar asks for "every student with their passing exams, including students who have none". The words *every student* mean that no student may disappear. That is a left join with `student` on the left. The only open question is where the condition "passing" is written. First: in `ON`.

```sql
select s.sid, e.cid from student s left join exam e on e.sid = s.sid and e.grade <= 4.0
```

**Before.** Eight students, 14 exams (L01 section 12).

**Do it, student by student.** `ON` is the rule that says *which pairs match*. For each student, the join looks for exam rows that satisfy the whole `ON` condition: the same student **and** a passing grade. If it finds some, the student appears once per match. If it finds none, the student still appears once, next to a row of NULLs (`python demo_l02.py onwhere`):

| sid | name | exams that satisfy the ON condition | rows in the result |
| --- | --- | --- | --- |
| 1 | Ines | C1 1.7, C2 2.3 | 2 |
| 2 | Jonas | C1 2.3, C2 3.0 | 2 |
| 3 | Kira | C1 2.3, C4 1.0, C5 1.7 | 3 |
| 4 | Lukas | C4 3.7 | 1 |
| 5 | Mara | C1 1.7 | 1 |
| 6 | Nils | (none) | 1 |
| 7 | Olga | C4 2.3, C5 1.7 | 2 |
| 8 | Pavel | (none) | 1 |

Nils and Pavel have no match, but each still gets one row. Lukas has two exams, but only the C4 exam matches, so Lukas gets one row; his failed C1 exam is not in the result.

**After.** Adding up the last column gives 2 + 2 + 3 + 1 + 1 + 1 + 2 + 1 = 13 rows:

| sid | name | cid | grade |
| --- | --- | --- | --- |
| 1 | Ines | C1 | 1.7 |
| 1 | Ines | C2 | 2.3 |
| 2 | Jonas | C1 | 2.3 |
| 2 | Jonas | C2 | 3.0 |
| 3 | Kira | C1 | 2.3 |
| 3 | Kira | C4 | 1.0 |
| 3 | Kira | C5 | 1.7 |
| 4 | Lukas | C4 | 3.7 |
| 5 | Mara | C1 | 1.7 |
| 6 | Nils | NULL | NULL |
| 7 | Olga | C4 | 2.3 |
| 7 | Olga | C5 | 1.7 |
| 8 | Pavel | NULL | NULL |

13 rows, and all 8 students are there. The two rows with NULL are called **padded rows**: the join made them up so that the student would not be lost.

## 7. The same condition in `WHERE`: follow Pavel

Now write the same words differently:

```sql
select s.sid, e.cid from student s left join exam e on e.sid = s.sid where e.grade <= 4.0
```

The `ON` is now only `e.sid = s.sid`, and the passing test has moved to `WHERE`. By the logical order of section 2, the join (stage 1) is finished before `WHERE` (stage 2) starts.

**Stage 1: the join, without any condition on the grade.** Every student with each of their exams, and a padded row for each student without any. The last column is the value of the test that `WHERE` is going to apply:

| sid | name | cid | attempt | grade | grade <= 4.0 |
| --- | --- | --- | --- | --- | --- |
| 1 | Ines | C1 | 1 | 1.7 | true |
| 1 | Ines | C2 | 1 | 2.3 | true |
| 1 | Ines | C3 | 1 | NULL | unknown |
| 2 | Jonas | C1 | 1 | 2.3 | true |
| 2 | Jonas | C2 | 1 | 5.0 | false |
| 2 | Jonas | C2 | 2 | 3.0 | true |
| 3 | Kira | C1 | 1 | 2.3 | true |
| 3 | Kira | C4 | 1 | 1.0 | true |
| 3 | Kira | C5 | 1 | 1.7 | true |
| 4 | Lukas | C1 | 1 | 5.0 | false |
| 4 | Lukas | C4 | 1 | 3.7 | true |
| 5 | Mara | C1 | 1 | 1.7 | true |
| 6 | Nils | NULL | NULL | NULL | unknown |
| 7 | Olga | C4 | 1 | 2.3 | true |
| 7 | Olga | C5 | 1 | 1.7 | true |
| 8 | Pavel | NULL | NULL | NULL | unknown |

16 rows: 14 exams, plus the padded rows of Nils and Pavel.

**Stage 2: `WHERE grade <= 4.0`.** It keeps only the rows where the test column says *true*. Five rows are not true:

| sid | name | cid | attempt | grade | grade <= 4.0 |
| --- | --- | --- | --- | --- | --- |
| 1 | Ines | C3 | 1 | NULL | unknown |
| 2 | Jonas | C2 | 1 | 5.0 | false |
| 4 | Lukas | C1 | 1 | 5.0 | false |
| 6 | Nils | NULL | NULL | NULL | unknown |
| 8 | Pavel | NULL | NULL | NULL | unknown |

**After.** 16 − 5 = 11 rows are left, and only 6 students (the demo prints `rows: 11 ; students present: 6`):

| sid | name | cid | grade |
| --- | --- | --- | --- |
| 1 | Ines | C1 | 1.7 |
| 1 | Ines | C2 | 2.3 |
| 2 | Jonas | C1 | 2.3 |
| 2 | Jonas | C2 | 3.0 |
| 3 | Kira | C1 | 2.3 |
| 3 | Kira | C4 | 1.0 |
| 3 | Kira | C5 | 1.7 |
| 4 | Lukas | C4 | 3.7 |
| 5 | Mara | C1 | 1.7 |
| 7 | Olga | C4 | 2.3 |
| 7 | Olga | C5 | 1.7 |

**Follow Pavel.** He has no exam. Stage 1 makes up a padded row for him, with `grade` NULL. At stage 2 the filter asks "is NULL ≤ 4.0?". The answer is *unknown*, and `WHERE` keeps only *true*. Pavel is thrown away, and so is Nils. The "left join" has quietly turned into an inner join.

## 8. `ON` and `WHERE` side by side

| | Condition in `ON` | Condition in `WHERE` |
| --- | --- | --- |
| Rows after the join | 13 | 16, then 11 |
| Students in the result | 8 | 6 |
| What happened to Nils and Pavel | kept, with NULL | dropped |
| What the condition did | decided *which exam rows match* | filtered the finished rows |

**The name.** `student` is the **preserved side** of this left join: the side whose rows the join promises to keep. The promise is made by the join, at stage 1. A `WHERE` condition on the *other* side comes later and can break the promise.

**This is the counterexample from L01.** In [L01 section 17](L01_Relational_Model_And_Algebra.md#17-when-may-a-filter-move-a-small-proof-and-a-case-where-it-fails) a filter could not be moved below an outer join, because a NULL can come from *no row at all*. `ON` versus `WHERE` is the same fact in SQL.

**What people mix up: "both are conditions, so they are the same".** For an *inner* join that is true, and the server shows it (`the same two placements with an INNER join: 11 rows and 11 rows`): an inner join has no padded rows, so there is nothing for the later filter to break. For the preserved side of an outer join they are not the same.

**In short:** `ON` says which rows match. `WHERE` filters what is left. Put conditions about the optional side of an outer join into `ON`.

## 9. Finding rows without a partner: the anti-join

**The situation.** Which students have *no* passing exam? In L01 this was the antijoin. The padded rows of section 6 give a way to write it: they are exactly the students without a match. How do we pick them out?

**Before.** The result of section 6 with one more column, the student number on the exam side, `e.sid`. Look at four students:

| sid | name | e.sid | e.cid |
| --- | --- | --- | --- |
| 3 | Kira | 3 | C1 |
| 3 | Kira | 3 | C4 |
| 3 | Kira | 3 | C5 |
| 4 | Lukas | 4 | C4 |
| 6 | Nils | NULL | NULL |
| 8 | Pavel | NULL | NULL |

For a real match, `e.sid` equals the student's number. For a padded row it is NULL. **Step:** keep the rows where `e.sid is null`.

| sid | name |
| --- | --- |
| 6 | Nils |
| 8 | Pavel |

```sql
select s.sid from student s left join exam e on e.sid = s.sid and e.grade <= 4.0 where e.sid is null
```

This time `WHERE` is the right place, because we *want* it to look at the padded rows.

**Why `e.sid`?** A key column is never NULL in a real match, so a NULL there can only come from padding. A test on another column, such as `e.grade is null`, can be fooled: a real match whose grade is unknown looks just like padding. (With the condition "passing" this cannot happen, but with another `ON` condition it can.)

**The second way to write it** says what you mean: *there is no passing exam for this student*:

```sql
select s.sid from student s where not exists (select 1 from exam e where e.sid = s.sid and e.grade <= 4.0)
```

| sid | name |
| --- | --- |
| 6 | Nils |
| 8 | Pavel |

The same two students. `exists (…)` is true when the inner query returns at least one row; what it selects (`select 1`) does not matter. `not exists` is usually clearer; L03 shows how the system runs it.

## 10. Counting through an outer join: `count(*)` versus `count(column)`

**The situation.** A report lists each course with its number of passing exams. Courses with no passes must show 0. So: left join from `course`, the condition in `ON`, then group.

**Before grouping.** The rows after the join (`python demo_l02.py countjoin`). C3, C6 and C7 have no passing exam, so each is padded with one row of NULLs:

| cid | e.sid | attempt | grade |
| --- | --- | --- | --- |
| C1 | 1 | 1 | 1.7 |
| C1 | 2 | 1 | 2.3 |
| C1 | 3 | 1 | 2.3 |
| C1 | 5 | 1 | 1.7 |
| C2 | 1 | 1 | 2.3 |
| C2 | 2 | 2 | 3.0 |
| C3 | NULL | NULL | NULL |
| C4 | 3 | 1 | 1.0 |
| C4 | 4 | 1 | 3.7 |
| C4 | 7 | 1 | 2.3 |
| C5 | 3 | 1 | 1.7 |
| C5 | 7 | 1 | 1.7 |
| C6 | NULL | NULL | NULL |
| C7 | NULL | NULL | NULL |

**Now count in two ways.** `count(*)` counts rows. `count(e.sid)` counts the rows where `e.sid` is not NULL:

| cid | count(*) | count(e.sid) |
| --- | --- | --- |
| C1 | 4 | 4 |
| C2 | 2 | 2 |
| C3 | 1 | 0 |
| C4 | 3 | 3 |
| C5 | 2 | 2 |
| C6 | 1 | 0 |
| C7 | 1 | 0 |

C3, C6 and C7 have *one* row each, the padded one, so `count(*)` says 1 where the truth is 0. `count(e.sid)` ignores the padding and says 0.

**And with the condition in `WHERE`?** (`… left join exam e on e.cid = c.cid where e.grade <= 4.0 group by c.cid`)

| cid | count(*) |
| --- | --- |
| C1 | 4 |
| C2 | 2 |
| C4 | 3 |
| C5 | 2 |

Three courses are gone, as in section 7.

**What people mix up.** `count(*)` is "how many rows", `count(x)` is "in how many rows is x known". Both are correct answers, to different questions.

**In short:** after a left join, count a column of the optional table that is never NULL in a real match.

## 11. Natural join, and why to avoid it

**The situation.** `natural join` is a shortcut: it joins on *all columns that have the same name in both tables*. It looks like the operator ⋈ of L01. What can go wrong with a shortcut that chooses the columns for you?

**Case 1.** `student` and `professor` have one column name in common (`python demo_l02.py naturalsteps`):

| shared column |
| --- |
| name |

The "natural" join therefore compares student names with professor names, finds no pair, and returns **0 rows**. Nobody meant that.

**Case 2.** `course natural join professor` works today, because the only shared column is `pid`:

| cid | title | pid | name |
| --- | --- | --- | --- |
| C1 | Programming | 1 | Kern |
| C2 | Data Structures | 1 | Kern |
| C3 | Databases | 2 | Lund |
| C4 | Linear Algebra | 3 | Wu |
| C5 | Analysis | 3 | Wu |
| C7 | Compilers | 2 | Lund |

Now somebody adds a harmless column to `course`, `alter table course add column dept text`, and stamps every course 'CS'. Nobody touches the query. But `course` and `professor` now share *two* names, `pid` and `dept`:

| cid | title | pid | name | dept |
| --- | --- | --- | --- | --- |
| C1 | Programming | 1 | Kern | CS |
| C2 | Data Structures | 1 | Kern | CS |
| C3 | Databases | 2 | Lund | CS |
| C7 | Compilers | 2 | Lund | CS |

Compare that with the professors:

| pid | name | dept |
| --- | --- | --- |
| 1 | Kern | CS |
| 2 | Lund | CS |
| 3 | Wu | Math |
| 4 | Ilves | Math |

C4 and C5 are gone: Wu is in Math, and the new column says 'CS'. A query that nobody touched has changed its meaning. The explicit version, `join professor p on p.pid = c.pid`, still returns all six rows.

**The rule:** write `join … on` and name the columns. A join's meaning must not depend on columns of tables that someone may change later.

🔬 **Section Challenge — evaluation order and joins**

**Challenge 1 (Debug):** A report lists each course with the number of its passing exams: `select c.cid, count(*) from course c left join exam e on e.cid = c.cid where e.grade <= 4.0 group by c.cid`. Courses C3, C6 and C7 are missing. Why? Write the repair, and say whether you must count with `count(*)` or `count(e.cid)`.

**Challenge 2 (Predict):** Why is `select cid, count(*) from exam group by cid order by count(*) desc` legal, although `count(*)` is not in the select list?

<details><summary>Answer</summary>

**1.** The mechanism is that of sections 7 and 10. C6 and C7 have no exams, so the join pads them with `grade` NULL, and `WHERE` throws the padded rows away. C3 has one exam, with grade NULL (Ines, not graded yet); `NULL <= 4.0` is unknown, and it is thrown away as well. Repair: move the condition into `ON`, `left join exam e on e.cid = c.cid and e.grade <= 4.0`, and count with `count(e.cid)`. With `count(*)` the padded row would count as 1, and C6 would show one passing exam instead of 0 (the table in section 10).

**2.** `ORDER BY` is the last stage, after `GROUP BY`. At that stage there are piles, and a pile can be counted just as `SELECT` can count it. The value does not have to be in the output; `ORDER BY` has its own access to the piles.

</details>

---

# Part 3 — Three-valued logic: what "unknown" does

## 12. A third answer: unknown

**The situation.** Ines's exam in C3 has not been graded, so its grade is NULL. Is that exam a pass? A fail? Neither answer is justified. A database that said "yes" or "no" here would be lying. So it needs a third answer: **unknown**.

Every comparison with a NULL in it gives that third answer (`python demo_l02.py worlds`):

| 1 = NULL | NULL = NULL | NULL <> 1 | NULL IS NULL | NULL IS NOT DISTINCT FROM NULL |
| --- | --- | --- | --- | --- |
| unknown | unknown | unknown | true | true |

Three of these deserve a second look:

- `1 = NULL` is unknown: we do not know what the NULL is, so we cannot say it is 1.
- `NULL = NULL` is unknown too. Two values, neither known: are they equal? We cannot know.
- `NULL <> 1` is unknown, not true. "Different from 1" is as unknowable as "equal to 1".

The only way to *ask* whether something is NULL is `IS NULL`. And `IS NOT DISTINCT FROM` means "equals", with NULL counted as an ordinary value, so `NULL IS NOT DISTINCT FROM NULL` is true.

**What people mix up.** NULL is not zero, not an empty text, and not the word "null". It is the absence of a value.

## 13. Deriving the truth tables: `NOT`, `AND`, `OR`

You will meet `AND`, `OR` and `NOT` with *unknown* inside them all the time. Do not learn the tables by heart. **Derive** them, with one question: *read "unknown" as "it is true or false, and I cannot tell which", and ask whether the answer comes out the same either way.* If yes, the answer is that value. If no, the answer is unknown.

**`NOT`.** Try both worlds:

| a | NOT a if the unknown is true | NOT a if the unknown is false | same answer? | NOT a |
| --- | --- | --- | --- | --- |
| true | false | false | yes | false |
| false | true | true | yes | true |
| u | false | true | no | u |

For a known value there is only one world. For the unknown, `NOT` gives false in one world and true in the other. The worlds disagree, so the answer is unknown.

**`AND` with one unknown.** Each row lists the results in every world:

| a | b | results over all worlds | answer |
| --- | --- | --- | --- |
| true | u | false / true | u |
| false | u | false | false |
| u | true | false / true | u |
| u | false | false | false |
| u | u | false / true | u |

Read the second row: `false AND unknown`. Whatever the unknown is, a false in an `AND` makes the whole thing false. So the answer is **false**. Read the first row: `true AND unknown` is true in one world and false in the other, so it is **unknown**.

**`OR` with one unknown.**

| a | b | results over all worlds | answer |
| --- | --- | --- | --- |
| true | u | true | true |
| false | u | false / true | u |
| u | true | true | true |
| u | false | false / true | u |
| u | u | false / true | u |

`true OR unknown` is true in both worlds: **true**. `false OR unknown` is true in one world and false in the other: **unknown**.

**Now the server.** The whole table, all nine combinations (`u` = unknown). The demo also checks that the derived answers equal the server's (`derived answers equal the server's: True`):

| a | b | a AND b | a OR b |
| --- | --- | --- | --- |
| true | true | true | true |
| true | false | false | true |
| true | u | u | true |
| false | true | false | true |
| false | false | false | false |
| false | u | false | u |
| u | true | u | true |
| u | false | false | u |
| u | u | u | u |

| a | NOT a |
| --- | --- |
| true | false |
| false | true |
| u | u |

**Remember it as two sentences:** *an AND with a false in it is false, an OR with a true in it is true.* Everything else that contains an unknown is unknown.

## 14. Who is asking? Filters and constraints treat unknown differently

A condition now has three possible values. What does a clause do with the third?

- `WHERE`, `ON` and `HAVING` keep a row only when the condition is **true**. Unknown goes the same way as false.
- A `CHECK` constraint rejects a row only when the condition is **false**. Unknown is accepted.

```mermaid
flowchart TB
    cond["condition on one row"] --> t{"true, false or unknown?"}
    t -->|"true"| keep["WHERE, ON, HAVING keep the row"]
    t -->|"false"| drop["row dropped"]
    t -->|"unknown"| drop2["row dropped by WHERE, ON, HAVING"]
    t -->|"unknown"| ok["CHECK constraint accepts the row"]
    t -->|"false"| rej["CHECK constraint rejects the row"]
```

**How to read this diagram.** The condition on one row has one of three values. The boxes at the top right say what filters do: only *true* survives. The two boxes at the bottom say what a `CHECK` constraint does: it rejects only *false*, so unknown is accepted. The thing to notice is that the same value, unknown, lands on opposite sides depending on who asks: a filter wants evidence *for* the row, a constraint wants the absence of evidence *against* it.

Five places where this decides a result. Each gets its own section.

## 15. Place 1: `WHERE` loses a row you expected

**The situation.** "Every student whose major is CS, or is not CS": surely all eight. The condition is `major = 'CS' or major <> 'CS'`. We evaluate it for every row, part by part (`python demo_l02.py nullsteps`):

| sid | name | major | major = 'CS' | major <> 'CS' | the OR |
| --- | --- | --- | --- | --- | --- |
| 1 | Ines | CS | true | false | true |
| 2 | Jonas | CS | true | false | true |
| 3 | Kira | Math | false | true | true |
| 4 | Lukas | Math | false | true | true |
| 5 | Mara | CS | true | false | true |
| 6 | Nils | NULL | unknown | unknown | unknown |
| 7 | Olga | Physics | false | true | true |
| 8 | Pavel | CS | true | false | true |

**After.** Look at Nils: his major is NULL, so both parts are unknown, and `unknown OR unknown` is unknown (section 13). `WHERE` keeps only true: **7 rows**, not 8 (`rows kept: 7`).

**The repair.** If you mean "everybody whose major is not CS, including those without one", say it with `IS DISTINCT FROM`: `major is distinct from 'CS'` treats NULL as an ordinary value:

| sid | name | major |
| --- | --- | --- |
| 3 | Kira | Math |
| 4 | Lukas | Math |
| 6 | Nils | NULL |
| 7 | Olga | Physics |

4 rows: the three non-CS students with a major, and Nils.

## 16. Place 2: a `CHECK` that lets NULL through

**The situation.** A table `g(x int check (x <= 4))`. Which inserts does the check stop? (`nullsteps` runs them.)

```text
$ python demo_l02.py nullsteps
insert into g values (7):  ERROR: new row for relation "g" violates check constraint "g_x_check"
insert into g values (3):  no error
insert into g values (null):  no error
```

`7 <= 4` is false, so the row is rejected. `3 <= 4` is true, so it is accepted. `NULL <= 4` is unknown, and a `CHECK` rejects only false, so the NULL is accepted too. The idea behind it: nobody can show that the NULL breaks the rule.

If NULL must not be accepted, add `not null`. A `CHECK` alone does not do it.

## 17. Place 3: `NOT IN` and the NULL that empties the result

**The situation.** Which professors teach no course? The natural query:

```sql
select name from professor where pid not in (select pid from course)
```

**Guess.** Ilves teaches nothing, so the answer should be Ilves. Run it: the result is **empty**. No Ilves.

**Step 1: what is in the list?** The subquery gives the `pid` of every course:

| cid | pid |
| --- | --- |
| C1 | 1 |
| C2 | 1 |
| C3 | 2 |
| C4 | 3 |
| C5 | 3 |
| C6 | NULL |
| C7 | 2 |

Course C6 has no professor yet, so its `pid` is NULL: a list with a NULL in it.

**Step 2: what does `4 not in (…)` mean?** `x not in (a, b, c)` is shorthand for *x is different from a, and from b, and from c*, a chain of `AND`. For Ilves (`pid` 4) the chain has one comparison for each row of the list:

| cid | pid | 4 <> pid |
| --- | --- | --- |
| C1 | 1 | true |
| C2 | 1 | true |
| C3 | 2 | true |
| C4 | 3 | true |
| C5 | 3 | true |
| C6 | NULL | unknown |
| C7 | 2 | true |

Written in one line: `4<>1 AND 4<>1 AND 4<>2 AND 4<>3 AND 4<>3 AND 4<>NULL AND 4<>2`.

**Step 3: evaluate the chain** with the rule of section 13. Six factors are true, one is unknown. `true AND … AND unknown` is **unknown**, and `WHERE` keeps only true.

**Step 4: every professor.** Here is `pid not in (select pid from course)` for all four, next to two repaired versions:

| pid | name | NOT IN (with the NULL) | NOT IN (NULL removed) | EXISTS |
| --- | --- | --- | --- | --- |
| 1 | Kern | false | false | true |
| 2 | Lund | false | false | true |
| 3 | Wu | false | false | true |
| 4 | Ilves | unknown | true | false |

Kern, Lund and Wu: false, correctly dropped (they teach). Ilves: unknown, so dropped *too*, although the answer was meant to be true. One NULL in the list makes every `NOT IN` false or unknown, never true.

**The name, and the actual problem.** This is the **`NOT IN` trap**. The problem is not that SQL is careless. A list that contains a value you do not know makes *"Ilves is not in the list"* genuinely unknowable: the unknown value might be 4.

**The repair, run on the same data.** The last two columns of the table above are the fixes:

- `NOT EXISTS` asks "is there a row?", which has only two answers, so it is never unknown.
- `NOT IN` with `where pid is not null` inside the subquery takes the NULL out of the list.

Both give Ilves (the demo prints `not in: [] not in without NULL: [['Ilves']] not exists: [['Ilves']]`).

**`IN` is milder.** `x in (a, b, NULL)` is a chain of `OR`: true if one comparison is true, otherwise unknown. A filter treats unknown like false, so you get the same rows as without the NULL.

**In short:** do not use `NOT IN` with a subquery that can return NULL; use `NOT EXISTS`.

## 18. Place 4: aggregates skip NULL

**The situation.** What is the average grade of all exams? Here are the 14 grades; 13 are known, Ines's C3 is NULL:

| sid | cid | attempt | grade |
| --- | --- | --- | --- |
| 1 | C1 | 1 | 1.7 |
| 1 | C2 | 1 | 2.3 |
| 1 | C3 | 1 | NULL |
| 2 | C1 | 1 | 2.3 |
| 2 | C2 | 1 | 5.0 |
| 2 | C2 | 2 | 3.0 |
| 3 | C1 | 1 | 2.3 |
| 3 | C4 | 1 | 1.0 |
| 3 | C5 | 1 | 1.7 |
| 4 | C1 | 1 | 5.0 |
| 4 | C4 | 1 | 3.7 |
| 5 | C1 | 1 | 1.7 |
| 7 | C4 | 1 | 2.3 |
| 7 | C5 | 1 | 1.7 |

**Step.** `count(*)` counts rows. `count(grade)` counts the rows where `grade` is not NULL. `sum(grade)` and `avg(grade)` work on the known values only:

| count(*) | count(grade) | sum(grade) | avg(grade) | sum / count(*) |
| --- | --- | --- | --- | --- |
| 14 | 13 | 33.7 | 2.592 | 2.407 |

The average is 33.7 / 13 = 2.592, **not** 33.7 / 14 = 2.407 (the last column). The ungraded exam is not part of the average. That is usually what you want: an exam that has not been graded is not a grade. If you wanted it counted as a zero, you would have to say so.

**What if there is nothing to add?** The same aggregates over no rows (`… from exam where false`):

| count(*) | count(grade) | sum(grade) | avg(grade) |
| --- | --- | --- | --- |
| 0 | 0 | NULL | NULL |

`count` of nothing is 0, but `sum` and `avg` of nothing are NULL, not 0: "the sum of nothing" is not a known number. If you want 0, write `coalesce(sum(grade), 0)`: `coalesce(a, b)` returns the first of its arguments that is not NULL.

## 19. Place 5: `UNIQUE` allows many NULLs, `GROUP BY` puts them together

**`UNIQUE`.** It rejects two rows that are *equal*. Are two NULLs equal? `NULL = NULL` is unknown, so the constraint cannot say they are, and it allows as many NULLs as you like. Table `u(k int unique, m int)`, after inserting (1, 1), (NULL, 2), (NULL, 3):

| k | m |
| --- | --- |
| 1 | 1 |
| NULL | 2 |
| NULL | 3 |

PostgreSQL 15 added `unique nulls not distinct`, for the case where you want only one NULL:

```text
$ python demo_l02.py nullsteps
second NULL into unique nulls not distinct:  ERROR: duplicate key value violates unique constraint "u2_k_key"
```

**`GROUP BY` and `DISTINCT`** do the opposite. They must put NULLs into one pile, or you could not group at all:

| major | count(*) |
| --- | --- |
| CS | 4 |
| Math | 2 |
| Physics | 1 |
| NULL | 1 |

4 piles, and the NULL is one of them: `select distinct major from student` also returns 4 rows.

**The rule of thumb:** *comparisons* with NULL are unknown; *grouping* treats NULLs as one value.

**In short:** unknown is a third truth value. Filters treat it as false, constraints as true; `NOT IN` plus one NULL returns nothing; aggregates skip NULL; grouping puts NULLs together.

🔬 **Section Challenge — NULL**

**Challenge 3 (Predict):** A table `t(x)` holds 1, 2, NULL. How many rows do `x = x`, `x is not distinct from x`, `x not in (1)` and `x <> 1 or x is null` return?

**Challenge 4 (Explain):** `select avg(grade) from exam where cid = 'C9'` returns one row. What is in it, and why is the answer not "no rows"?

<details><summary>Answer</summary>

**3.** `x = x`: 2 rows; for the NULL the comparison is unknown. `x is not distinct from x`: 3 rows. `x not in (1)`: 1 row, x = 2; for NULL, `NULL <> 1` is unknown. `x <> 1 or x is null`: 2 rows, the 2, and the NULL through the second part (unknown OR true is true). All four counts were run on a table with these three rows.

**4.** One row, with NULL in it (run: the result is `[[None]]`). An aggregate without `GROUP BY` makes one pile of *all* rows, and a pile of zero rows still exists: `count` is 0 and `avg` is NULL (the empty-set table of section 18). With `GROUP BY cid` and no matching rows there would be no pile at all, hence no rows.

</details>

---

# Part 4 — Grouping and fan-out: the wrong sum that looks right

## 20. Two counts per student, and two wrong answers

**The situation.** The registrar wants, for each student, the number of enrolments and the number of exams. Both numbers are stored next to the student, in two child tables: `enrolment` and `exam`. The true answer (`python demo_l02.py fanoutsteps` prints every table of this part; the last column is used later):

| sid | name | enrolments | exams | credits |
| --- | --- | --- | --- | --- |
| 1 | Ines | 3 | 3 | 14 |
| 2 | Jonas | 3 | 3 | 15 |
| 3 | Kira | 3 | 3 | 16 |
| 4 | Lukas | 2 | 2 | 10 |
| 5 | Mara | 2 | 1 | 9 |
| 6 | Nils | 1 | 0 | 4 |
| 7 | Olga | 2 | 2 | 12 |
| 8 | Pavel | 0 | 0 | 0 |

**The obvious query** joins both child tables to the student and counts:

```sql
select s.sid, s.name, count(e.cid) as n_enrol, count(x.cid) as n_exam
from student s left join enrolment e on e.sid = s.sid left join exam x on x.sid = s.sid
group by s.sid, s.name
```

**Guess before you look.** The two joins are on the student, and each counts its own table. Do the numbers match the truth? Here is what the server answers:

| sid | name | n_enrol | n_exam |
| --- | --- | --- | --- |
| 1 | Ines | 9 | 9 |
| 2 | Jonas | 9 | 9 |
| 3 | Kira | 9 | 9 |
| 4 | Lukas | 4 | 4 |
| 5 | Mara | 2 | 2 |
| 6 | Nils | 1 | 0 |
| 7 | Olga | 4 | 4 |
| 8 | Pavel | 0 | 0 |

Ines: 9 and 9, where the truth is 3 and 3. Mara: 2 and 2, truth 2 and 1. Only Nils and Pavel are right. Nothing failed, no warning. The numbers look plausible, and they are wrong.

## 21. Follow Ines through the join

**Before.** Ines has three enrolments and three exams:

| sid | cid | term | credits |
| --- | --- | --- | --- |
| 1 | C1 | 2023W | 4 |
| 1 | C2 | 2024S | 5 |
| 1 | C3 | 2024W | 5 |

| sid | cid | attempt | grade |
| --- | --- | --- | --- |
| 1 | C1 | 1 | 1.7 |
| 1 | C2 | 1 | 2.3 |
| 1 | C3 | 1 | NULL |

**Step 1: `student` joined to `enrolment`.** Three rows: Ines appears once per enrolment.

**Step 2: join the result to `exam`.** The join condition is `x.sid = s.sid`. It says nothing about *which* enrolment belongs to *which* exam; it only says "same student". So each of the three rows meets each of Ines's three exams. Three rows times three exams make nine rows:

| sid | enrolment cid | credits | exam cid | grade |
| --- | --- | --- | --- | --- |
| 1 | C1 | 4 | C1 | 1.7 |
| 1 | C1 | 4 | C2 | 2.3 |
| 1 | C1 | 4 | C3 | NULL |
| 1 | C2 | 5 | C1 | 1.7 |
| 1 | C2 | 5 | C2 | 2.3 |
| 1 | C2 | 5 | C3 | NULL |
| 1 | C3 | 5 | C1 | 1.7 |
| 1 | C3 | 5 | C2 | 2.3 |
| 1 | C3 | 5 | C3 | NULL |

**Step 3: count.** `count(e.cid)` counts the rows where the enrolment course is known: all 9. `count(x.cid)` counts the rows with a known exam course: all 9. Each enrolment was counted once per exam, and each exam once per enrolment.

## 22. The name, the rule, and what it does to a sum

**The name.** This is **fan-out**: when a parent row has several rows in *each* of two child tables that are unrelated to each other, a join makes every combination of the two, and counting rows then counts *pairs*.

```mermaid
flowchart LR
    s["student Ines"] --> e1["enrolment C1"]
    s --> e2["enrolment C2"]
    s --> e3["enrolment C3"]
    e1 --> x1["exam C1"]
    e1 --> x2["exam C2"]
    e1 --> x3["exam C3"]
    e2 --> x1
    e2 --> x2
    e2 --> x3
    e3 --> x1
    e3 --> x2
    e3 --> x3
```

**How to read this diagram.** The left box is one parent. The middle column holds its three enrolment rows, the right column its three exam rows. Each arrow between the middle and the right column is one row of the joined result: nine arrows. The thing to notice is that exam C1 is reached three times, once from each enrolment, although nothing connects an enrolment to an exam except the student.

**The rule.** A student with *k* enrolments and *m* exams contributes *k × m* rows. If one side has none, the left join pads it with one row, so the rule is max(1, k) × max(1, m):

| sid | name | enrolments | exams | rows after the join |
| --- | --- | --- | --- | --- |
| 1 | Ines | 3 | 3 | 9 |
| 2 | Jonas | 3 | 3 | 9 |
| 3 | Kira | 3 | 3 | 9 |
| 4 | Lukas | 2 | 2 | 4 |
| 5 | Mara | 2 | 1 | 2 |
| 6 | Nils | 1 | 0 | 1 |
| 7 | Olga | 2 | 2 | 4 |
| 8 | Pavel | 0 | 0 | 1 |

Check Mara: 2 × 1 = 2. Nils: his one enrolment has no exam, and the padded row counts once: 1 × max(1, 0) = 1. That is why only Nils and Pavel were right: one factor was 1 for them.

**A sum shows the damage with real consequences.** Credits of the courses a student is enrolled in. Ines should have 4 + 5 + 5 = 14. After the same join (inner this time):

| sid | name | credits (wrong) | rows joined |
| --- | --- | --- | --- |
| 1 | Ines | 42 | 9 |
| 2 | Jonas | 45 | 9 |
| 3 | Kira | 48 | 9 |
| 4 | Lukas | 20 | 4 |
| 5 | Mara | 9 | 2 |
| 7 | Olga | 24 | 4 |

Ines: 42 = 3 × 14. Each enrolment row, with its credits, was repeated once for each of her three exams. In a report about invoices and payments, this is how revenue gets tripled without an error message.

## 23. Repair A: shrink each child to one row per student first

**The idea.** The problem was that each side had *many* rows per student. So make each side have exactly one row per student *before* the join. Then there is nothing to multiply.

**Step 1.** Aggregate the enrolments per student:

| sid | n |
| --- | --- |
| 1 | 3 |
| 2 | 3 |
| 3 | 3 |
| 4 | 2 |
| 5 | 2 |
| 6 | 1 |
| 7 | 2 |

**Step 2.** Aggregate the exams per student:

| sid | n |
| --- | --- |
| 1 | 3 |
| 2 | 3 |
| 3 | 3 |
| 4 | 2 |
| 5 | 1 |
| 7 | 2 |

Student 8 (Pavel) is missing from both tables: no rows, no pile. Student 6 is missing from the exam table.

**Step 3.** Join both small tables to `student` with a **left** join, so nobody disappears, and write 0 where the join found nothing (`coalesce(x, 0)`). The credits are a third number from the enrolment side:

| sid | name | n_enrol | n_exam | credits |
| --- | --- | --- | --- | --- |
| 1 | Ines | 3 | 3 | 14 |
| 2 | Jonas | 3 | 3 | 15 |
| 3 | Kira | 3 | 3 | 16 |
| 4 | Lukas | 2 | 2 | 10 |
| 5 | Mara | 2 | 1 | 9 |
| 6 | Nils | 1 | 0 | 4 |
| 7 | Olga | 2 | 2 | 12 |
| 8 | Pavel | 0 | 0 | 0 |

This is exactly the true table of section 20, counts and credits. The experiment repeated with the repair: every number is right, including Pavel's 0.

**Why it always works.** After step 2 each side has at most one row per student, so the join pairs one row with one row. The product of one and one is one.

## 24. Repair B: one scalar subquery per number

**The idea.** Do not join the child tables at all. Ask each question separately, for each student, with a subquery in the select list: for each student row, the little query in parentheses counts (or adds up) that student's rows in one child table (L03 explains these in detail):

```sql
select s.sid, s.name,
       (select count(*) from enrolment e where e.sid = s.sid) as n_enrol,
       (select count(*) from exam x where x.sid = s.sid) as n_exam,
       (select coalesce(sum(c.credits), 0) from enrolment e join course c on c.cid = e.cid where e.sid = s.sid) as credits
from student s
```

| sid | name | n_enrol | n_exam | credits |
| --- | --- | --- | --- | --- |
| 1 | Ines | 3 | 3 | 14 |
| 2 | Jonas | 3 | 3 | 15 |
| 3 | Kira | 3 | 3 | 16 |
| 4 | Lukas | 2 | 2 | 10 |
| 5 | Mara | 2 | 1 | 9 |
| 6 | Nils | 1 | 0 | 4 |
| 7 | Olga | 2 | 2 | 12 |
| 8 | Pavel | 0 | 0 | 0 |

The same, correct table. The price: the subquery runs once per student (L03 section 9 counts what that costs).

## 25. Repair C: do not join a table the question does not need

**The idea.** The credits do not depend on the exams. The first query that went wrong had joined `exam` only because the *other* column needed it. For the credit sum alone, leave `exam` out:

| sid | name | credits |
| --- | --- | --- |
| 1 | Ines | 14 |
| 2 | Jonas | 15 |
| 3 | Kira | 16 |
| 4 | Lukas | 10 |
| 5 | Mara | 9 |
| 6 | Nils | 4 |
| 7 | Olga | 12 |

Correct, for the students that have enrolments (an inner join: Pavel has none and does not appear; use a left join if you want him with 0).

## 26. Repair D: `count(distinct …)`, which repairs counts and nothing else

**The idea.** Keep the bad join but count each real row once: `count(distinct <key of the child row>)`. The key of `enrolment` is `cid` within a student, the key of `exam` is `cid` and `attempt`:

| sid | name | n_enrol | n_exam |
| --- | --- | --- | --- |
| 1 | Ines | 3 | 3 |
| 2 | Jonas | 3 | 3 |
| 3 | Kira | 3 | 3 |
| 4 | Lukas | 2 | 2 |
| 5 | Mara | 2 | 1 |
| 6 | Nils | 1 | 0 |
| 7 | Olga | 2 | 2 |
| 8 | Pavel | 0 | 0 |

Right for counts. **Why it fails for sums.** `sum(distinct credits)` merges equal *values*, not equal *rows*. Ines's three enrolments carry the credits 4, 5 and 5. After the fan-out:

| sum(distinct credits) | sum(credits) |
| --- | --- |
| 9 | 42 |

`sum(distinct credits)` is 4 + 5 = 9: it merged the two different courses that happen to have equal credits. Not 14, and still not right. DISTINCT must be about the identity of a row, its key; `sum` takes a value, not a row.

## 27. `DISTINCT` after a join is not a fix, and other rules about `GROUP BY`

**`DISTINCT` hides fan-out; it does not repair it.** It removes duplicate *output* rows, but it cannot tell you which of the multiplied rows was real. Using `DISTINCT` to make a wrong query look right is the commonest SQL review finding.

Four short rules about grouping, all of which you have seen in this lecture:

| Rule | Where you saw it |
| --- | --- |
| every select item must be a grouping column or inside an aggregate | section 3 |
| `count(distinct x)` counts the different known values of x | section 26 |
| `select distinct …` followed by `order by` needs the sort expression in the select list | the `DISTINCT` stage comes before `ORDER BY` (section 3) |
| a pile of zero rows exists only without `GROUP BY` | challenge 4 |

**In short:** a join of a parent to two independent child tables multiplies the rows. Make each child one row per parent first (Repair A), or ask each question on its own (Repair B).

---

# Part 5 — Sets of rows, sorting, and paging

## 28. `UNION`, `INTERSECT`, `EXCEPT`, and what happens to duplicates

**The situation.** Compare the majors of the students with the departments of the professors. Both are lists of values, with repeats. The three set operators of L01 each come in two forms: one that works on **sets** (it removes duplicates) and one with `ALL` that works on **bags** (it keeps them and counts). `python demo_l02.py setcounts`:

| value | in student.major | in professor.dept |
| --- | --- | --- |
| CS | 4 | 2 |
| Math | 2 | 2 |
| NULL | 1 | 0 |
| Physics | 1 | 0 |

Student majors: CS 4 times, Math 2, Physics 1, NULL 1. Professor departments: CS 2, Math 2.

**Guess first.** How many CS rows does `intersect all` return? Many people say 4, because there are four CS students. The rule is the **minimum** of the two counts: 2.

**The rules, one by one.** With *a* = the count on the left and *b* = the count on the right:

| Operator | The count in the result is |
| --- | --- |
| `union all` | a + b |
| `intersect all` | the smaller of a and b |
| `except all` | a − b, but not below zero |
| `union`, `intersect`, `except` | first make each side a set (count 1 if the value is there, else 0), then apply the same rule |

**Now compute them for our two lists** (the table gives how often each value occurs in each result):

| value | union | union all | intersect | intersect all | except | except all |
| --- | --- | --- | --- | --- | --- | --- |
| CS | 1 | 6 | 1 | 2 | 0 | 2 |
| Math | 1 | 4 | 1 | 2 | 0 | 0 |
| Physics | 1 | 1 | 0 | 0 | 1 | 1 |
| NULL | 1 | 1 | 0 | 0 | 1 | 1 |

Check three cells. `union all`, CS: 4 + 2 = 6. `intersect all`, CS: min(4, 2) = 2. `except all`, CS: 4 − 2 = 2, but Math: 2 − 2 = 0. For the plain forms, CS is 1 in `union` and in `intersect`, and 0 in `except`: as sets, CS is on both sides. NULL appears once in `union` and in `except`: set operators, like `GROUP BY`, treat NULLs as equal.

**In short:** `ALL` means counting (add, minimum, subtract). Without `ALL`, both sides become sets first.

## 29. Two practical points: cost and precedence

**`UNION ALL` is cheaper than `UNION`.** `UNION` has to find the duplicates (by sorting or hashing, L09). If the inputs cannot overlap, or you want the duplicates, write `ALL`.

**Precedence.** `INTERSECT` binds tighter than `UNION` and `EXCEPT`, which run from left to right. Three queries and what they return (`python demo_l02.py setcounts`):

```text
$ python demo_l02.py setcounts
  select 1 union select 2 intersect select 2       -> ['1', '2']
  select 1 union select 2 except select 2          -> ['1']
  (select 1 union select 2) intersect select 2     -> ['2']
```

The first is `1 union (2 intersect 2)` = `1 union 2`. The second runs left to right: `(1 union 2) except 2` = 1. The third has parentheses and gives something else. Write parentheses whenever you mix the operators.

## 30. `ORDER BY` and ties: the order that is not promised

**The situation.** A page lists the two best exam results: `order by grade limit 2` sorts the exams and keeps the first two rows. The grade 1.7 occurs four times, and 1.0 once. So the first row is certain, the second is one of four.

**Look at where the rows are stored.** A table is stored in some physical order. Here are the rows of `exam` with a grade of 1.7 or better as stored, and of a copy of `exam` that was created `order by sid desc` (`python demo_l02.py tiesteps`):

| sid | cid | grade |
| --- | --- | --- |
| 1 | C1 | 1.7 |
| 3 | C4 | 1.0 |
| 3 | C5 | 1.7 |
| 5 | C1 | 1.7 |
| 7 | C5 | 1.7 |

| sid | cid | grade |
| --- | --- | --- |
| 7 | C5 | 1.7 |
| 5 | C1 | 1.7 |
| 3 | C5 | 1.7 |
| 3 | C4 | 1.0 |
| 1 | C1 | 1.7 |

**Now the query,** on both. `select sid, cid, grade from exam where grade is not null order by grade limit 2`:

| sid | cid | grade |
| --- | --- | --- |
| 3 | C4 | 1.0 |
| 1 | C1 | 1.7 |

The same query on the copy:

| sid | cid | grade |
| --- | --- | --- |
| 3 | C4 | 1.0 |
| 7 | C5 | 1.7 |

Same data, same query, a different second row. The standard allows either, because `ORDER BY grade` says nothing about the order of equal rows. PostgreSQL's sort hands out whichever tied row came first out of its input, and that depends on where the rows lie on disk, on the plan, and on whether a `VACUUM` ran. Here the first table gives (1, C1), the copy (7, C5).

**The repair, on the same data.** End the `ORDER BY` with a unique key of the row. The key of `exam` is `(sid, cid, attempt)`, so `order by grade, sid, cid, attempt`:

| sid | cid | grade |
| --- | --- | --- |
| 3 | C4 | 1.0 |
| 1 | C1 | 1.7 |

Both tables now give these two rows (`same for the other table: True`). Ties no longer matter, because there are none.

**In short:** a query that fixes an order must end its `ORDER BY` with a unique key.

## 31. Where does NULL sort?

**The situation.** What comes first when you sort grades, the NULL of the ungraded exam or the 5.0? In PostgreSQL, NULL sorts as the **largest** value: last in ascending order, first in descending order.

The last three rows of the ascending order (`order by grade, sid, cid`, rows 12 to 14):

| sid | cid | grade |
| --- | --- | --- |
| 2 | C2 | 5.0 |
| 4 | C1 | 5.0 |
| 1 | C3 | NULL |

The first three of the descending order:

| sid | cid | grade |
| --- | --- | --- |
| 1 | C3 | NULL |
| 2 | C2 | 5.0 |
| 4 | C1 | 5.0 |

`nulls first` and `nulls last` override the rule (`order by grade nulls first`):

| sid | cid | grade |
| --- | --- | --- |
| 1 | C3 | NULL |
| 3 | C4 | 1.0 |
| 1 | C1 | 1.7 |

Other systems put NULL on the other side, so write `nulls first` or `nulls last` when the order matters.

## 32. Paging with `OFFSET`: a page is a position, and positions move

**The situation.** A feed shows posts, newest first, three to a page. The usual implementation is `limit 3 offset 3*(page-1)`. Page 1 is `offset 0`, page 2 is `offset 3`. Ten posts exist, with the numbers 1 to 10.

**Guess first.** The reader gets page 1 and, a minute later, asks for page 2. In between, one new post arrives. What does the reader see?

**What `OFFSET 3` means.** "Throw away the first three rows of the *current* result, then take three." So a page is a set of *positions* in the list as it is at that moment. Here is the list, before and after post 11 arrives (`python demo_l02.py pagesteps`):

| position | before: id | after: id |
| --- | --- | --- |
| 1 | 10 | 11 |
| 2 | 9 | 10 |
| 3 | 8 | 9 |
| 4 | 7 | 8 |
| 5 | 6 | 7 |
| 6 | 5 | 6 |
| 7 | 4 | 5 |
| 8 | 3 | 4 |
| 9 | 2 | 3 |
| 10 | 1 | 2 |
| 11 |  | 1 |

Page 1 was read before the insert: positions 1 to 3, the posts **10, 9, 8**. Page 2 is read after it: positions 4 to 6 of the new list, the posts **8, 7, 6**. Post 8 is shown twice.

**Why?** The new post took position 1, and every old post moved down by one. The last post of page 1 slid into the area that page 2 reads.

## 33. The other way round: a delete skips a post

The same ten posts. The reader gets page 1 (10, 9, 8). Then post 9 is deleted, and then page 2 is requested:

| position | before: id | after: id |
| --- | --- | --- |
| 1 | 10 | 10 |
| 2 | 9 | 8 |
| 3 | 8 | 7 |
| 4 | 7 | 6 |
| 5 | 6 | 5 |
| 6 | 5 | 4 |
| 7 | 4 | 3 |
| 8 | 3 | 2 |
| 9 | 2 | 1 |
| 10 | 1 |  |

Page 2 is positions 4 to 6 of the new list: 6, 5, 4. Post 7 moved up to position 3, into the part that `OFFSET` throws away. It is **never shown**. The pages describe positions, and positions move when rows come and go.

## 34. Keyset pagination: remember the last key, not the position

**The idea.** Instead of "skip three rows", ask for "the rows after the last one I saw". The reader's page 1 ended with post 8. So page 2 is: `where id < 8 order by id desc limit 3`. That is a statement about the *data* (the ids), not about positions in the list.

**The same experiment with the repair:** page 1 is read (10, 9, 8), then post 11 arrives *and* post 9 is deleted, then page 2:

```text
$ python demo_l02.py pagesteps
keyset: page 1 ['10', '9', '8'] last id 8 ; after the insert of 11 and the delete of 9: ['11', '10', '8', '7', '6', '5', '4', '3', '2', '1']
  select id from post where id < 8 order by id desc limit 3 -> ['7', '6', '5']
```

Page 2 is 7, 6, 5: nothing shown twice, nothing skipped. The deleted post 9 is of course not shown: it no longer exists.

```mermaid
sequenceDiagram
    participant R as Reader
    participant D as Database
    R->>D: "page 1: order by id desc limit 3"
    D-->>R: "10, 9, 8"
    Note over D: "post 9 is deleted"
    R->>D: "page 2: offset 3 limit 3"
    D-->>R: "6, 5, 4 (7 is skipped)"
    R->>D: "keyset: id below 8, limit 3"
    D-->>R: "7, 6, 5 (nothing skipped)"
```

**How to read this diagram.** Time runs downwards. The reader fetches page 1 and receives 10, 9, 8. Then a delete shifts the positions. The second request, written with an offset, counts from the new top and therefore skips 7. The third request asks a different question: "rows after the last one I saw". The thing to notice is that the keyset request carries the reader's *position in the data* (the last id), not a position in the list.

**Two conditions.** The sort key must be unique, or rows with the same key would be skipped at the page border. If many posts share a timestamp, sort by the pair `(created_at, id)` and ask `where (created_at, id) < (?, ?)` with the last row's pair (the comparison looks at `created_at` first, and at `id` only when the times are equal). And you can only go to the *next* page, not directly to "page 17".

## 35. The cost of a deep page

Paging by offset has a second problem, which has nothing to do with changing data. Take a feed of 10,000 posts, 3 per page, and ask for page 2000. How many rows must the database look at?

```text
$ python demo_l02.py paging
cost of page 2000 (3 rows per page) of a feed of 10,000 posts, rows the index scan hands to the Limit node:
  offset 5997        Index Only Scan        rows produced by the scan: 6000
  keyset id < 4003   Index Only Scan        rows produced by the scan: 3
```

(An *index* is a second, sorted copy of a column that lets the database jump to the right place instead of reading everything; L08 builds one.) To skip 5,997 rows, the offset query has to produce them first: 6,000 rows come out of the index scan, 5,997 of them are thrown away. The keyset query starts at the right place in the index (L08) and produces 3. The deeper the page, the more the offset query costs; the keyset query costs the same for every page.

🔬 **Section Challenge — fan-out, ordering and paging**

**Challenge 5 (Trace):** Mara (student 5) has 2 enrolments and 1 exam. In the two-child join of section 20, how many joined rows does she contribute? What about Nils (6)?

**Challenge 6 (Design):** A query needs, per course, the number of enrolled students and the average passing grade. Which two row sets would you aggregate first, and what would you join them on?

**Challenge 7 (Design):** A feed is sorted by `created_at desc`, and many posts share the same second. Write the `where` and `order by` of the keyset query for the next page, given the last row `(t, i)` of the previous page.

**Challenge 8 (Predict):** Page 1 is read with offset, then *three* posts are inserted, then page 2 is read with offset (3 per page). What does the reader see on page 2?

<details><summary>Answer</summary>

**5.** Mara: 2 × 1 = 2 joined rows (the table of section 22 shows 2). Nils: his one enrolment has no exam, the left join pads it with NULL, giving 1 row with `n_exam` 0. When one side has no partner, the padded row counts once, so the rule is max(1, k) × max(1, m).

**6.** Aggregate `enrolment` by `cid` (`count(*)`), and `exam where grade <= 4.0` by `cid` (`avg(grade)`). Join both to `course` on `cid` with `left join`, so that a course with no enrolment or no passing exam is kept, and `coalesce` the count to 0.

**7.** `where (created_at, id) < (t, i) order by created_at desc, id desc limit 3`. The pair comparison is lexicographic: `created_at < t`, or equal times and `id < i`. The order and the comparison must use the same columns in the same direction.

**8.** Everything of page 1 again: three new rows push all of page 1 down by three positions, so page 2 (offset 3) shows exactly the three rows the reader saw before (the demo prints `['10', '9', '8']`).

</details>

## 36. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| `NOT IN (subquery)` returns nothing | One NULL in the subquery makes every comparison unknown | `select count(*) from (subquery) t where x is null` | Use `NOT EXISTS`, or filter `where x is not null` inside the subquery |
| Totals are 2 or 3 times too large | Join of a parent to two child tables multiplies rows | Compare `count(*)` after the join with the sum of the child counts | Aggregate each child before joining, or use one scalar subquery per child |
| An outer join drops rows | The condition on the optional side is in `WHERE` | Move it to `ON` and compare counts | Keep such conditions in `ON`; use `WHERE x is null` only for the anti-join |
| A query changed behaviour after a column was added | `natural join` picked up the new same-named column | `\d` the tables and list the shared names | Write `join … on`, never `natural join` |
| Pages repeat or skip rows | `OFFSET` positions move when rows are inserted or deleted | Insert a row between two page requests in a test | Keyset pagination on a unique sort key |
| The "top 10" changes from run to run | Ties at the cut-off, and no unique last sort key | Run twice on a copy in another physical order | End `order by` with the primary key |
| Averages look wrong | Ungraded rows are NULL and skipped; `avg` is not over all rows | Compare `count(*)` and `count(col)` | Decide what NULL means (not graded yet, zero, absent) and say so with `coalesce` or `where` |
| A `unique` column has several NULLs | `NULL = NULL` is unknown, so uniqueness is not violated | `select col, count(*) … where col is null` | `unique nulls not distinct` (PostgreSQL 15+), or `not null` |

## 37. The lecture on one page

- **The order.** A query is evaluated clause by clause: rows (`FROM`, `WHERE`), piles (`GROUP BY`, `HAVING`), then output (`SELECT`, `DISTINCT`, `ORDER BY`, `LIMIT`). Each clause can use only what the earlier ones produced; a name from `SELECT` exists only afterwards.
- **The joins.** Inner joins treat `ON` and `WHERE` alike; outer joins do not, because `WHERE` runs after the padding. `NOT EXISTS` and `left join … where key is null` are the anti-join. Avoid `natural join`.
- **The unknown.** Filters keep only true, constraints reject only false, `NOT IN` with one NULL returns nothing, aggregates skip NULL, grouping puts NULLs together.
- **The multiplication.** A join of a parent to two child tables makes k × m rows per parent. Make each child one row per parent first. `DISTINCT` hides the damage; it does not repair it.
- **The order and the pages.** `ALL` means counting. Always end `ORDER BY` with a unique key, and page by key, not by offset.

**Can you explain it?** Close the page and tell somebody, or the wall: Why can `ORDER BY` see an alias and `WHERE` not? What happens to Pavel in a left join with the condition in `WHERE`, step by step? Why does `NOT IN` return no rows when one value in the list is NULL? Why does a student with 3 enrolments and 3 exams show up with 9 of each? If you get stuck on one, go back to that section. If not, do [Lab 1](../labs/LAB1_SQL_Queries.md), queries q01–q13.

**Next:** [L03](L03_Subqueries_Recursion_And_Window_Functions.md) adds subqueries, recursion (the loop that L01 asked for) and window functions.

## Common misconceptions

In a left join, a right-side filter in `WHERE` can remove the unmatched rows that the join preserved. The same condition in `ON` changes which right rows can match.

## Key terms

Three-valued logic adds unknown to true and false. Fan-out means that multiple matches multiply rows.

## Self-test

Predict the result before opening the answers.

1. Which clause filters input rows before aggregation?
2. A left join yields one row with an entirely null right side. What are `COUNT(*)` and `COUNT(right.id)` for that group?
3. Predict the result of `2 NOT IN (1, NULL)`.
4. Two exams and three attendances join separately through one student. How many combined rows are produced?
5. What changes if you replace `UNION ALL` with `UNION`?
6. Two posts share the same timestamp. How can you make a keyset cursor unambiguous?

<details><summary>Worked answers</summary>

1. `WHERE`; use `HAVING` for a condition on a group.
2. One and zero.
3. Unknown because the comparison with the missing value is unknown.
4. Six. Aggregate each child first when you need separate counts or sums.
5. Identical result rows are collapsed.
6. Add a unique tie-breaker such as post ID to both the ordering and the cursor comparison.

</details>

## Reading

- DSC Ch 3 *Introduction to SQL*; PG Ch 7 *Queries* (the syllabus lists the verified titles).
- Repository background, checked against this lecture's demos: [`08_SQL/01_Foundations_Database_Basics.md`, section SQL Query Execution Order](../../../../08_SQL/01_Foundations_Database_Basics.md#-sql-query-execution-order--the-most-critical-mental-model) (its claims about aliases, `WHERE` and `HAVING` were re-run in sections 1 to 4).
- Exercises: [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md), exercises 2, 4, 7 and 8.
- Do next: [Lab 1](../labs/LAB1_SQL_Queries.md).
