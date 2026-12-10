> **Navigation**: [← B3-DB syllabus](../README.md) · Week 3 · Lecture: [L03](../lectures/L03_Subqueries_Recursion_And_Window_Functions.md) · Exercises: [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md)

# Lab 2 — Recursion and Window Functions

| | |
| --- | --- |
| **Goal** | Solve ten problems that need a loop or a neighbouring row: transitive prerequisites (with a cycle in one database), fewest steps, ranking with ties, top two per group, a running balance on days with several transactions, islands and gaps in visit days, a median without percentile functions, and a moving average. The grader runs each query on eight generated databases and compares the rows with a computation in Python. |
| **Outcomes tested** | B3-DB outcome 2 (write advanced SQL: recursive queries and window functions, and say what each computes before running it) |
| **Time** | about 5 hours |
| **Environment** | As Lab 1: PostgreSQL 15 or newer (`CYCLE` needs 14, `GROUPS` frames need 11), Python 3.10 or newer, nothing downloaded. The 5-second statement timeout only stops runaway recursion. |
| **Files** | Everything is in [`lab2/`](lab2/). Lecture demo: [`demo_l03.py`](lab2/demo_l03.py). Sample data: [`extra.sql`](lab2/extra.sql). **Your file: [`lab2_student.sql`](lab2/lab2_student.sql).** Grader: [`check_lab2.py`](lab2/check_lab2.py), which uses [`../lab1/sqlgrade.py`](lab1/sqlgrade.py). Wrong solutions: [`mutants/`](lab2/mutants/). Test of the grader: [`test_lab2.py`](lab2/test_lab2.py). |
| **Graded by** | `python check_lab2.py lab2_student.sql` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | Windows 11 Home (10.0.26200), PostgreSQL 17.4 (course server), Python 3.13.14. Fixed seeds: your numbers must match exactly. |

## Setup

As in Lab 1, work in a copy of the whole `labs/` folder, and load the university data and the two extra tables of this lab:

```bash
cp -r labs ~/db-labs && cd ~/db-labs
python pgcourse.py run data/university.sql lab
python pgcourse.py run lab2/extra.sql lab
```

`extra.sql` adds `txn(acct, seq, day, amount)`, bank transactions where `seq` is unique per account and `day` can repeat, and `visit(uid, day)`, the days on which a user visited a site, where a row can repeat.

## Step 1: the prerequisites of C7, by hand and by machine

Write the answer on paper first: which courses does C7 need, and in how many steps (shortest path) is each reached? Use the `prereq` rows of [L01 section 3](../lectures/L01_Relational_Model_And_Algebra.md#3-the-relational-model-with-a-university-you-can-trace-by-hand). Then run:

```bash
python pgcourse.py run lab2/step1_closure.sql lab
```

```text
 req | steps 
-----+-------
 C3  |     1
 C6  |     1
 C2  |     2
 C4  |     2
 C1  |     3
(5 rows)
```

**Check.** The number of rounds the working table needs equals the largest `steps`: 3. Run `python lab2/demo_l03.py cycles` and find the line where the same recursion over cyclic data with `UNION ALL` is killed by the timeout; that is the behaviour t01 and t03 have to avoid.

## Step 2: predict, then run: a running balance on a day with two transactions

Account 1 has transactions seq 1 (+40) and seq 2 (-15) on day 1, and seq 3 (+25) on day 2. **Predict the balance column of `sum(amount) over (order by day)` for seq 1**, then run:

```bash
python pgcourse.py run lab2/step2_frames.sql lab
```

```text
 seq | day | amount | default_frame | day_then_seq 
-----+-----+--------+---------------+--------------
   1 |   1 |     40 |            25 |           40
   2 |   1 |    -15 |            25 |           25
   3 |   2 |     25 |            50 |           50
(3 rows)
```

**Check.** With only `order by day`, the two transactions of day 1 are *peers* and the default `RANGE` frame includes both: the balance after seq 1 shows 25, a balance that never existed. A second sort key makes every row its own peer. Say in one sentence which line of [L03 section 4](../lectures/L03_Subqueries_Recursion_And_Window_Functions.md#4-window-functions-a-result-row-that-can-see-its-neighbours) predicts this.

## Step 3: predict, then run: islands with a duplicate day

User 2 visited on days 2, 2 and 3. **Predict** which of the two labelling expressions keeps days 2 and 3 in one island, then run:

```bash
python pgcourse.py run lab2/step3_islands.sql lab
```

```text
 day | rn | grp 
-----+----+-----
   2 |  1 |   1
   2 |  2 |   0
   3 |  3 |   0
(3 rows)

 day | dr | grp 
-----+----+-----
   2 |  1 |   1
   2 |  1 |   1
   3 |  2 |   1
(3 rows)
```

**Check.** `row_number` gives the duplicate day 2 the numbers 1 and 2, so `day - rn` splits the island into `{2}` and `{2, 3}`. `dense_rank` gives equal days equal numbers: all three rows get 1. Which of the two would you trust if you did not know the data has duplicates, and what else would remove the problem (see the reference for t07)?

## Step 4: the graded task

Open [`lab2_student.sql`](lab2/lab2_student.sql); each marker `-- t01` ... `-- t10` is followed by the task.

| Task | What it asks | What it tests |
| --- | --- | --- |
| t01 | All transitive prerequisite pairs (a cycle exists in one database) | recursion, termination |
| t02 | Courses that are their own prerequisite | recursion, cycle detection |
| t03 | Fewest steps between two courses | recursion with a counter, bounded on a cycle |
| t04 | Rank of each student's best grade per course | `rank` with ties |
| t05 | The two best graded exam rows per course, tie-break fixed | `row_number` per partition |
| t06 | Running balance ordered by day, then seq | frames and peers |
| t07 | Islands of consecutive visit days, duplicates counted once | gaps and islands |
| t08 | The missed days between visits | `lag` |
| t09 | Median grade per course, no percentile functions | `row_number`, `count` over, parity |
| t10 | Average of the last three transactions | `ROWS` frame |

Run the checker on the starter. Every task must fail:

```bash
cd lab2 && python check_lab2.py lab2_student.sql
```

```text
[FAIL] t01 transitive prerequisites (cycle in one dataset): no query written (the part after the marker is empty)
[FAIL] t02 courses that are their own prerequisite: no query written (the part after the marker is empty)
[FAIL] t03 fewest steps between two courses: no query written (the part after the marker is empty)
[FAIL] t04 rank with ties inside a group: no query written (the part after the marker is empty)
[FAIL] t05 top 2 per group with a tie-break: no query written (the part after the marker is empty)
[FAIL] t06 running balance with equal days: no query written (the part after the marker is empty)
[FAIL] t07 islands of consecutive days: no query written (the part after the marker is empty)
[FAIL] t08 gaps between visits: no query written (the part after the marker is empty)
[FAIL] t09 median without percentile functions: no query written (the part after the marker is empty)
[FAIL] t10 moving average over the last 3 rows: no query written (the part after the marker is empty)
RESULT: SOME FAILED
```

When a query is wrong, the line names the first dataset where it differs, that dataset's property, and the first differing row, for example `dataset 'cycle' (prerequisites contain the cycle C1 -> C4 -> C3 -> C2 -> C1): timeout after 5 s`. The checker never prints the right query. At the end it must print `RESULT: ALL PASS`.

## How the grader decides what is correct

- Eight databases in schemas `ds1` ... `ds8`: the university example with the sample rows of `extra.sql`; all tables empty; random data with the prerequisite cycle C1 -> C4 -> C3 -> C2 -> C1; only the grades 1.7 and 2.3, with retakes and NULL grades; every transaction of an account on one day and duplicate visits; three random databases (seeds 41, 42, 43; the last has mostly NULL grades).
- Student queries run exactly as in Lab 1: one `SELECT`/`WITH` statement, `search_path` set, read-only session, 5-second statement timeout, rows compared as a bag against a Python computation (breadth-first search for t01-t03, sorting and counting for the rest, exact `Decimal` arithmetic for t09 and t10).
- t09 is also checked for the words `percentile_cont`, `percentile_disc` and `mode`; using one fails the task whatever it returns.

## How the grader was tested

`python test_lab2.py` (a few minutes) runs three tests: the empty starter, each file in [`mutants/`](lab2/mutants/) (one wrong query laid over the reference solution; exactly that task must fail and no other), and the reference solution extracted from this page.

| Mutant | The mistake | First FAIL line |
| --- | --- | --- |
| `m01_union_all_no_guard.sql` | `union all` with no cycle guard: never ends on the cycle | `t01 transitive prerequisites (cycle in one dataset): dataset 'cycle' (prerequisites contain the cycle C1 -> C4 -> C3 -> C2 -> C1): timeout after 5 s` |
| `m02_depth_cut_at_3.sql` | recursion depth cut at 3 steps: longer shortest paths missed | `t03 fewest steps between two courses: dataset 'cycle' (prerequisites contain the cycle C1 -> C4 -> C3 -> C2 -> C1): got 28 rows, expected 30; first missing row (C5, C3, 4)` |
| `m03_dense_rank.sql` | `dense_rank` instead of `rank` | `t04 rank with ties inside a group: dataset 'university' (the 55-row example database of L01 (acyclic prerequisites)): got 12 rows, expected 12; first missing row (C1, 2, 2.3, 3); first unexpected row (C1, 2, 2.3, 2)` |
| `m04_rank_instead_of_row_number.sql` | `rank` instead of `row_number`: ties return more than two rows | `t05 top 2 per group with a tie-break: dataset 'cycle' (prerequisites contain the cycle C1 -> C4 -> C3 -> C2 -> C1): got 24 rows, expected 16; first unexpected row (C4, 7, 1, 3)` |
| `m05_default_frame_with_ties.sql` | `order by day` only: default `RANGE` frame includes peers | `t06 running balance with equal days: dataset 'university' (the 55-row example database of L01 (acyclic prerequisites)): got 5 rows, expected 5; first missing row (1, 1, 1, 40, 40); first unexpected row (1, 1, 1, 40, 25)` |
| `m06_islands_without_distinct.sql` | islands without removing duplicate days | `t07 islands of consecutive days: dataset 'university' (the 55-row example database of L01 (acyclic prerequisites)): got 4 rows, expected 3; first unexpected row (2, 2, 2, 1)` |
| `m07_mean_instead_of_median.sql` | `avg` instead of the median | `t09 median without percentile functions: dataset 'university' (the 55-row example database of L01 (acyclic prerequisites)): got 4 rows, expected 4; first missing row (C1, 2.3); first unexpected row (C1, 2.6)` |
| `m08_uses_percentile.sql` | `percentile_cont`, forbidden by the task | `t09 median without percentile functions: this task forbids using percentile_cont, percentile_disc or mode` |
| `m09_frame_one_too_wide.sql` | frame of 3 preceding rows instead of 2 | `t10 moving average over the last 3 rows: dataset 'cycle' (prerequisites contain the cycle C1 -> C4 -> C3 -> C2 -> C1): got 17 rows, expected 17; first missing row (2, 4, 28.67); first unexpected row (2, 4, 46.25)` |
| `m10_gap_off_by_one.sql` | gap reported from the visited day instead of the first missed day | `t08 gaps between visits: dataset 'university' (the 55-row example database of L01 (acyclic prerequisites)): got 1 rows, expected 1; first missing row (1, 4, 5); first unexpected row (1, 3, 6)` |
| `m11_median_even_takes_lower.sql` | even count: takes the lower middle value instead of the mean of both | `t09 median without percentile functions: dataset 'cycle' (prerequisites contain the cycle C1 -> C4 -> C3 -> C2 -> C1): got 8 rows, expected 8; first missing row (C1, 2.35); first unexpected row (C1, 1.7)` |

Results of the three tests (the last lines of `python test_lab2.py`): `[ok] empty starter: 10 of 10 tasks fail`, `[ok] reference solution from the page: RESULT: ALL PASS`, and `RESULT: SELF-TEST PASSED`: every mutant fails exactly its own task and no other.

## Reference solution

<details><summary>Reference solution (open only after you have tried)</summary>

```sql
-- t01
with recursive need(cid, req) as (
    select cid, req from prereq
    union
    select n.cid, p.req from need n join prereq p on p.cid = n.req
)
select cid, req from need;

-- t02
with recursive need(cid, req) as (
    select cid, req from prereq
    union
    select n.cid, p.req from need n join prereq p on p.cid = n.req
)
select cid from need where cid = req;

-- t03
with recursive w(cid, req, steps) as (
    select cid, req, 1 from prereq
    union
    select w.cid, p.req, w.steps + 1 from w join prereq p on p.cid = w.req
    where w.steps < (select count(*) from course)
)
select cid, req, min(steps) from w group by cid, req;

-- t04
select cid, sid, best, rank() over (partition by cid order by best)
from (select cid, sid, min(grade) as best from exam where grade is not null group by cid, sid) t;

-- t05
select cid, sid, attempt, grade from (
    select cid, sid, attempt, grade, row_number() over (partition by cid order by grade, sid, attempt) as rn
    from exam where grade is not null) t
where rn <= 2;

-- t06
select acct, seq, day, amount, sum(amount) over (partition by acct order by day, seq) from txn;

-- t07
select uid, min(day), max(day), count(*)
from (select uid, day, day - row_number() over (partition by uid order by day) as g
      from (select distinct uid, day from visit) v) t
group by uid, g;

-- t08
select uid, prev + 1, day - 1
from (select uid, day, lag(day) over (partition by uid order by day) as prev
      from (select distinct uid, day from visit) v) t
where day - prev > 1;

-- t09
select cid, avg(grade) from (
    select cid, grade, row_number() over (partition by cid order by grade) as rn, count(*) over (partition by cid) as n
    from exam where grade is not null) t
where rn in ((n + 1) / 2, (n + 2) / 2)
group by cid;

-- t10
select acct, seq, round(avg(amount) over (partition by acct order by seq rows between 2 preceding and current row), 2) from txn;
```

Why each one is right:

- **t01** uses `UNION`, not `UNION ALL`: a pair already found is not added again, so the working table empties even on the cycle.
- **t02** is t01 with `where cid = req`: a course reaches itself.
- **t03** carries a step counter, which makes every row different, so `UNION` no longer stops on a cycle by itself. The bound `steps < (select count(*) from course)` is safe because a shortest path never repeats a course and so has fewer steps than there are courses. `min(steps)` per pair then picks the shortest.
- **t04** takes each student's best grade first (`min`, grouped by course and student), then ranks the grades per course; `rank` leaves a gap after ties, as the task states.
- **t05** numbers the exam rows per course with a total order (`grade, sid, attempt`) and keeps numbers 1 and 2.
- **t06** orders by `day, seq`, a unique key within the account, so no two rows are peers and the default frame cannot include a later row.
- **t07** removes duplicate days first, then labels islands with `day - row_number()`; `count(*)` over the deduplicated rows is the number of distinct days.
- **t08** also deduplicates, then `lag(day)` gives the previous visited day; a gap exists when the difference exceeds 1, and the missed days are `prev + 1 .. day - 1`.
- **t09** numbers the graded rows per course and takes the middle row for an odd count, and the average of the two middle rows for an even count: with `n` rows, the positions `(n+1)/2` and `(n+2)/2` (integer division) are the same row when `n` is odd and the two middle rows when `n` is even.
- **t10** orders by `seq` and uses `rows between 2 preceding and current row`; at the start the frame is shorter, so `avg` runs over fewer rows.

</details>

## Questions to answer in your lab notes

1. In t03 the bound `count(*) from course` is an arbitrary-looking number. Prove that a shortest path between two courses has fewer steps than the number of courses, and say what would go wrong with a bound of 3.
2. Change the reference t01 to `UNION ALL` and run it on the `cycle` database through `python pgcourse.py psql` with `set statement_timeout = 3000`. What do you see, and how many rows does the working table produce per round?
3. t05 asks for `row_number`. Which result changes on the `ties` database if you use `rank` instead, and why would a report that promises "two best exams per course" be wrong?
4. For t06, find a transaction pair in the `same_day` database where ordering by `seq` alone would give a different balance than ordering by `day, seq`. Why does the task fix the order by day first?
5. The median of a course with one graded exam is that exam. Which part of the reference makes this work, and what does t09 return for a course whose exams are all ungraded?

## Clean-up

```bash
rm -rf ~/db-labs                                                # your copy
python pgcourse.py stop                                         # stop the course server when you are done for the day
```

The grader's database `lab2check` stays on the course server; `python pgcourse.py reset` deletes the whole server and its data.
