> **Navigation**: [← B3-DB syllabus](../README.md) · Weeks 1-3 · Lectures: [L01](../lectures/L01_Relational_Model_And_Algebra.md), [L02](../lectures/L02_SQL_Queries_Joins_Grouping_And_NULL.md), [L03](../lectures/L03_Subqueries_Recursion_And_Window_Functions.md) · Labs: [Lab 1](../labs/LAB1_SQL_Queries.md), [Lab 2](../labs/LAB2_Advanced_SQL.md)

# Exercise Sheet 1 — Relational Algebra and SQL

**How to use this sheet.** Work on paper first, with the university data of [L01 section 12](../lectures/L01_Relational_Model_And_Algebra.md#12-what-is-a-table-exactly) in front of you. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md): outcome 1 is expressing queries in algebra and SQL and predicting results with NULL and duplicates; outcome 2 is advanced SQL: subqueries, recursion, windows) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Every computed answer is reproduced by [`../labs/lab1/sheet1_check.py`](../labs/lab1/sheet1_check.py) (`python sheet1_check.py` from `labs/lab1/`; it needs the course server and uses [`algebra.py`](../labs/lab1/algebra.py)). Passing means a grade of at most 4.0.

---

### Exercise 1 ★ — Evaluating an algebra expression (outcome 1; L01 sections 13–15)

Evaluate π_name(σ_{credits ≥ 5}(course ⋈ professor)) on the university data, where `professor.name` is the professor's name. How many tuples does it have as a set, and how many would the same expression produce on bags (SQL without `distinct`)? Which course is lost in the natural join, and is it among the ones with at least 5 credits?

<details><summary>Solution</summary>

Courses with at least 5 credits: C2 (Kern), C3 (Lund), C4 (Wu), C5 (Wu), C7 (Lund). The join on `pid` attaches the professors; C6 has `pid` NULL and has no partner, but it has only 3 credits, so it would not have passed the selection anyway. Projection on the name:

- as a set: {Kern, Lund, Wu}, **3 tuples**;
- as a bag: Kern, Lund, Lund, Wu, Wu, **5 tuples**, one per course.

The script prints `set: ['Kern', 'Lund', 'Wu']` and `bag size: 5`.

</details>

**Grading.** Full: both counts and the explanation about C6. Partial: the set right and the bag wrong, or the reverse. None: joining without matching the `pid`.

---

### Exercise 2 ★ — From algebra to SQL (outcome 1; L01 sections 4 and 6, L02 section 17)

Translate π_sid(student) − π_sid(σ_{grade ≤ 4.0}(exam)) to SQL in three ways (`except`, `not exists`, `not in`), give the result, and say which of the three is unsafe in general and why.

<details><summary>Solution</summary>

```sql
select sid from student except select sid from exam where grade <= 4.0;
select sid from student s where not exists (select 1 from exam e where e.sid = s.sid and e.grade <= 4.0);
select sid from student where sid not in (select sid from exam where grade <= 4.0);
```

All three return **6 and 8** (Nils and Pavel: Nils has no exam, Pavel no enrolment). Ines's ungraded C3 exam does not matter because she has other passing exams. The `not in` version is unsafe in general: if the subquery ever returned a NULL `sid`, it would return no rows at all (L02 section 17). Here `exam.sid` is part of the primary key and cannot be NULL, which is why it works today; `not exists` does not depend on that. `except` removes duplicates and so equals the set-algebra difference; the other two keep a student once per row of `student`, which is also once.

</details>

**Grading.** Full: three correct queries, the result {6, 8}, the NULL argument. Partial: two queries, or the argument missing. None: using `<>` or a join instead of a difference.

---

### Exercise 3 ★ — From SQL to algebra (outcome 1; L01 sections 13–15)

Write relational algebra for `select s.name from student s join enrolment e using (sid) join course c using (cid) where c.credits = 6 group by s.name`, give the result, and say what the `group by s.name` does in algebra terms.

<details><summary>Solution</summary>

π_name(student ⋈ enrolment ⋈ σ_{credits = 6}(course)). The selection is pushed to `course`, the only table that has `credits` (L01 sections 16–17). The result is **{Jonas, Kira, Lukas, Olga}**. Without the `group by` there would be **6 rows**: Kira and Olga appear twice because they are enrolled in both 6-credit courses, C4 and C5. `group by s.name` with no aggregate is exactly duplicate elimination, the set projection of the algebra (assuming names are unique here; two different students with the same name would merge, which is why the better query groups by `s.sid`).

</details>

**Grading.** Full: expression, result and the role of `group by`. Partial: correct expression without the pushed selection (still equivalent) loses nothing; a wrong join attribute loses half. None: a product without conditions.

---

### Exercise 4 ★★ — Predicting NULL behaviour (outcome 1; L02 sections 12 to 19)

Predict the value of each query, without running it, and name the rule that decides.

(a) `select count(*) from student where major <> 'CS'`
(b) `select count(*) from student where not (major = 'CS' or start_year = 2023)`
(c) `select count(*) from course where pid not in (select pid from course where cid = 'C6')`
(d) `select sum(grade) from exam where cid = 'C3'`
(e) `select count(*) from (select major from student union select null) t`
(f) `select count(*) from course c left join professor p on p.pid = c.pid where p.dept <> 'CS'`
(g) the same query with `and p.dept <> 'CS'` in `on` instead of `where`.

<details><summary>Solution</summary>

| | Value | Why |
| --- | --- | --- |
| (a) | 3 | Kira, Lukas, Olga; Nils has major NULL, `NULL <> 'CS'` is unknown, `WHERE` keeps only true |
| (b) | 3 | Kira, Lukas, Olga: for them both parts are false and `NOT false` is true. For Nils `NULL = 'CS'` is unknown and `2024 = 2023` is false, so `unknown OR false` is unknown and `NOT unknown` is unknown: dropped |
| (c) | 0 | The subquery returns the single value NULL (C6 has no professor); `x not in (NULL)` is unknown for every x |
| (d) | NULL | The only C3 exam has a NULL grade; `sum` skips NULLs, and the sum of no values is NULL, not 0 |
| (e) | 4 | `union` treats NULLs as equal: the majors CS, Math, Physics and NULL; the added NULL merges with Nils's |
| (f) | 2 | Only C4 and C5 (Wu, Math). C6's padded row has `dept` NULL, so the comparison is unknown and `WHERE` removes it |
| (g) | 7 | The condition is part of the match: it only decides which professor is attached. A course without matching professor is kept, padded with NULL |

The script prints exactly these values.

</details>

**Grading.** Full: all seven values with the rule. Partial: one point per two correct answers with reasons; a correct value with the wrong reason counts half. None: values obtained by running the query without reasoning.

---

### Exercise 5 ★★ — An equivalence proof and a counterexample (outcome 1; L01 sections 16–17)

(i) Prove π_A(R ∪ S) = π_A(R) ∪ π_A(S). (ii) Show that π_A(R − S) = π_A(R) − π_A(S) is false: give R and S over (a, b) and the two sides.

<details><summary>Solution</summary>

(i) A tuple t is in π_A(R ∪ S) ⟺ there is a tuple u ∈ R ∪ S with u.A = t ⟺ there is u ∈ R with u.A = t, or there is u ∈ S with u.A = t ⟺ t ∈ π_A(R) or t ∈ π_A(S) ⟺ t ∈ π_A(R) ∪ π_A(S). Each step is an equivalence, so the sets are equal.

(ii) Take R = {(1, x), (2, y)} and S = {(1, z), (2, y)}. Then R − S = {(1, x)}, so π_a(R − S) = {(1)}. But π_a(R) = π_a(S) = {1, 2}, so π_a(R) − π_a(S) = ∅. The inclusion ⊇ of the right side in the left holds; the difference loses the information in b that makes (1, x) a different tuple from (1, z). The script prints `pi_a(R - S) = [(1,)]   pi_a(R) - pi_a(S) = []`.

</details>

**Grading.** Full: a proof that argues both directions or an equivalence chain, and a counterexample with both sides computed. Partial: a proof by example only (0.5), or a counterexample where the sides are not computed. None: asserting the identity without argument.

---

### Exercise 6 ★★ — Counting intermediate tuples (outcome 1; L01 sections 16–17)

Three plans compute "names of students enrolled in a 6-credit course". Count every tuple that every operator produces, including the scans and the renames (as `algebra.py` does).

- Plan 0: σ(student × enrolment × course) with the join and credit conditions as one selection.
- Plan 1: join student and enrolment, join with course (theta joins), then select credits = 6, then project.
- Plan 2: σ_{credits = 6}(course) first, projected to `cid`, then join with enrolment, then with student, then project to name.

Give each plan's total. Which rule lets Plan 2 start with the selection, and what does it not need to be careful about here?

<details><summary>Solution</summary>

Plan 0: the product student × enrolment has 8 · 16 = 128 tuples, times course 7 gives 896; with the three scans (8 + 16 + 7), three renames (31 again), the selection (6 tuples) and the projection (4), the script counts 31 + 31 + 128 + 896 + 6 + 4 = **1,096 tuples** in total. Plan 1: scans 31, renames 31, the two joins produce 16 and 16, the selection 6 and the projection 4: **104**. Plan 2: scans 31, selection 2, projection 2, joins 6 and 6, projection 4: **51**. All three return {Jonas, Kira, Lukas, Olga}. Plan 2 may select before joining because `credits` belongs to `course` alone (L01 sections 16–17, the pushing rule); an inner join is safe, while for an outer join the side of the selection would matter (the counterexample of L01). The script prints each plan's detail list.

</details>

**Grading.** Full: all three totals (within the counting convention stated) and the rule. Partial: two totals, or the right order of the plans without numbers. None: counting only the result.

---

### Exercise 7 ★★ — Division, and what an empty divisor means (outcome 1; L01 sections 13–15, L02 section 17)

(i) Which students are enrolled in **every** course of professor 3? Write the algebra (division) and two SQL queries (double `not exists`; a `group by ... having count` version). (ii) Run both on professor 4, who teaches nothing: what do they return, and which one matches "for all x in the empty set"?

<details><summary>Solution</summary>

(i) π_{sid,cid}(enrolment) ÷ π_{cid}(σ_{pid = 3}(course)) = {3, 7} (Kira and Olga: both are enrolled in C4 and C5). SQL:

```sql
select sid from student s where not exists (select 1 from course c where c.pid = 3
   and not exists (select 1 from enrolment e where e.sid = s.sid and e.cid = c.cid));
select e.sid from enrolment e join course c on c.cid = e.cid where c.pid = 3
group by e.sid having count(*) = (select count(*) from course where pid = 3);
```

(ii) For professor 4 the double `not exists` returns **all 8 students**: no course of professor 4 exists that a student is not enrolled in, so the statement "for all courses of professor 4" is vacuously true. The counting version returns **0 rows**: it only sees students that have at least one enrolment in a course of professor 4, and there are none. "For all x in the empty set" is true for everybody, so the double negation is the faithful one; the counting form is correct only when you also say that the divisor is not empty. Note that the counting form is also unsafe if `enrolment` could hold a course twice for one student (it cannot here, `(sid, cid)` is its key).

</details>

**Grading.** Full: result, both queries, and the vacuous-truth argument. Partial: queries right but (ii) missing. None: a join instead of division.

---

### Exercise 8 ★★ — A wrong sum (outcome 1; L02 sections 20 to 27)

A report computes the credits of the courses each student is enrolled in:

```sql
select s.sid, sum(c.credits) from student s
join enrolment e on e.sid = s.sid join course c on c.cid = e.cid
join exam x on x.sid = s.sid group by s.sid
```

For student 3 (Kira: enrolled in C4, C5, C1 with 6, 6, 4 credits, three exams) predict the value, explain the error, say which students are missing from the result and why, and give a corrected query.

<details><summary>Solution</summary>

The join to `exam` is on `sid` only, so each of Kira's 3 enrolment rows is repeated for each of her 3 exam rows: 9 rows, each carrying one course's credits, and the sum is 3 · (6 + 6 + 4) = **48** instead of 16 (fan-out, L02 sections 20 to 22). The `exam` join is not needed for this question at all; remove it:

```sql
select s.sid, sum(c.credits) from student s
join enrolment e on e.sid = s.sid join course c on c.cid = e.cid group by s.sid
```

This gives 14, 15, 16, 10, 9, 4, 12 for students 1 to 7. In the faulty query the result has only 6 rows: students 6 (Nils, enrolled but no exam) and 8 (Pavel) vanish, because the inner join to `exam` removes students without an exam. The script prints both results: `wrong: ... ['3', '48'] ...` and `right: ... ['3', '16'] ...`.

</details>

**Grading.** Full: 48, the multiplication argument, the missing student(s), a fix that removes the exam join. Partial: the value right without the explanation, or a fix with `distinct` (which does not work for sums: `sum(distinct credits)` merges different courses with equal credits). None: "the numbers just look wrong".

---

### Exercise 9 ★★★ — Trace a recursion, with a diamond and a cycle (outcome 2; L03 sections 12 to 19)

The table `boss(emp, mgr)` holds B→A, C→A, D→B, E→B, F→C, G→F, E→C (each pair: employee, manager; E has two managers). Query: everyone below A:

```sql
with recursive t(emp) as (select emp from boss where mgr = 'A'
                          union all
                          select b.emp from t join boss b on b.mgr = t.emp)
select emp from t
```

(i) Write the working table of each iteration and the final result. (ii) What changes with `union` instead of `union all`? (iii) Somebody adds the row (A, G): A reports to G. What happens to each version?

<details><summary>Solution</summary>

(i) Iteration 0 (base): B, C. Iteration 1: the people reporting to B or C: D, E (via B), F, E (via C): **D, E, E, F**. Iteration 2: the people reporting to D, E, E, F: G (to F); D and E have no subordinates. Iteration 3: G has none: empty, stop. The result of `union all` has **7 rows**: B, C, D, E, E, F, G; E occurs twice because two paths lead to it.

(ii) With `union`, E is added once, in iteration 1 the second E is a duplicate of a row already present and is discarded: 6 rows B, C, D, E, F, G. (The working table is the same here since the duplicate row is dropped in iteration 1.) Note that for E's subordinates (none) it makes no difference; if E had subordinates, `union all` would produce them twice.

(iii) A is then below G (A → G → F → C → A): a cycle. `union all` never ends: the run is cancelled by the statement timeout (`canceling statement due to statement timeout`). `union` stops, and the result gains A: 7 rows A to G, because A is reachable from A.

</details>

**Grading.** Full: the four iterations with the duplicate E, the row counts 7 and 6, and the cycle behaviour for both. Partial: the result right without per-iteration tables (0.5), or `union` and `union all` swapped in (iii). None: listing the people below A without iteration.

---

### Exercise 10 ★★★ — Frames, ties and ranks (outcome 2; L03 sections 22 to 28)

A table `vals(v)` holds 1, 2, 2, 4, 5, 5, 5, 9. For every value compute by hand: (a) `sum(v) over (order by v rows between 1 preceding and 1 following)`, (b) the same with `range between 1 preceding and 1 following`, (c) `sum(v) over (order by v groups between 1 preceding and current row)`, (d) `rank()` and `dense_rank()` over `order by v desc`. Which of (a)-(d) are not fully determined by the data, and why?

<details><summary>Solution</summary>

| v | (a) ROWS | (b) RANGE | (c) GROUPS | rank desc | dense_rank desc |
| --- | --- | --- | --- | --- | --- |
| 1 | 3 | 5 | 1 | 8 | 5 |
| 2 | 5 or 8 | 5 | 5 | 6 | 4 |
| 2 | 8 or 5 | 5 | 5 | 6 | 4 |
| 4 | 11 | 19 | 8 | 5 | 3 |
| 5 | 14, 15 or 19 | 19 | 19 | 2 | 2 |
| 5 | 14, 15 or 19 | 19 | 19 | 2 | 2 |
| 5 | 14, 15 or 19 | 19 | 19 | 2 | 2 |
| 9 | 14 | 9 | 24 | 1 | 1 |

How the entries arise. (b): the frame of value v is every row with value in [v − 1, v + 1], so for v = 4 it is {4, 5, 5, 5}: 19; for v = 1: {1, 2, 2}: 5. (c): the frame is the peer group of the current row plus the whole previous group: for v = 4: {2, 2} + {4} = 8; for 5: {4} + {5, 5, 5} = 19. (a): counts positions, so the two rows with v = 2 get different neighbours depending on which comes first: 1 + 2 + 2 = 5 for the first, 2 + 2 + 4 = 8 for the second, in an order the query does not fix; likewise the three 5s get 4 + 5 + 5 = 14, 5 + 5 + 5 = 15 and 5 + 5 + 9 = 19 in unknown assignment. **Column (a) is not determined for tied rows; (b), (c) and the ranks are**, because they treat peers alike. The script prints the table (the ROWS column sorted within ties) and the default-frame sums `1, 5, 5, 9, 24, 24, 24, 33`, which show the `RANGE` default: the three 5s all see 24.

</details>

**Grading.** Full: all columns, with the three possible values for the 5s and the explanation. Partial: columns (b)-(d) right and (a) given as one fixed number per row without the remark about ties (0.5); one column wrong costs a quarter. None: using `rows` semantics for all columns.
