> **Navigation**: [← B3-DB syllabus](../README.md) · Week 2 · Lectures: [L01](../lectures/L01_Relational_Model_And_Algebra.md), [L02](../lectures/L02_SQL_Queries_Joins_Grouping_And_NULL.md) · Exercises: [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md)

# Lab 1 — SQL Queries, Joins and NULL

| | |
| --- | --- |
| **Goal** | Write thirteen queries on the university database: filters, an outer join, anti-joins that survive NULL, a division, sums that survive fan-out, and aggregates that survive empty groups. The grader runs each query on nine different generated databases and compares the rows with a computation in Python. |
| **Outcomes tested** | B3-DB outcome 1 (express queries in SQL, predict the result in the presence of NULL and duplicates) |
| **Time** | about 5 hours |
| **Environment** | PostgreSQL 15 or newer and Python 3.10 or newer, set up as in the [syllabus](../README.md#lab-environment). Nothing is downloaded. No check depends on speed: the 5-second statement timeout only stops runaway queries. |
| **Files** | Everything is in [`lab1/`](lab1/). The data: [`data/university.sql`](data/university.sql). **Your file: [`lab1_student.sql`](lab1/lab1_student.sql).** Grader: [`check_lab1.py`](lab1/check_lab1.py) with its helper [`sqlgrade.py`](lab1/sqlgrade.py). Wrong solutions to try it on: [`mutants/`](lab1/mutants/). Test of the grader: [`test_lab1.py`](lab1/test_lab1.py). The algebra evaluator of L01: [`algebra.py`](lab1/algebra.py). |
| **Graded by** | `python check_lab1.py lab1_student.sql` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | Windows 11 Home (10.0.26200), PostgreSQL 17.4 (course server), Python 3.13.14. The generated databases use fixed seeds, so every number below must match yours exactly. |

## Setup

Work on a copy so that the repository stays clean. Copy this course's whole `labs/` folder (the scripts find `pgcourse.py` and `data/` one level above `lab1/`) and work there:

```bash
cp -r labs ~/db-labs && cd ~/db-labs
python check_setup.py                       # must end with RESULT: ALL PASS
python pgcourse.py run data/university.sql lab
```

The `psql` prompt of `python pgcourse.py psql` is handy for trying a query before pasting it into the answer file; `\q` leaves it. All commands below run from `~/db-labs` unless a `cd` says otherwise.

## Step 1: read the data and trace three queries

Run the first step file and compare with the output:

```bash
python pgcourse.py run lab1/step1_explore.sql lab
```

```text
 sid | name  |  major  
-----+-------+---------
   1 | Ines  | CS
   2 | Jonas | CS
   3 | Kira  | Math
   4 | Lukas | Math
   5 | Mara  | CS
   6 | Nils  | 
   7 | Olga  | Physics
   8 | Pavel | CS
(8 rows)

 cid |      title      | pid 
-----+-----------------+-----
 C1  | Programming     |   1
 C2  | Data Structures |   1
 C3  | Databases       |   2
 C4  | Linear Algebra  |   3
 C5  | Analysis        |   3
 C6  | Logic           |    
 C7  | Compilers       |   2
(7 rows)

 name  | cid | grade 
-------+-----+-------
 Jonas | C1  |   2.3
 Jonas | C2  |   5.0
 Jonas | C2  |   3.0
(3 rows)
```

**Check.** Nils's major and C6's professor print as empty: that is NULL. Jonas has two rows for C2 (attempt 1 failed with 5.0, attempt 2 passed with 3.0). Keep both facts in mind: they are the traps behind q04, q07, q09 and q11.

## Step 2: predict, then run: `NOT IN` against `NOT EXISTS`

Both queries ask for the professors who teach no course. **Before you run them, write down how many rows each returns.** Then:

```bash
python pgcourse.py run lab1/step2_not_in.sql lab
```

```text
 pid | name 
-----+------
(0 rows)

 pid | name  
-----+-------
   4 | Ilves
(1 row)
```

**Check.** If you predicted one row for both, re-read [L02 section 17](../lectures/L02_SQL_Queries_Joins_Grouping_And_NULL.md#17-place-3-not-in-and-the-null-that-empties-the-result): course C6 has `pid` NULL, so `4 not in (1, 1, 2, 3, 3, NULL, 2)` is unknown. Write one sentence in your notes that explains which row of `course` causes the empty result.

## Step 3: predict, then run: counting through two child tables

Student 1 (Ines) has 3 enrolments and 2 passed exams (C3 has no grade yet). **Predict** `n_enrol` and `n_passed` in the first query, which joins both child tables, then run:

```bash
python pgcourse.py run lab1/step3_fanout.sql lab
```

```text
 sid | n_enrol | n_passed 
-----+---------+----------
   1 |       6 |        6
   2 |       6 |        6
   5 |       2 |        2
(3 rows)

 sid | n_enrol | n_passed 
-----+---------+----------
   1 |       3 |        2
   2 |       3 |        2
   5 |       2 |        1
(3 rows)
```

**Check.** Explain why Ines gets 6 and 6 in the first query (3 enrolments times 2 passed exams = 6 rows), why Mara gets 2 and 2 (2 times 1 = 2, a coincidence that hides the bug), and why the second query is immune. This is q12.

## Step 4: division with a double negation

"Passed every course of professor 3 (Wu)": there must be **no** course of Wu that the student has **not** passed.

```bash
python pgcourse.py run lab1/step4_division.sql lab
```

```text
 sid | name 
-----+------
   3 | Kira
   7 | Olga
(2 rows)

 students_qualifying 
---------------------
                   8
(1 row)
```

**Check.** The second query uses professor 4, who teaches nothing: all 8 students qualify, including Pavel, who has not taken an exam. Is that the answer you want? For q10 the task says yes. Compare with the algebra division of L01 sections 13–15 (`python demo_l01.py division`), which would not list Pavel: write down why.

## Step 5: the graded task

Open [`lab1_student.sql`](lab1/lab1_student.sql). Each marker `-- q01` ... `-- q13` is followed by the task in a comment; write exactly one query below it.

| Task | What it asks | What it tests |
| --- | --- | --- |
| q01 | Students who started in 2023 or later | filter, projection |
| q02 | Courses with at least 5 credits, in a fixed order | `ORDER BY` with a tie-break |
| q03 | The majors, each once, 'undeclared' for NULL | `DISTINCT`, `COALESCE` |
| q04 | Students whose major is not 'CS' | comparison with NULL |
| q05 | Enrolments per student, 0 allowed | outer join, `count(column)` |
| q06 | Courses nobody is enrolled in | anti-join |
| q07 | Professors who teach no course | anti-join and a NULL in the other table |
| q08 | Course with professor name or 'unstaffed' | outer join, `COALESCE`, order |
| q09 | Distinct students who passed, per course, 0 allowed | filter in `ON`, `count(distinct)` |
| q10 | Students who passed every course of professor 1 | division, empty divisor |
| q11 | Credits of the distinct passed courses per student | fan-out through retakes |
| q12 | Enrolments and passed exam rows per student | two child tables |
| q13 | Exam rows, graded rows and average grade per course | aggregates and NULL, empty groups |

Run the checker on the starter first. Every task must fail:

```bash
cd lab1 && python check_lab1.py lab1_student.sql
```

```text
[FAIL] q01 filter and project: no query written (the part after the marker is empty)
[FAIL] q02 ORDER BY with a fixed order: no query written (the part after the marker is empty)
[FAIL] q03 DISTINCT and COALESCE: no query written (the part after the marker is empty)
[FAIL] q04 NULL in a comparison: no query written (the part after the marker is empty)
[FAIL] q05 outer join and count of a column: no query written (the part after the marker is empty)
[FAIL] q06 anti-join (course without enrolment): no query written (the part after the marker is empty)
[FAIL] q07 anti-join with NULL in the subquery: no query written (the part after the marker is empty)
[FAIL] q08 outer join with a default: no query written (the part after the marker is empty)
[FAIL] q09 count distinct over a filtered join, zero kept: no query written (the part after the marker is empty)
[FAIL] q10 division: passed every course of professor 1: no query written (the part after the marker is empty)
[FAIL] q11 fan-out safe sum over distinct passed courses: no query written (the part after the marker is empty)
[FAIL] q12 two child tables of one parent: no query written (the part after the marker is empty)
[FAIL] q13 aggregates and NULL: no query written (the part after the marker is empty)
RESULT: SOME FAILED
```

Work through the tasks in order; run the checker after each one, because the grader checks them independently. When a query is wrong the line names **the first dataset where it differs, the property of that dataset, and the first differing row**, for example `dataset 'empty' (every table is empty): got 2 rows, expected 0; first unexpected row (C6)`. Read the property first: it tells you which case you forgot (empty table, NULL, tie, retake). The checker never prints the right query. When all thirteen are right it prints

```text
RESULT: ALL PASS
```

and exits with code 0.

## How the grader decides what is correct

- It builds nine databases in schemas `ds1` ... `ds9` of one database: the university example; all tables empty; students without any exam; NULL grades, NULL majors, NULL course professors and a professor without a course; only the grades 2.3 and 5.0 with many retakes and equal credits; two random databases (seeds 11 and 12); a database where professor 1 teaches nothing; one where every student passed both courses of professor 1, some on a retake and one twice.
- For each task it extracts the text after the marker, checks that it is **one** `SELECT` or `WITH` statement, runs it with `search_path` set to the schema, in a session with `default_transaction_read_only = on` and `statement_timeout = 5000` ms, and reads the rows.
- The expected rows come from a **Python computation on the same rows** (there is no stored reference query), written independently of any SQL. Numbers are compared as numbers (`2.30`, `2.3` and `2.3000` are equal), text as text, NULL as NULL.
- Rows are compared as a **bag** (a row that should occur twice must occur twice), except q02 and q08, where the order is part of the task and the first row that differs is reported.
- A query that raises an SQL error or runs into the timeout fails with that message, never with a traceback.

## How the grader was tested

Three tests, repeated by `python test_lab1.py` (it takes a few minutes): the empty starter, a set of plausible wrong solutions in [`mutants/`](lab1/mutants/) (each file holds one wrong query that replaces the correct one in an otherwise correct file), and the reference solution below, which the test extracts from this page.

| Mutant | The mistake | First FAIL line |
| --- | --- | --- |
| `m01_not_in_with_null.sql` | `not in` with a NULL in the subquery | `q07 anti-join with NULL in the subquery: dataset 'university' (the 55-row example database of L01): got 0 rows, expected 1; first missing row (4)` |
| `m02_inner_join_loses_zero.sql` | inner join instead of left join: students without enrolment vanish | `q05 outer join and count of a column: dataset 'university' (the 55-row example database of L01): got 7 rows, expected 8; first missing row (8, 0)` |
| `m03_fanout_counts.sql` | both child tables joined to the student: counts multiply | `q12 two child tables of one parent: dataset 'university' (the 55-row example database of L01): got 8 rows, expected 8; first missing row (1, 3, 2); first unexpected row (1, 6, 6)` |
| `m04_where_drops_zero_courses.sql` | passing condition in `where`: courses without a passing exam vanish | `q09 count distinct over a filtered join, zero kept: dataset 'university' (the 55-row example database of L01): got 4 rows, expected 7; first missing row (C3, 0)` |
| `m05_not_equal_loses_null.sql` | `major <> 'CS'` drops the NULL major | `q04 NULL in a comparison: dataset 'university' (the 55-row example database of L01): got 3 rows, expected 4; first missing row (6)` |
| `m06_division_as_exists.sql` | "passed some course of professor 1" instead of "every" | `q10 division: passed every course of professor 1: dataset 'university' (the 55-row example database of L01): got 4 rows, expected 2; first unexpected row (3)` |
| `m07_sum_counts_retakes.sql` | credits summed per passed exam row: a retake counts twice | `q11 fan-out safe sum over distinct passed courses: dataset 'nulls' (NULL grades, NULL majors, courses with pid NULL, a professor without courses): got 14 rows, expected 14; first missing row (1, 6); first unexpected row (1, 12)` |
| `m08_avg_of_zero_filled.sql` | `avg(coalesce(grade, 0))`: ungraded counted as 0 | `q13 aggregates and NULL: dataset 'university' (the 55-row example database of L01): got 7 rows, expected 7; first missing row (C3, 1, 0, NULL); first unexpected row (C3, 1, 0, 0)` |
| `m09_missing_distinct.sql` | `distinct` forgotten | `q03 DISTINCT and COALESCE: dataset 'university' (the 55-row example database of L01): got 8 rows, expected 4; first unexpected row (CS)` |
| `m10_tiebreak_by_title.sql` | ties broken by title instead of cid | `q02 ORDER BY with a fixed order: dataset 'university' (the 55-row example database of L01): row 1 differs: got (C5, 6), expected (C4, 6)` |
| `m11_equals_null.sql` | `major = null` in a filter | `q03 DISTINCT and COALESCE: dataset 'university' (the 55-row example database of L01): got 3 rows, expected 4; first missing row (undeclared)` |
| `m12_hardcoded_university.sql` | hard-coded answer that is right only for the university data | `q06 anti-join (course without enrolment): dataset 'empty' (every table is empty): got 2 rows, expected 0; first unexpected row (C6)` |

Results of the three tests (the last lines of `python test_lab1.py`): `[ok] empty starter: 13 of 13 tasks fail`, `[ok] reference solution from the page: RESULT: ALL PASS`, and `RESULT: SELF-TEST PASSED`: every mutant fails exactly its own task and no other.

## Reference solution

<details><summary>Reference solution (open only after you have tried)</summary>

```sql
-- q01
select sid, name from student where start_year >= 2023;

-- q02
select cid, credits from course where credits >= 5 order by credits desc, cid;

-- q03
select distinct coalesce(major, 'undeclared') from student;

-- q04
select sid from student where major is distinct from 'CS';

-- q05
select s.sid, count(e.cid) from student s left join enrolment e on e.sid = s.sid group by s.sid;

-- q06
select c.cid from course c where not exists (select 1 from enrolment e where e.cid = c.cid);

-- q07
select p.pid from professor p where not exists (select 1 from course c where c.pid = p.pid);

-- q08
select c.cid, coalesce(p.name, 'unstaffed') from course c left join professor p on p.pid = c.pid order by c.cid;

-- q09
select c.cid, count(distinct e.sid) from course c
left join exam e on e.cid = c.cid and e.grade <= 4.0 group by c.cid;

-- q10
select s.sid from student s
where not exists (select 1 from course c where c.pid = 1
                  and not exists (select 1 from exam e where e.sid = s.sid and e.cid = c.cid and e.grade <= 4.0));

-- q11
select s.sid, coalesce(sum(c.credits), 0)
from student s
left join (select distinct sid, cid from exam where grade <= 4.0) p on p.sid = s.sid
left join course c on c.cid = p.cid
group by s.sid;

-- q12
select s.sid,
       (select count(*) from enrolment e where e.sid = s.sid),
       (select count(*) from exam x where x.sid = s.sid and x.grade <= 4.0)
from student s;

-- q13
select c.cid, count(*) filter (where e.sid is not null), count(e.grade), round(avg(e.grade), 2)
from course c left join exam e on e.cid = c.cid group by c.cid;
```

Why each one is right:

- **q02, q08** end with a unique key, so the order is fully determined.
- **q03** uses `coalesce` before `distinct`, so all NULL majors collapse into one 'undeclared'.
- **q04** uses `is distinct from`, which treats NULL as an ordinary value; `major <> 'CS'` would drop the students without a major.
- **q05** counts a column of the optional side (`e.cid`), so a student without enrolment counts 0; `count(*)` would count the padded row as 1.
- **q06, q07** use `not exists`, which is never unknown, so a NULL in `course.pid` cannot empty the result.
- **q09** keeps the condition `grade <= 4.0` in `ON`, so courses with no passing exam keep their row, and uses `count(distinct sid)` so that a retake counts once.
- **q10** is the double negation of Step 4. Professor 1 with no courses makes the inner `exists` false for everybody, so every student qualifies, as the task states.
- **q11** deduplicates `(sid, cid)` of the passed exams before joining to `course`, so the credits of a course are summed once per student; `coalesce(sum(...), 0)` turns the empty sum into 0.
- **q12** counts each child table in its own scalar subquery, so the two counts cannot multiply each other.
- **q13** counts rows with `count(*) filter (where e.sid is not null)` (the padded row of a course without exams must not count), counts grades with `count(e.grade)` and averages only graded rows.

</details>

## Questions to answer in your lab notes

1. Which of your queries gave a different answer on the university data and on a generated database, and which row of the generated data showed it?
2. q07 has a second correct form with a left join. Write it, and explain why its `where` clause does not make the left join collapse into an inner join (see L02 sections 6 to 8).
3. In q10 the empty-divisor case returns every student; the algebra division of L01 does not. Which behaviour would a registrar want for "students who passed all courses of a professor who has no course"? Argue from the business meaning.
4. Replace `count(distinct e.sid)` in q09 by `count(e.sid)`. On which generated database does the grader notice, and why only there?
5. q13 rounds with `round(avg(...), 2)`. What would change if you rounded each grade before averaging, and would the grader notice?

## Clean-up

```bash
rm -rf ~/db-labs                                                # your copy
python pgcourse.py stop                                         # stop the course server when you are done for the day
```

The grader's own database `lab1check` stays on the course server; `python pgcourse.py reset` deletes the whole server and its data.
