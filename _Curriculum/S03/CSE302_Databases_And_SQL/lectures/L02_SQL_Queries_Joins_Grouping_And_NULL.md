> **Navigation**: [← B3-DB syllabus](../README.md) · Week 2 · Previous: [L01](L01_Relational_Model_And_Algebra.md) · Lab: [Lab 1](../labs/LAB1_SQL_Queries.md) · Exercises: [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md)

# L02 — SQL I: Queries, Joins, Grouping and NULL

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) derive the logical evaluation order of a `SELECT` from what each clause needs, and use it to explain which names are visible where; (2) choose between inner and outer joins, and say what a condition in `ON` versus `WHERE` does to an outer join; (3) fill in the truth tables of three-valued logic and predict its effect on `WHERE`, `CHECK`, `NOT IN`, aggregates, `UNIQUE` and `DISTINCT`; (4) recognise fan-out after a join to two child tables, and repair the query in at least two ways; (5) state the multiplicity rules of `UNION`, `INTERSECT`, `EXCEPT` with and without `ALL`; (6) write `ORDER BY` so that the result is deterministic, and page through a changing table without skipping or repeating rows. |
| **Prerequisites** | L01 (relational algebra, NULL), B1-PROG |
| **Reading** | DSC Ch 3 *Introduction to SQL*; PG Ch 7 *Queries*. Repository background: [`08_SQL/01_Foundations_Database_Basics.md`, section SQL Query Execution Order](../../../../08_SQL/01_Foundations_Database_Basics.md#-sql-query-execution-order--the-most-critical-mental-model) (its claims about aliases, `WHERE` and `HAVING` were re-run in the demo of section 1) |
| **Time** | 2 hours lecture, 4 hours reading, 3 hours for Lab 1 (first half) |
| **Verified on** | Windows 11 Home (10.0.26200), PostgreSQL 17.4 on the course's private server, Python 3.13.14. Every output below comes from [`../labs/lab1/demo_l02.py`](../labs/lab1/demo_l02.py) (`python demo_l02.py <command>`, command named above each output), on the university data of [L01 section 3](L01_Relational_Model_And_Algebra.md#3-the-relational-model-with-a-university-you-can-trace-by-hand). |

---

## 1. Why does `where double > 8` fail? The order in which a query is evaluated

You write a query that doubles every course's credits and keeps those above 8, and you reuse the new name in the filter. PostgreSQL answers with an error. Guess why before you read on: the name `double` is right there, two words to the left.

```text
$ python demo_l02.py order
1. an alias defined in SELECT used in WHERE:
  select credits * 2 as double from course where double > 8
  ERROR: column "double" does not exist
2. the same alias in ORDER BY:
  select cid, credits * 2 as double from course order by double desc, cid limit 3
  cid | double
  ----+-------
  C4  | 12    
  C5  | 12    
  C2  | 10    
  (3 rows)
3. an aggregate in WHERE:
  ERROR: aggregate functions are not allowed in WHERE
4. a column that is neither grouped nor aggregated:
  ERROR: column "exam.grade" must appear in the GROUP BY clause or be used in an aggregate function
5. a window function in WHERE:
  ERROR: window functions are not allowed in WHERE
```

The tempting guess is that SQL reads top to bottom like a program, so a name defined earlier on the page is visible later. It does not, because the *written* order of a query has nothing to do with the order of *evaluation*. The written order was chosen to read like English ("select this from that where..."). To find the evaluation order, ask for each clause: **what does it need before it can do its job?**

1. `FROM` (with its joins) needs only the tables. It produces the rows that everything else works on. A join condition can only mention columns of the tables it joins.
2. `WHERE` throws away rows, one row at a time. It needs only the values in that row. So it cannot use an aggregate (an aggregate needs many rows together) and cannot use an alias from the select list (the select list has not been computed yet).
3. `GROUP BY` puts the surviving rows into groups. It needs the rows after `WHERE`.
4. Aggregates (`count`, `sum`) need a group. `HAVING` throws away *groups*, so it may use aggregates.
5. Window functions (L03) look at the other rows next to the current one. They need the rows left after grouping and `HAVING`, so they cannot appear in `WHERE` either.
6. `SELECT` computes the output expressions. Only now do aliases exist.
7. `DISTINCT` removes duplicate output rows, which need to exist first.
8. `ORDER BY` sorts the output; it comes after `SELECT`, so it may use aliases (example 2).
9. `LIMIT` / `OFFSET` cut the sorted list.

```mermaid
flowchart LR
    f["1 FROM + JOIN: build rows"] --> w["2 WHERE: filter rows"]
    w --> g["3 GROUP BY: form groups"]
    g --> h["4 HAVING: filter groups"]
    h --> win["5 window functions"]
    win --> s["6 SELECT: compute output columns, aliases born here"]
    s --> d["7 DISTINCT"]
    d --> o["8 ORDER BY: aliases usable"]
    o --> l["9 LIMIT and OFFSET"]
```

**How to read this diagram.** Boxes are the logical steps; arrows show which step feeds which. Anything a step needs must come from a box to its left. The thing to notice is the box "SELECT": it sits in the middle, so everything to its left (WHERE, GROUP BY, HAVING) cannot see aliases, and everything to its right (ORDER BY) can.

One caution: this is the **logical** order, the order that defines the *meaning*. The optimiser is free to run the steps in any order that gives the same answer (L10); that is exactly the freedom L01 section 5 earned for it. Example 4 above is the same story for `GROUP BY`: after grouping there is one row per group, so a bare column such as `grade` has several values in one group, and the system refuses to pick one.

Here is the order in action. "Courses with at least two passing exams": the passing test is a property of a single exam row, the count is a property of a group, so one belongs in `WHERE` and the other in `HAVING`:

```text
  select cid, count(*) n from exam where grade <= 4.0 group by cid having count(*) >= 2 order by cid
  cid | n
  ----+--
  C1  | 4
  C2  | 2
  C4  | 3
  C5  | 2
```

Walk through C2, which has three exam rows: Ines 2.3, Jonas 5.0 (attempt 1), Jonas 3.0 (attempt 2). `WHERE` removes the 5.0 row, then grouping on C2 leaves two rows, and `HAVING` sees `count(*) = 2` and keeps the group. Moving `grade <= 4.0` into `HAVING` would be an error, and moving `count(*) >= 2` into `WHERE` would be an error too.

**In short:** each clause can use only what earlier clauses have produced; `WHERE` works on rows, `HAVING` on groups, and aliases exist only after `SELECT`.

## 2. Joins in SQL, and the two places a condition can live

Suppose the registrar asks for "every student with their passing exams, including students who have none". That sentence says *every student*. Which join keeps students without a partner? The same four joins as in L01, now in SQL: `join` (inner), `left join`, `right join`, `full join`. On the course and professor tables:

```text
$ python demo_l02.py joins
inner, left and full join of course with professor (7 courses, 4 professors, C6 has pid NULL, Ilves teaches nothing):
  course join       professor: 6 rows
  course left join  professor: 7 rows
  course right join professor: 7 rows
  course full join  professor: 8 rows
```

Predict before the next number: the same left join, with the passing condition written in `ON` and in `WHERE`.

```text
students with their passing exams, two placements of the condition grade <= 4.0:
  condition in ON   : 13 rows; students present: 8
  condition in WHERE: 11 rows; students present: 6
  students missing with WHERE: ['6', '8']
```

The two queries are

```sql
select s.sid, e.cid from student s left join exam e on e.sid = s.sid and e.grade <= 4.0
select s.sid, e.cid from student s left join exam e on e.sid = s.sid where e.grade <= 4.0
```

and differ in what the clause *does*. `ON` says **which pairs match**. A student with no matching exam still survives, padded with NULL, because that is what a left join promises. `WHERE` runs *afterwards* (step 2 of the evaluation order), on the already padded rows: for Nils (6) and Pavel (8) the padded row has `grade = NULL`, so `NULL <= 4.0` is unknown, and `WHERE` keeps only true. They vanish, and the "left join" has silently become an inner join. That is the algebra counterexample of L01 section 5 in SQL clothes. The tempting wrong guess is that the two placements are interchangeable "because they are both conditions". For inner joins they are; for the preserved side of an outer join they are not.

The same fact gives the standard way to find rows *without* a partner, the **anti-join**. Put the join in `ON`, then keep exactly the padded rows, which are recognisable by a NULL in a column that can never be NULL in a real match (a key):

```text
find the students WITHOUT a passing exam: the anti-join pattern
  sid
  ---
  6  
  8  
  (2 rows)
  the same with not exists:
  sid
  ---
  6  
  8  
  (2 rows)
```

`not exists (select 1 from exam e where e.sid = s.sid and e.grade <= 4.0)` says the same thing directly and is usually clearer; L03 explains how the system runs it.

**Natural join and why to avoid it.** `natural join` joins on all columns with the same name. It looks like the algebra operator ⋈ of L01, and the dangers are exactly the ones that operator hides:

```text
$ python demo_l02.py natural
student natural join professor (both have a column `name`):
  rows: 0
  it joined on: ['name']

course natural join professor today: 6 rows (joins on pid)
somebody adds a column course.dept:   4 rows - now it also joins on dept
and the explicit join is unaffected:   6 rows
```

Students and professors share only the column name `name`, so the "natural" join compared student names with professor names and found no equal pair. And a harmless-looking `alter table course add column dept` changed the meaning of a query that nobody touched: Wu's two courses no longer match, because Wu is in Math and every course was stamped 'CS'. **Rule: write joins with `join ... on` and list the columns.** A join's meaning must not depend on the columns of tables you might change later.

**In short:** `ON` decides which rows match, `WHERE` filters what is left; on the preserved side of an outer join the two are not the same, and `natural join` hands the choice of columns to whoever edits the schema.

🔬 **Section Challenge — evaluation order and joins**

**Challenge 1 (Debug):** A report lists each course with its number of passing exams: `select c.cid, count(*) from course c left join exam e on e.cid = c.cid where e.grade <= 4.0 group by c.cid`. Courses C3, C6 and C7 are missing. Why, and what is the repair?

**Challenge 2 (Predict):** Why is `select cid, count(*) from exam group by cid order by count(*) desc` legal although `count(*)` is not in the select list?

<details><summary>Answer</summary>

1. Same mechanism as the `ON`/`WHERE` example. C6 and C7 have no exams at all, so the padded row has `grade = NULL` and `WHERE` drops it. C3 has one exam with grade NULL (Ines, not graded yet) which `NULL <= 4.0` also rejects. Move the condition into `ON`: `left join exam e on e.cid = c.cid and e.grade <= 4.0`, and count a column of `e` that is not NULL in a real match: `count(e.cid)`. `count(*)` would count the padded row as 1 and report 1 passing exam for C6 instead of 0.
2. `ORDER BY` runs after grouping (step 8), so it can compute aggregates of the groups just as `SELECT` can; it needs no alias.

</details>

## 3. Three-valued logic: what "unknown" does

Ines's exam in C3 has not been graded, so its grade is NULL. Is that exam a pass? Is it a fail? Neither answer is justified. The database cannot lie in either direction, so it needs a third answer: **unknown**. Every comparison with NULL is unknown: `grade <= 4.0`, `grade = NULL`, even `NULL = NULL` (do two unknown values equal each other? We do not know).

How should `AND`, `OR` and `NOT` treat unknown? Do not memorise a table; derive it. Read *unknown* as "it is true or false and I cannot tell which", and ask whether the answer is the same either way:

- `false AND unknown`: whichever the unknown is, the result is false. So the answer is **false**.
- `true AND unknown`: true if the unknown is true, false if it is false. The answer depends, so it is **unknown**.
- `true OR unknown`: true either way: **true**. `false OR unknown`: depends: **unknown**.
- `NOT unknown`: the opposite of "can't tell" is "can't tell": **unknown**.

The server confirms this, in all nine combinations:

```text
$ python demo_l02.py tvl
  a     | b     | a AND b | a OR b
  ------+-------+---------+-------
  true  | true  | true    | true  
  true  | false | false   | true  
  true  | u     | u       | true  
  false | true  | false   | true  
  false | false | false   | false 
  false | u     | false   | u     
  u     | true  | u       | true  
  u     | false | false   | u     
  u     | u     | u       | u     
  a     | NOT a
  ------+------
  true  | false
  false | true 
  u     | u    
comparisons: 1 = NULL, NULL = NULL, NULL is null, NULL is not distinct from NULL
  1 = NULL | NULL = NULL | IS NULL | IS NOT DISTINCT
  ---------+-------------+---------+----------------
  u        | u           | true    | true           
```

The only way to *ask* whether a value is NULL is `IS NULL`, or `IS DISTINCT FROM` / `IS NOT DISTINCT FROM`, which treat NULL like an ordinary value. In every condition of a query the rule is: **`WHERE`, `ON`, `HAVING` keep a row only when the condition is true**. Unknown goes the same way as false. Now look at five places where this changes results.

```mermaid
flowchart TB
    cond["condition on one row"] --> t{"true, false or unknown?"}
    t -->|"true"| keep["WHERE, ON, HAVING keep the row"]
    t -->|"false"| drop["row dropped"]
    t -->|"unknown"| drop2["row dropped by WHERE, ON, HAVING"]
    t -->|"unknown"| ok["CHECK constraint accepts the row"]
    t -->|"false"| rej["CHECK constraint rejects the row"]
```

**How to read this diagram.** The condition on one row is evaluated to one of three values. The three boxes at the top right say what filters do: only true survives. The two boxes at the bottom say what a `CHECK` constraint does: it rejects only false, so unknown is accepted. The thing to notice is that the same value, unknown, lands on opposite sides depending on who asks: a filter wants evidence *for* the row, a constraint wants the absence of evidence *against* it.

**(a) `WHERE`.** There are 4 CS students, 3 non-CS students with a major, and Nils with no major. The condition `major = 'CS' or major <> 'CS'` looks like it must hold for everyone. It returns 7 rows: for Nils both parts are unknown, and `unknown OR unknown` is unknown. `IS DISTINCT FROM` returns 4 (the three non-CS students and Nils):

```text
  major = 'CS' or major <> 'CS' : 7 rows (not 8)
  major is distinct from 'CS'   : 4 rows
```

**(b) `CHECK`.** A constraint `check (x <= 4)` accepts NULL: nobody can show it is violated.

```text
  insert x = 7:  ERROR: new row for relation "g" violates check constraint "g_x_check"
  insert x = NULL:  no error
```

If NULL must not be accepted, say `not null` as well.

**(c) `NOT IN`.** Which professors teach no course? The natural query is `select name from professor where pid not in (select pid from course)`. Ilves teaches nothing, so the answer should be Ilves. The result is empty. Derive why: `4 not in (1, 1, 2, 3, 3, NULL, 2)` is `4 <> 1 and 4 <> 1 and ... and 4 <> NULL`. The last factor is unknown; every other is true; `true AND unknown` is unknown; the row is dropped. **One NULL in the subquery makes `NOT IN` return no rows at all**. `C6.pid` is NULL, which is not a silly case: it means "no professor assigned yet".

```text
NOT IN with a NULL in the list.  professors who teach no course:
  not in (select pid from course)  : []  <- Ilves is missing!
  not exists                       : [['Ilves']]
  not in with the NULL filtered    : [['Ilves']]
```

`NOT EXISTS` is the safe form because it asks whether a *row exists*, which is never unknown. The same trap with `IN` is mild: `x in (..., NULL)` is true when a real match exists and unknown otherwise, which a filter treats like false anyway.

**(d) Aggregates.** An aggregate ignores NULL inputs, except `count(*)`, which counts rows.

```text
  count(*) | count(grade) | avg(grade) | sum(grade)
  ---------+--------------+------------+-----------
  14       | 13           | 2.592      | 33.7      
  on an empty set:
  count(*) | count(grade) | sum(grade) | avg(grade)
  ---------+--------------+------------+-----------
  0        | 0            | NULL       | NULL      
```

The average is 33.7 / 13, not 33.7 / 14: Ines's ungraded exam is not part of the average. On an empty input, `count` is 0 but `sum` and `avg` are NULL, not 0: the sum of nothing is "nothing known". If you want 0, write `coalesce(sum(grade), 0)`.

**(e) `UNIQUE`, `DISTINCT`, `GROUP BY`.** NULL = NULL is unknown, so a `UNIQUE` constraint cannot say two NULLs are equal, and it accepts any number of them. But `DISTINCT`, `GROUP BY` and `UNION` do treat NULLs as *equal* to each other, otherwise you could not put them into one group:

```text
  unique (k) accepts rows with k = 1, NULL, NULL: [['1', '1'], [None, '2'], [None, '3']]
  unique nulls not distinct (PostgreSQL 15+): insert NULL twice ->  ERROR: duplicate key value violates unique constraint "u2_k_key"
  select distinct major from student: 4 rows, group by major: 4 groups
```

SQL's rule of thumb: *comparisons* with NULL are unknown, *grouping* treats NULLs as one value. PostgreSQL 15 added `unique nulls not distinct` for the case where you want a single NULL.

**In short:** unknown is a third truth value that filters treat as false and constraints treat as true; in `NOT IN` it silently empties the result, and aggregates skip it.

🔬 **Section Challenge — NULL**

**Challenge 3 (Predict):** A table `t(x)` holds 1, 2, NULL. How many rows do `x = x`, `x is not distinct from x`, `x not in (1)` and `x <> 1 or x is null` return?

**Challenge 4 (Explain):** `select avg(grade) from exam where cid = 'C9'` returns one row. What is in it, and why is the answer not "no rows"?

<details><summary>Answer</summary>

3. `x = x`: 2 rows (NULL = NULL is unknown). `x is not distinct from x`: 3 rows. `x not in (1)`: 1 row, x = 2 (for NULL: `NULL <> 1` is unknown). `x <> 1 or x is null`: 2 rows (2, and NULL through the second part).
4. One row with NULL. An aggregate without `GROUP BY` forms one group over *all* rows, and a group of zero rows still exists: `count` is 0 and `avg` is NULL (the table above). With `GROUP BY cid` and no matching rows you would get no rows, since no group would be formed.

</details>

## 4. Grouping, `DISTINCT` and fan-out: the wrong sum that looks right

The registrar wants for each student the number of enrolments and the number of exams. Writing the query the usual way, joining both child tables to `student`, gives the following. The true answer is in the next line: Ines 3 and 3, Jonas 3 and 3, Kira 3 and 3, Lukas 2 and 2, Mara 2 and 1, Nils 1 and 0.

```text
$ python demo_l02.py fanout
  join both child tables to the parent (each pair of enrolment row and exam row of one student becomes a row):
  sid | n_enrol | n_exam
  ----+---------+-------
  1   | 9       | 9     
  2   | 9       | 9     
  3   | 9       | 9     
  4   | 4       | 4     
  5   | 2       | 2     
  6   | 1       | 0     
```

Nothing failed; the numbers are plausible and wrong. Follow Ines through the join. `student ⟕ enrolment` gives three rows (her three enrolments). Each of these three rows is then joined with *every* exam row of Ines, three of them, so three rows become nine. Each enrolment is now counted once per exam, and each exam once per enrolment. This is **fan-out**: when a parent has several rows in each of two *unrelated* child tables, a join creates every combination (L01's Cartesian product, hiding inside a join).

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

**How to read this diagram.** The left box is one parent; the middle column are its three enrolment rows; the right column are its three exam rows. Each arrow between the middle and right column is one row of the joined result: nine arrows. The thing to notice is that exam C1 is reached three times (once from each enrolment), although nothing connects an enrolment to an exam except the student. Counting rows of the join therefore counts pairs, not enrolments and not exams.

A sum shows the damage with money: credits of the enrolled courses of three students (Ines should have 4 + 5 + 5 = 14):

```text
  sid | credits | joined_rows
  ----+---------+------------
  1   | 42      | 9          
  2   | 45      | 9          
  4   | 20      | 4          
  truth: Ines 14, Jonas 15, Lukas 10
```

Ines's 14 became 42 = 3 · 14, because each enrolment row was repeated for each of her three exams. In reports about invoices and payments this is how revenue gets tripled without any error message. Four repairs (the demo runs all of them; Fix 1 and Fix 3 are shown, Fix 2 only gives the right counts):

```text
Fix 1: aggregate each child table BEFORE joining (one row per student on each side):
  sid | n_enrol | n_exam
  ----+---------+-------
  1   | 3       | 3     
  2   | 3       | 3     
  3   | 3       | 3     
  4   | 2       | 2     
  5   | 2       | 1     
  6   | 1       | 0     
  (6 rows)
Fix 3: one scalar subquery per child table, evaluated per parent row (correct for sums too):
  sid | n_enrol | n_exam | credits
  ----+---------+--------+--------
  1   | 3       | 3      | 14     
  2   | 3       | 3      | 15     
  4   | 2       | 2      | 10     
  6   | 1       | 0      | 4      
  (4 rows)
Fix 4: do not join a table the question does not need (credits need only enrolment and course):
  sid | credits
  ----+--------
  1   | 14     
  2   | 15     
  4   | 10     
  6   | 4      
  (4 rows)
```

Fix 2 (`count(distinct <key of the child row>)`, run in the same demo) also gives the right counts, but only counts: for sums, DISTINCT removes equal *values*, not duplicate *rows*.
Why does `sum(distinct credits)` not work as a repair of the sum? Ines's enrolments have credits 4, 5, 5; `sum(distinct credits)` is 4 + 5 = 9, because DISTINCT merges the two *different courses* that happen to have equal credits. The distinctness must be about the identity of the row (the key), and `sum` takes a value, not a row. **Fix 1 is the one that always works**: after the pre-aggregation each side has exactly one row per student, so the join is one-to-one and there is nothing to multiply.

Related, shorter rules about `GROUP BY`: every select item must be a grouping column or inside an aggregate (section 1); `count(distinct x)` counts non-NULL distinct values; `select distinct` followed by an `order by` expression must have the expression in the select list; and `distinct` after a join is **not** a fix for fan-out, because it removes duplicate output rows but cannot tell you which of the multiplied rows was real. Using `DISTINCT` to make a wrong query look right is the commonest SQL review finding.

**In short:** a join of a parent to two independent child tables multiplies rows; aggregate each child to one row per parent first, then join.

## 5. Set operations and their multiplicities

Suppose you want the majors that students have and professors' departments share. `UNION`, `INTERSECT` and `EXCEPT` are the set operators of L01, and each comes in two forms, one that works on **sets** (removes duplicates) and one with `ALL` on **bags** (keeps them). Guess first with 4 CS students, 2 Math, 1 Physics and 1 NULL major against departments CS, CS, Math, Math. For `intersect all`, how many CS rows? Many people say 4 (all students); the rule is the **minimum** of the two multiplicities, 2.

```text
$ python demo_l02.py setops
  union          ['CS', 'Math', 'Physics', 'NULL']
  union all      ['CS', 'CS', 'CS', 'CS', 'CS', 'CS', 'Math', 'Math', 'Math', 'Math', 'Physics', 'NULL']
  intersect      ['CS', 'Math']
  intersect all  ['CS', 'CS', 'Math', 'Math']
  except         ['Physics', 'NULL']
  except all     ['CS', 'CS', 'Physics', 'NULL']
  precedence: select 1 union select 2 intersect select 2 -> ['1', '2'] (intersect binds tighter: 1 union (2 intersect 2));  select 1 union select 2 except select 2 -> ['1'] (left to right)
```

Read each against the multiplicities (4, 2, 1, 1 for CS, Math, Physics, NULL on the left; 2, 2 for CS, Math on the right): `union all` adds (CS 4 + 2 = 6, Math 2 + 2 = 4); `intersect all` takes the minimum (CS 2, Math 2); `except all` subtracts and stops at zero (CS 4 − 2 = 2, Math 2 − 2 = 0, Physics 1, NULL 1); the plain forms first reduce each side to a set. Note that NULL appears in the `union` and `except` results, as one value: set operators, like `GROUP BY`, treat NULLs as equal.

Two practical points. **`UNION ALL` is cheaper than `UNION`**, because `UNION` must remove duplicates (sort or hash, L09); use `ALL` when the inputs cannot overlap, or when duplicates are wanted. **Precedence:** `INTERSECT` binds tighter than `UNION` and `EXCEPT`, which run left to right; write parentheses whenever you mix them.

**In short:** `ALL` means bag arithmetic (add, minimum, subtract) and is faster; without it, each side is made a set first.

## 6. `ORDER BY`, ties and paging through a table that changes

A page lists the best exam results, two to a page. Which two? The grade 1.7 occurs four times (Ines C1, Kira C5, Mara C1, Olga C5) and the order of equal rows is not defined by `ORDER BY grade`. Run the query, then run it again on a copy of the same rows stored in a different physical order:

```text
$ python demo_l02.py ties
  select sid, cid, grade from exam where grade is not null order by grade limit 2
  sid | cid | grade
  3   | C4  | 1.0  
  1   | C1  | 1.7  
  tie broken explicitly (grade, sid, cid):
  3   | C4  | 1.0  
  1   | C1  | 1.7  
  the same rows stored in another physical order (a copy made with `order by sid desc`), the first query again:
  3   | C4  | 1.0  
  7   | C5  | 1.7  
```

Same data, same query, different second row. The standard allows either, and PostgreSQL's sort returns whichever tied row comes first from its input, which depends on where rows happen to lie on disk, on the plan, and on a concurrent `VACUUM`. **A query that fixes an order must end `order by` with a unique key** (here `grade, sid, cid`, the primary key of exam being `(sid, cid, attempt)`; add `attempt` if one student may repeat). Two more rules: in PostgreSQL `NULL` sorts as the largest value (last with `asc`, first with `desc`), and `nulls first` / `nulls last` override that.

```text
  NULL sorts as larger than everything in ascending order:
  sid | cid | grade
  ----+-----+------
  1   | C3  | NULL 
  2   | C2  | 5.0  
  4   | C1  | 5.0  
  (3 rows)
  sid | cid | grade
  ----+-----+------
  1   | C3  | NULL 
  3   | C4  | 1.0  
  1   | C1  | 1.7  
  (3 rows)
```

**Paging.** A feed shows posts newest first, three to a page. The usual implementation is `limit 3 offset 3*(page-1)`. Guess first what happens if a new post arrives between the request for page 1 and the request for page 2.

```text
$ python demo_l02.py paging
  page 1 : ['10', '9', '8']  (before the insert)
  page 2 : ['8', '7', '6']  (after the insert of id 11)  -> id 8 is shown twice
  now with a delete of id 9 between the two requests:
  page 1 : ['10', '9', '8']
  page 2 : ['6', '5', '4']  -> id 7 was never shown (skipped)
```

`OFFSET 3` means "throw away the first three rows *of the current result* and then take three". When post 11 arrives, the old rows shift one place down, so the third row of page 1 becomes the fourth and shows up again. When post 9 is deleted, rows shift up, and post 7 moves into the part that `OFFSET` throws away: it is never seen. The pages describe positions, and positions move.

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

**How to read this diagram.** Time runs downwards. The reader fetches page 1 and receives 10, 9, 8. Then a delete shifts the positions. The second request, written with an offset, counts from the new top and therefore skips 7. The third request in the diagram asks a different question: "rows after the last one I saw". The thing to notice is that the keyset request carries the reader's *position in the data* (the last id), not a position in the list.

**Keyset pagination** ("seek method") remembers the last key of the previous page and asks for `where id < 8 order by id desc limit 3`. It repeats nothing and skips nothing that existed on both requests (the deleted post is gone):

```text
keyset pagination: remember the last id of page 1 and ask for id < last
  page 1 : ['10', '9', '8']
  page 2 : ['7', '6', '5']  (an insert and a delete happened in between: nothing shown twice, nothing skipped, except the deleted row)

cost of page 2000 (3 rows per page) of a feed of 10,000 posts, rows the index scan hands to the Limit node:
  offset 5997        Index Only Scan        rows produced by the scan: 6000
  keyset id < 4003   Index Only Scan        rows produced by the scan: 3
```

It is also cheaper: the offset query had to produce 6,000 rows from the index to hand 3 of them on (the other 5,997 are thrown away), while the keyset query over the same index produced 3 rows, because it starts directly at the right place (L08). The price is that you can only go to the next page, not to "page 17", and the sort key must be unique; with ties, use the pair `(created_at, id)` and a row comparison `where (created_at, id) < (?, ?)`.

**In short:** without a unique last sort key the order of ties is an accident, and `OFFSET` pages move when data changes; remember the last key instead.

🔬 **Section Challenge — fan-out, ordering and paging**

**Challenge 5 (Trace):** Student 5 (Mara) has 2 enrolments and 1 exam. In the two-child join of this section, how many joined rows does she contribute? What about Nils (6)?

**Challenge 6 (Design):** A query needs, per course, the number of enrolled students and the average passing grade. Which two rows sets would you aggregate first, and what would you join them on?

**Challenge 7 (Design):** A feed is sorted by `created_at desc`, and many posts share the same second. Write the `where` and `order by` of the keyset query for the next page, given the last row `(t, i)` of the previous page.

**Challenge 8 (Predict):** Page 1 is read with offset, then *three* posts are inserted, then page 2 is read with offset (3 per page). What does the reader see on page 2?

<details><summary>Answer</summary>

5. Mara: 2 · 1 = 2 joined rows (as the table shows: 2 and 2). Nils: his one enrolment has no exam, the left join pads it with NULL, giving 1 row with `n_exam` 0. When one side has zero partners the padded row counts once, so the product rule is max(1, k) per side.
6. Aggregate `enrolment` by `cid` (`count(*)`), and aggregate `exam where grade <= 4.0` by `cid` (`avg(grade)`). Join both to `course` on `cid`, with `left join`, so a course with no enrolment or no passing exam is kept, and `coalesce` the count to 0.
7. `where (created_at, id) < (t, i) order by created_at desc, id desc limit 3`. The pair comparison is lexicographic: `created_at < t`, or equal times and `id < i`. The order and the comparison must use the same columns in the same direction.
8. Everything of page 1 again: three new rows push all of page 1 down by three, so page 2 (offset 3) shows exactly the three rows the reader saw before.

</details>

## 7. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| `NOT IN (subquery)` returns nothing | One NULL in the subquery makes every comparison unknown | `select count(*) from (subquery) t where x is null` | Use `NOT EXISTS`, or filter `where x is not null` inside the subquery |
| Totals are 2 or 3 times too large | Join of a parent to two child tables multiplies rows | Compare `count(*)` after the join with the sum of child counts | Aggregate each child before joining, or use one scalar subquery per child |
| An outer join drops rows | The condition on the optional side is in `WHERE` | Move it to `ON` and compare counts | Keep join conditions in `ON`; use `WHERE x is null` only for the anti-join |
| A query changed behaviour after a column was added | `natural join` picked up the new same-named column | `\d` the tables and list shared names | Write `join ... on`, never `natural join` |
| Pages repeat or skip rows | `OFFSET` positions move when rows are inserted or deleted | Insert a row between two page requests in a test | Keyset pagination on a unique sort key |
| The "top 10" changes from run to run | Ties at the cut-off and no unique last sort key | Run twice on a copy in another physical order | End `order by` with the primary key |
| Averages look wrong | Ungraded rows are NULL and skipped; `avg` is not over all rows | Compare `count(*)` and `count(col)` | Decide what NULL means (not graded yet, zero, absent) and say so with `coalesce` or `where` |
| `unique` column has several NULLs | `NULL = NULL` is unknown, so uniqueness is not violated | `select col, count(*) ... where col is null` | `unique nulls not distinct` (PG 15+), or `not null` |

## 8. Summary

- A query is evaluated in the order its clauses need: rows (`FROM`, `WHERE`), groups (`GROUP BY`, `HAVING`, aggregates), then output (`SELECT`, `DISTINCT`, `ORDER BY`, `LIMIT`); aliases are visible only after `SELECT`.
- Inner joins treat `ON` and `WHERE` alike; outer joins do not. `NOT EXISTS` and the `left join ... is null` pattern are the anti-join. Avoid `natural join`.
- Three-valued logic: filters keep only true, constraints reject only false, `NOT IN` plus one NULL returns nothing, aggregates skip NULL, grouping treats NULLs as equal.
- A join of a parent to two child tables multiplies rows; pre-aggregate each side. `DISTINCT` hides fan-out; it does not fix it.
- Set operators have bag forms with `ALL` (add, minimum, subtract). Always end `ORDER BY` with a unique key, and page by key, not by offset.

**Next:** [L03](L03_Subqueries_Recursion_And_Window_Functions.md) adds subqueries, recursion (the fixpoint L01 asked for) and window functions.

## 9. Reading

- DSC Ch 3 *Introduction to SQL*; PG Ch 7 *Queries* (the syllabus lists the verified titles).
- Repository background, checked against this lecture's demos: [`08_SQL/01_Foundations_Database_Basics.md`, section SQL Query Execution Order](../../../../08_SQL/01_Foundations_Database_Basics.md#-sql-query-execution-order--the-most-critical-mental-model) (its claims about aliases, `WHERE` and `HAVING` were re-run in the demo of section 1).
- Do next: [Lab 1](../labs/LAB1_SQL_Queries.md), queries q01-q13.
