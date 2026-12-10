> **Navigation**: [← B3-DB syllabus](../README.md) · Week 1 · Lab: [Lab 1](../labs/LAB1_SQL_Queries.md) · Exercises: [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md)

# L01 — The Relational Model and Relational Algebra

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) show concretely why a plain file plus programs fails for shared data (redundancy, three kinds of anomaly, lost updates) and name what a database system adds; (2) define a relation, a key and a foreign key, and say what a violation of each looks like; (3) evaluate and write relational algebra expressions with selection, projection, renaming, product, the join family, set operations and division; (4) prove that pushing a selection through a join is correct, and give a counterexample when pushing it through an outer join is not; (5) count the intermediate tuples of two equivalent expressions and say which is cheaper; (6) say where SQL's bags differ from the algebra's sets, and what "relationally complete" means and does not mean. |
| **Prerequisites** | B1-PROG (programming, files), B2-ADS (sets, hashing, counting operations) |
| **Reading** | DSC Ch 1 *Introduction*, Ch 2 *Introduction to the Relational Model* |
| **Time** | 2 hours lecture, 4 hours reading, 2 hours for the demo and Sheet 1 exercises 1-4 |
| **Verified on** | Windows 11 Home (10.0.26200), PostgreSQL 17.4 on the course's private server, Python 3.13.14. Every output below comes from [`../labs/lab1/demo_l01.py`](../labs/lab1/demo_l01.py) (`python demo_l01.py <command>`, command named above each output) and the evaluator [`../labs/lab1/algebra.py`](../labs/lab1/algebra.py). |

---

## 1. Start with a file, and watch it break

Suppose you are asked to keep the registrations of a small university. The first idea everybody has is one file, one line per registration, and a few programs that read and write it. Try it: [`demo_l01.py files`](../labs/lab1/demo_l01.py) builds exactly that file from the course's running example (section 3) and then does four ordinary things to it.

```text
$ python demo_l01.py files
registrations.csv has 16 data lines; first three:
  student,major,course,title,professor,dept
  Ines,CS,C1,Programming,Kern,CS
  Ines,CS,C2,Data Structures,Kern,CS
  Ines,CS,C3,Databases,Lund,CS

update anomaly: professor Kern appears in 9 lines; the department is stored in each of them
  distinct (professor, dept) pairs for Kern after the interrupted update: [('Kern', 'CS'), ('Kern', 'Informatics')]

insertion anomaly: courses that can be found in the file: 5 of 7 (C6 Logic and C7 Compilers have no registration)
deletion anomaly: C3 Databases occurs in 1 line(s); deleting that registration deletes the course too
redundancy: 16 lines, but only 7 different (course, title, professor, dept) facts
```

Read the output as four separate complaints. **Redundancy:** the title of a course and the department of its professor are written again on every registration; 16 lines carry only 7 distinct course facts. **Update anomaly:** a program that moves professor Kern to the department "Informatics" must change 9 lines. It crashed after three, and the file now says Kern is in two departments. **Insertion anomaly:** a course nobody has registered for yet has no line in which it could live; to record C7 you would have to invent a student. **Deletion anomaly:** Ines is the only student of C3, so when her registration is removed the knowledge that "Databases is a 5-credit course taught by Lund" disappears with it.

Notice that all four come from one cause: *one line mixes facts about different things* (a student, a course, a professor, a registration). Section 7 and lecture L05 make that precise; for now keep the symptom in mind.

The fifth problem is not about the file's shape but about the programs. Two registration programs each run "read the number of free seats, check it is positive, write it back minus one". Let both read before either writes:

```text
lost update (one seat, two programs, read-check-write on a file):
  program A read free=1
  program B read free=1
  program A wrote free=0 and told its user: registered
  program B wrote free=0 and told its user: registered
  seats.txt now contains 0 - two students hold the one seat
```

The demo controls the interleaving with two events so that the output is the same on every run; on a real machine it happens only now and then, which is worse, because a bug that appears once a week cannot be debugged by staring at the code. Guess first: what would you add to the *file* approach to fix this? Most people say "a lock file". That works for this program, until a second program (a report, a backup) also touches the file and does not know about the lock, and until the machine crashes while the lock is held. Every such fix is a small database system built again by hand, inside each application.

A database system takes this work out of the applications. For the same race, the system lets you write the check and the update as one statement:

```text
$ python demo_l01.py db
A: update seat set free = free - 1 where cid = 'C3' and free > 0 returning free  -> [['0']]
B sends the same statement; it waits for A's row lock: True
A commits.  B's statement finishes and returns [] = zero rows: B can tell its user 'full'
seat table: [['C3', '0']]
```

B's identical statement waited, then re-read the row after A committed, saw `free = 0`, and updated nothing. Why that is correct and how the waiting is built is the subject of L11 and L12; here it is enough to see that the guarantee lives in the system, not in the application.

**In short:** a shared file puts four kinds of damage into the data (redundancy and three anomalies) and offers no protection when two programs write at once; a database system exists to prevent both.

## 2. Data independence: ask what you want, not how to get it

You open the registrar's application and ask for "the students of C4". With the file, your program says *how*: open the file, loop over the lines, split at the commas, compare field 3. If the file grows to a million lines, that loop is slow; to speed it up you add an index file, but then **every program** that searches must be rewritten to use it. The *how* is baked into the programs.

The database idea is to split the work in two. You state **what** you want in a declarative language; the system decides **how**. The consequence has a name, **data independence**, and two halves:

- **Physical data independence:** you can change how the data is stored (add an index, move to other pages, compress) without changing a single query.
- **Logical data independence:** you can change the logical schema (split a table, add a column) and keep old programs working by offering them a *view* that looks like the old table (L06).

A concrete run of the first half. A table of 20,000 rows has no index; a query asks for the rows with `grp = 7 and id > 19000`. Then an index is created and the same query is run again.

```text
$ python demo_l01.py independence
query: select id, pad from big where grp = 7 and id > 19000
plan before the index: ['Seq Scan']
plan after  the index: ['Bitmap Heap Scan', 'Bitmap Index Scan']
result rows before/after: 10 10  identical: True
```

The query text did not change; the plan did; the result did not. That is the whole point.

```mermaid
flowchart TB
    app["Applications and users: write queries in terms of tables and columns"]
    logical["Logical level: tables, keys, constraints, views"]
    physical["Physical level: pages, files, indexes, buffer cache"]
    app -->|"SQL: what I want"| logical
    logical -->|"the optimiser picks a plan: how to get it"| physical
    physical -. "may change without touching the queries above (physical independence)" .-> logical
    logical -. "views keep old programs working after a schema change (logical independence)" .-> app
```

**How to read this diagram.** Solid arrows show the direction of a request: an application states what it wants in terms of tables, the system turns that into a plan over pages and indexes. Dotted arrows show the two promises that make the layering worth having: whatever happens at the lower level (new index, new storage format) must not be visible at the level above. The thing to notice is that the *only* place where the application and the stored bytes meet is the declarative query, so everything from L07 to L10 can change under your queries.

The price of this arrangement is that someone has to be **very precise about what a query means**, because the system must be free to run it in any order that gives the same answer. That someone is the relational model, and the language for stating meanings exactly is relational algebra. The rest of this lecture builds both.

**In short:** you describe the answer, the system chooses the route, and because the meaning of a query is mathematical the route can change without changing the answer.

## 3. The relational model, with a university you can trace by hand

Where do the rows of a table live, and what exactly is a table? Take the simplest honest answer. A **domain** is a set of values (integers, strings). A **relation schema** is a name with a list of attributes, each with a domain: `student(sid, name, major, start_year)`. A **relation** over that schema is a **set of tuples**, each tuple one value per attribute. Two consequences of the word *set* matter all lecture: a relation has no order of rows, and it has no duplicate rows.

The course uses one small database throughout, defined in [`../labs/data/university.sql`](../labs/data/university.sql) (invented for this course; 55 rows in six tables, small enough to trace by hand). Load it with `python pgcourse.py run data/university.sql lab`. Here it is in full.

```text
professor(pid, name, dept)              course(cid, title, credits, pid*)         prereq(cid, req)
  1 Kern  CS    2 Lund  CS                C1 Programming      4  1                  C2<-C1  C3<-C2  C3<-C4
  3 Wu    Math  4 Ilves Math                C2 Data Structures  5  1                  C5<-C4  C7<-C3  C7<-C6
                                            C3 Databases        5  2
student(sid, name, major*, start_year)      C4 Linear Algebra   6  3             * = may be NULL
  1 Ines  CS      2023                      C5 Analysis         6  3
  2 Jonas CS      2023                      C6 Logic            3  NULL           C6 has no professor yet
  3 Kira  Math    2022                      C7 Compilers        5  2              C7 has no student
  4 Lukas Math    2024
  5 Mara  CS      2024                    enrolment(sid, cid, term)                16 rows; student 8 (Pavel) has none
  6 Nils  NULL    2024                    exam(sid, cid, attempt, grade*)          14 rows; grade NULL = not graded yet
  7 Olga  Physics 2022                      (1,C1,1,1.7) (1,C2,1,2.3) (1,C3,1,NULL)  (2,C1,1,2.3) (2,C2,1,5.0) (2,C2,2,3.0)
  8 Pavel CS      2023                      (3,C1,1,2.3) (3,C4,1,1.0) (3,C5,1,1.7)  (4,C1,1,5.0) (4,C4,1,3.7) (5,C1,1,1.7)
                                            (7,C4,1,2.3) (7,C5,1,1.7)
```

Grades follow the German scale: 1.0 is best, **4.0 is the last passing grade**, 5.0 is a fail. Every exam row belongs to a registration (a foreign key to `enrolment`), and a student may take the same exam again (`attempt`). The data was built with traps on purpose: Pavel has no enrolment, C7 has no student, C6 has no professor, Nils has no major, Ines's exam in C3 has no grade yet, Jonas failed C2 and passed it on attempt 2, and 2.3 and 1.7 occur several times (ties).

Three kinds of constraints turn a bag of tuples into a model of a university:

- A **key** is a set of attributes that no two tuples share. `sid` is a key of `student`; `(sid, cid, attempt)` is a key of `exam`. Why a *set* of attributes: for `exam`, no single column identifies a row. Formally, K is a **superkey** if no two tuples agree on K, and a **candidate key** if no proper subset is a superkey. The one you choose to identify rows is the **primary key**.
- A **foreign key** says that a value must exist in another relation: `course.pid` must be the `pid` of some professor, *or be NULL*. The database refuses `insert into course values ('C8','X',3,99)` because professor 99 does not exist. That is **referential integrity**.
- **NULL** means "no value is known here". It is not zero and not an empty string, and it is the source of most surprises in L02. For now: a key attribute is never NULL, and any comparison with NULL is neither true nor false.

**In short:** a relation is a set of tuples; keys say which tuples are different, foreign keys say which tuples must have a partner; NULL says "unknown" and breaks the rule that every comparison has a yes-or-no answer.

## 4. The operators of relational algebra

You want to answer "which students passed Linear Algebra?" without saying how to loop. What would you need? A way to pick rows, a way to pick columns, a way to combine two tables. **Relational algebra** is the smallest toolbox that does this: every operator takes relations and returns a relation, so operators nest like arithmetic.

This lecture comes with a program that makes each operator executable: [`algebra.py`](../labs/lab1/algebra.py) (about 400 lines; its self-test prints `RESULT: ALL PASS`). Every operator counts the tuples it produces. Run `python demo_l01.py operators` to see the results shown below.

**The six primitive operators.**

- **Selection** σ_p(R): keep the tuples where the predicate p is *true*. σ_{start_year ≥ 2024}(student) keeps Lukas, Mara and Nils (3 rows).
- **Projection** π_A(R): keep only the attributes A. Because the result is a set, tuples that become equal are merged: π_{major}(student) has 4 rows (CS, Math, Physics, NULL), not 8.
- **Renaming** ρ: change a name, so that `student.name` and `professor.name` can sit in one tuple.
- **Union** R ∪ S, **difference** R − S: the usual set operations; R and S must have the same attributes.
- **Cartesian product** R × S: every tuple of R paired with every tuple of S. Students × professors has 8 · 4 = 32 tuples.

Everything below can be written with these six. The first example is the one that makes the reason visible.

**Joins.** Pair each course with its professor. With the product you would pair every course with every professor (28 pairs) and keep those where `course.pid = professor.pid`:

R ⋈_θ S = σ_θ(R × S) — the **theta join**. When θ is equality on the attributes that share a name, and each shared attribute is written once, it is the **natural join** R ⋈ S. On the example (`course ⋈ professor`, with professor's name renamed to `prof` to avoid a clash):

```text
natural join  course |><| professor   (shared attribute: pid; C6 has pid NULL and disappears)
cid | title           | prof
----+-----------------+-----
C1  | Programming     | Kern
C2  | Data Structures | Kern
C3  | Databases       | Lund
C4  | Linear Algebra  | Wu  
C5  | Analysis        | Wu  
C7  | Compilers       | Lund
(6 rows)
```

Count the rows you expected: 7 courses, and 6 results. C6 has `pid = NULL`, so it has no partner; the equality NULL = something is never true. The tuple is not in the result, and *you are not told that it was dropped*. When you want it kept, the **left outer join** pads the unmatched left tuple with NULLs; the **right** and **full** outer joins do the same for the right side or both:

```text
left outer join  course =|>< professor  (C6 kept, padded with NULL)
cid | title           | prof
----+-----------------+-----
C1  | Programming     | Kern
C2  | Data Structures | Kern
C3  | Databases       | Lund
C4  | Linear Algebra  | Wu  
C5  | Analysis        | Wu  
C6  | Logic           | NULL
C7  | Compilers       | Lund
(7 rows)

full outer join  professor and course on pid: Ilves teaches nothing, C6 has no professor
pid  | prof  | cid 
-----+-------+-----
1    | Kern  | C1  
1    | Kern  | C2  
2    | Lund  | C3  
2    | Lund  | C7  
3    | Wu    | C4  
3    | Wu    | C5  
4    | Ilves | NULL
NULL | NULL  | C6  
(8 rows)
```

Two more joins return only *one side's* attributes. The **semijoin** R ⋉ S keeps the tuples of R that have a partner in S: `student ⋉ π_sid(passed exams)` gives Ines, Jonas, Kira, Lukas, Mara, Olga (6 rows). The **antijoin** R ▷ S keeps those that have none: `student ▷ π_sid(enrolment)` gives only Pavel. They answer "exists" and "does not exist" and, unlike the full join, never multiply tuples. Remember the antijoin; it is the algebra of "customers without orders" and half of L02.

**Derived set operations.** Intersection is not primitive: R ∩ S = R − (R − S). The demo checks it. Think of R − S as "R without the shared part", and subtract that from R to be left with the shared part.

**Division.** "Which students passed *every* course of professor Kern?" The words *every* and *for all* have no direct operator among the six, so work it out. Let P(sid, cid) be the passed exams and K(cid) = {C1, C2} Kern's courses. A student qualifies when **no course of Kern is missing** from his passed courses. Step by step:

1. Take all students that appear in P: π_sid(P) = {1, 2, 3, 4, 5, 7}.
2. Pair each with every Kern course: π_sid(P) × K, 12 pairs. This is what *would* be in P if everybody passed everything.
3. Remove what really is in P: (π_sid(P) × K) − P. What remains are the pairs "student s has *not* passed course c of Kern": six pairs: (3, C2), (4, C1), (4, C2), (5, C2), (7, C1), (7, C2). Note that (4, C1) is there because Lukas failed C1.
4. Students appearing in that leftover are the ones **missing something**: π_sid of it.
5. Subtract them from all: π_sid(P) − π_sid((π_sid(P) × K) − P).

The result for Kern is {1, 2}: Ines (1.7 and 2.3) and Jonas (passed C1 with 2.3 and C2 on attempt 2). This is **division**, written P ÷ K. The demo computes it three ways and gets the same answer each time:

```text
$ python demo_l01.py division
passed every course of Kern (courses ['C1', 'C2']): formula [1, 2] | counting [1, 2] | SQL double NOT EXISTS [1, 2]
passed every course of Wu (courses ['C4', 'C5']): formula [3, 7] | counting [3, 7] | SQL double NOT EXISTS [3, 7]

Note: the algebra result only contains students who passed at least one course; the SQL has every student for an empty course set.
professor without courses: algebra gives [1, 2, 3, 4, 5, 7] (students with a passed exam), SQL double NOT EXISTS gives all 8 students
```

The last two lines are a warning that will return in Lab 1. "For all x in an empty set" is true for everybody, but the algebra formula starts from the students that occur in P, so Pavel (who has no exam at all) cannot appear. The two formulations agree on non-empty divisors only. When you translate a "for all" sentence, ask: *what should happen when the set is empty?*

**Extended operators.** Two operations of every real query language are outside the six. **Grouping** γ_{G; f(a)}(R) forms one group per distinct value of the grouping attributes G and computes aggregates over each group (`count`, `sum`, `avg`, `min`, `max`), ignoring NULLs. Over the join of enrolment with course, grouped by student: Ines has 3 enrolments and 14 credits, Jonas 3 and 15, Kira 3 and 16, Lukas 2 and 10, Mara 2 and 9, Nils 1 and 4, Olga 2 and 12. **Ordering** is not an operator at all: its result is a *list*, not a set, so it can only be the last step. Both are exercised in L02.

```mermaid
flowchart LR
    six["Six primitives: select, project, rename, union, difference, product"]
    six --> theta["theta join = select after product"]
    theta --> nat["natural join = theta join on equal names, then project"]
    six --> inter["intersection = R minus (R minus S)"]
    nat --> semi["semijoin = project the join back onto R"]
    six --> anti["antijoin = R minus semijoin"]
    six --> div["division = project minus project of ((project times S) minus R)"]
    six -.-> outer["outer joins = join union the padded unmatched tuples"]
```

**How to read this diagram.** Each arrow reads "can be built from". The six primitives on the left are enough for everything else; the right-hand boxes are conveniences. The one thing to notice is that the dotted arrow for the outer joins is not a pure algebra identity of the six: it also needs a way to write NULL padding, which is why outer joins arrived later than the textbook algebra.

**In short:** pick rows with σ, pick columns with π, combine tables with joins, ask "exists" with the semijoin and "does not exist" with the antijoin, and ask "for all" with division, which is two subtractions.

🔬 **Section Challenge — operators**

**Challenge 1 (Trace):** Compute by hand `π_name(student ⋈ σ_{cid='C5'}(exam))` on the university data. How many rows does each intermediate step have?

**Challenge 2 (Predict):** What does `course ▷ π_cid(enrolment)` return, and what would `course ⋉ π_cid(enrolment)` have?

<details><summary>Answer</summary>

1. `σ_{cid='C5'}(exam)` keeps (3,C5,1,1.7) and (7,C5,1,1.7): 2 rows. Joining with student on `sid` matches sid 3 and 7, giving Kira and Olga (2 rows). Projecting on `name` gives {Kira, Olga}: 2 rows.
2. C6 and C7 appear in no enrolment row, so the antijoin returns C6 and C7 (2 rows); the semijoin returns the other five: C1 to C5.

</details>

## 5. Equivalent expressions are not equally expensive

Look at two ways to ask "which students passed Linear Algebra (C4)?". Guess before you read on: do they do the same amount of work?

- **A:** π_name(σ_{s.sid = x.sid ∧ cid = 'C4' ∧ grade ≤ 4.0}(student × exam)): build all pairs, then filter.
- **B:** π_name(student ⋈ π_sid(σ_{cid = 'C4' ∧ grade ≤ 4.0}(exam))): filter the exams first, then join.

Both give the same students. A produces a pair for every student and every exam. The evaluator counts every tuple that every operator hands to the next one:

```text
$ python demo_l01.py pushdown
A  pi(sigma(student x exam))  [university.sql] tuples produced
  scan student                          8
  rename s                              8
  scan exam                            14
  rename x                             14
  product                             112
  select (join + filter)                3
  project                               3
  TOTAL (intermediate + result)       162

B  pi(student |><| pi(sigma(exam)))  [university.sql] tuples produced
  scan student                          8
  scan exam                            14
  select on exam (pushed down)          3
  project                               3
  natural join                          3
  project                               3
  TOTAL (intermediate + result)        34

same result size: 3 = 3; intermediate tuples A:162  B:34  (A produces 4.8 times more)
```

On 8 students the difference is small. Run the same two expressions on 400 students and 2,400 exams (generated with a fixed seed in the demo):

```text
A  pi(sigma(student x exam))  [generated: 400 students, 2400 exams] tuples produced
  scan student                        400
  rename s                            400
  scan exam                          2400
  rename x                           2400
  product                          960000
  select (join + filter)              270
  project                             203
  TOTAL (intermediate + result)    966073

B  pi(student |><| pi(sigma(exam)))  [generated: 400 students, 2400 exams] tuples produced
  scan student                        400
  scan exam                          2400
  select on exam (pushed down)        270
  project                             203
  natural join                        203
  project                             203
  TOTAL (intermediate + result)      3679

same result size: 203 = 203; intermediate tuples A:966073  B:3679  (A produces 262.6 times more)
```

The product alone is 400 × 2,400 = 960,000 tuples, and it grows with the *product* of the table sizes, while B grows with their *sum*. This is the entire job of a query optimiser in one picture: keep the meaning, change the route. It is allowed to do so only because of **equivalence rules**. The most important one says when a selection may be moved below a join.

```mermaid
flowchart TB
    subgraph A["Expression A: filter last"]
        a1["student"] --> ap["product"]
        a2["exam"] --> ap
        ap --> as["select: same sid, C4, grade at most 4.0"]
        as --> aq["project name"]
    end
    subgraph B["Expression B: filter first"]
        b2["exam"] --> bs["select: C4, grade at most 4.0"]
        bs --> bj["join on sid"]
        b1["student"] --> bj
        bj --> bq["project name"]
    end
```

**How to read this diagram.** Each box is an operator, and arrows carry the tuples between them, bottom of the page being the result. In A the widest arrow is the one leaving "product": it carries all 112 (or 960,000) pairs. In B the filter sits directly on `exam`, so the arrow into the join carries only the 3 (or 270) exams that can matter. The thing to notice is that the two diagrams contain the same operators with the same conditions; only the order differs.

**The rule, and its proof.** *Claim:* if the predicate p mentions only attributes of R, then σ_p(R ⋈ S) = σ_p(R) ⋈ S. *Proof.* Show that the two sets contain the same tuples. Take a tuple t. Then t ∈ σ_p(R ⋈ S) ⟺ t ∈ R ⋈ S and p(t) is true ⟺ there are r ∈ R and s ∈ S that agree on the shared attributes, t is r and s glued together, and p(t) is true. Because p reads only attributes of R, p(t) is true exactly when p(r) is true. So this is ⟺ r ∈ σ_p(R) and s ∈ S agree on the shared attributes, and t is r glued to s ⟺ t ∈ σ_p(R) ⋈ S. Every step is an equivalence, so the sets are equal. ∎

Similar proofs give: σ commutes with ∪, σ_p(R − S) = σ_p(R) − S, and a projection can be pushed through a join as long as the join attributes are kept. **In short:** a selection may move to the side of the join that supplies all the attributes it mentions, because it only ever looked at that side.

**A rule that fails.** Does the same hold for an *outer* join? Test it before believing it. Let p = (grade ≤ 4.0), and compare σ_p(student ⟕ exam) with student ⟕ σ_p(exam).

```text
$ python demo_l01.py counterexample
claim:  sigma_p(S left-join X)  =  S left-join sigma_p(X)   with p = (grade <= 4.0)
left side  (filter after the join):  6 students  [1, 2, 3, 4, 5, 7]
right side (filter before the join): 8 students  [1, 2, 3, 4, 5, 6, 7, 8]
only on the right: [(6,), (8,)] - students without a passing exam, kept with NULL

for the inner join the two sides agree: True

sigma_p(R - T) = sigma_p(R) - T : True
sigma_p(R - T) = R - sigma_p(T) :  False    (false: it is R minus fewer tuples)
```

Nils (6) and Pavel (8) are the counterexample. On the left side the outer join keeps them with NULL grades, and then the selection throws them away, because `NULL ≤ 4.0` is unknown and a selection keeps only *true*. On the right side the selection runs first on `exam`, and the outer join afterwards keeps every student, padding with NULL. Where does the proof break? At the step "p(t) depends only on r": for a padded tuple, p reads the *padding*, and the padding exists only after the join. **In short:** a selection on the null-supplying side of an outer join cannot be pushed below it; it changes meaning, not just cost. This is also why the placement of a condition in `ON` versus `WHERE` matters in L02.

🔬 **Section Challenge — equivalences**

**Challenge 3 (Prove):** Show that σ_p(R ∪ S) = σ_p(R) ∪ σ_p(S).

**Challenge 4 (Counterexample):** Is π_A(R ∩ S) = π_A(R) ∩ π_A(S)? If not, give a small R and S.

<details><summary>Answer</summary>

3. t ∈ σ_p(R ∪ S) ⟺ t ∈ R ∪ S and p(t) is true ⟺ (t ∈ R and p(t)) or (t ∈ S and p(t)) ⟺ t ∈ σ_p(R) ∪ σ_p(S). The selection looks at one tuple at a time, so the union can be taken before or after.
4. No. Let R = {(1, a)} and S = {(1, b)} with attributes (A, B). R ∩ S = ∅, so the left side is empty, but π_A(R) ∩ π_A(S) = {1}. Projection loses the information that decides whether two tuples are the same tuple. (The inclusion ⊆ always holds.)

</details>

## 6. Sets and bags: the first place SQL differs from the algebra

How many rows does `select major from student` return: 4 or 8? The algebra says 4, because a relation is a set. SQL says 8, because a SQL table is a **bag** (multiset): it may hold duplicates and counts them. Removing duplicates is a separate, deliberate act: `select distinct`.

```text
$ python demo_l01.py bag
pi[major](student) as a set: 4 tuples
pi[major](student) as a bag: 8 tuples
SQL: select major from student -> 8 rows; select distinct major -> 4 rows

bags R = {1,1,1,2}, T = {1,1,3}
  R union all T     : [1, 1, 1, 1, 1, 2, 3]
  R intersect all T : [1, 1]
  R except all T    : [1, 2]
  sets: union / intersect / except: [1, 2, 3] [1] [2]
  SQL check: [['1'], ['2']]

for sets, intersection is a join on all attributes; with duplicates the counts differ:
  R join T (bag) has 6 tuples, R intersect all T has 2
```

Why does SQL keep duplicates? Because removing them is expensive (it needs sorting or hashing of the whole result, L09) and, more importantly, because aggregates need them: `avg(grade)` over a list of grades must count a grade of 2.3 twice if two exams got 2.3. If duplicates were removed in the middle, averages would be wrong. The multiplicity rules for bags are: UNION ALL adds multiplicities, INTERSECT ALL takes the minimum, EXCEPT ALL subtracts (never below zero). Several set-algebra laws stop holding. For sets, R ∩ S equals the natural join of R and S on all attributes; for the bags above, the join has 3 · 2 + 0 = 6 tuples and the bag intersection has 2.

**In short:** the algebra works on sets, SQL on bags; equivalences proved for sets must be re-checked for bags, and the multiplicity of every operator needs a rule.

## 7. Languages with the same power, and what "complete" means

So far you described *how to compute*: take the product, filter, project. There is a second way to describe the same answer: say what the answer *is*. In **tuple relational calculus** a query is `{ t.name | t ∈ student ∧ ∃e ∈ exam (e.sid = t.sid ∧ e.cid = 'C4' ∧ e.grade ≤ 4.0) }`: "the names of the students for whom a passing C4 exam exists". The algebra is procedural (a recipe), the calculus is declarative (a specification), and SQL is a mix of the two that leans to the calculus.

A calculus formula can ask nonsense: `{ t | ¬(t ∈ student) }` means "everything that is not a student", an infinite set. A formula is **safe** if its answer only uses values that occur in the database. **Codd's theorem** says that the relational algebra and the safe tuple calculus can express exactly the same queries. A language is called **relationally complete** if it can express every algebra query. SQL is relationally complete (selection is `where`, projection is the select list, product is `from a, b`, union and difference are `union` and `except`, renaming is `as`).

Complete does not mean *all-powerful*. The algebra has no loop. Consider "all courses you must take before C7", directly or indirectly: this is the transitive closure of `prereq`. With one join you find prerequisites of prerequisites; for a chain of any length you need as many joins as the chain is long:

```text
$ python demo_l01.py closure
prereq edges (cid requires req): [('C2', 'C1'), ('C3', 'C2'), ('C3', 'C4'), ('C5', 'C4'), ('C7', 'C3'), ('C7', 'C6')]
  expression with 0 join(s): 6 pairs
  expression with 1 join(s): 9 pairs
  expression with 2 join(s): 10 pairs
fixpoint iteration: 10 pairs after 3 rounds (the last round adds nothing)
longest chain needs: 2 joins - the number depends on the DATA, and no fixed algebra expression has that property
```

An algebra expression has a fixed number of joins, written before the data is seen; the chain length is a property of the data. It is a known result (Aho and Ullman, 1979) that the closure cannot be written in the algebra at all; it is stated here without proof, and the demo shows the reason in miniature. The fix is to add a loop that runs until nothing new appears, a **fixpoint**, which is the subject of L03's recursive queries.

**In short:** algebra, safe calculus and the core of SQL can say the same things; none of them can say "keep joining until nothing changes", and that needs recursion.

🔬 **Section Challenge — bags and closure**

**Challenge 5 (Predict):** For the bag R = {1, 1, 2} and T = {1, 2, 2}, what are R ∩ T (all), R − T (all) and R ∪ T (all)?

**Challenge 6 (Explain):** Why would a company that stores its organisation chart as (employee, manager) rows need recursion to ask for "everybody below Eva, at any depth"?

<details><summary>Answer</summary>

5. Intersect all takes minima: {1, 2}. Except all subtracts: 1 appears 2 − 1 = 1 time, 2 appears max(0, 1 − 2) = 0 times: {1}. Union all adds: {1, 1, 1, 2, 2, 2}.
6. One join finds the direct reports, a second one the reports of reports, and so on. The depth is a fact about the data; a fixed expression handles only a fixed depth, exactly as the closure demo shows.

</details>

## 8. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| A count is off by one or more after a join | A tuple with a NULL join value has no partner, so an inner join drops it silently | Compare `count(*)` of the left table with the join result; look for NULL in the join column | Use a left outer join, or declare the column `NOT NULL` if it must not be missing |
| "Students who passed everything" returns people who did nothing, or nobody | Division with an empty or unexpected divisor; the formula starts from the wrong set | Run the query once with the divisor emptied | Decide explicitly what the empty case means and write it in the query (`not exists`, see Lab 1) |
| A query is fast on test data and unusable in production | Equivalent expression forms cost differently; a product or an unfiltered join is built first | Read the plan (L10); count rows between nodes | State the query so that filters are on the right side of joins; let the optimiser push them |
| An outer join returns fewer rows than expected | A condition on the null-supplying side was put in `WHERE`, which removes the padded rows | Move the condition into `ON` and compare | Use `ON` for join conditions that must not remove preserved tuples (L02) |
| Row counts differ between "the same" queries | One of them uses set semantics (`distinct`, `union`) and the other bag semantics (`union all`) | Count both with and without `distinct` | Decide which semantics you mean; write it |
| Two registrations for the last seat | A read-check-write done in the application | The lost-update demo; look for `select` followed by `update` in the code | One statement that checks and updates, or a constraint (L11) |
| A professor has two departments | The fact "dept of professor" was stored on every registration line | `select name, count(distinct dept) ... group by name having count(distinct dept) > 1` | Store each fact once, in its own table (L04, L05) |

## 9. Summary

- A shared file gives redundancy, update, insertion and deletion anomalies, and lost updates; a database system exists to prevent them, and data independence lets you ask for results without fixing the route.
- A relation is a set of tuples over named attributes. Keys, foreign keys and NULL are the vocabulary of integrity; NULL breaks two-valued logic.
- Relational algebra has six primitives (σ, π, ρ, ∪, −, ×); joins, intersection, semijoin, antijoin and division are built from them, and grouping and ordering extend them.
- Equivalence rules are provable; pushing a selection below a join is correct, below the null-supplying side of an outer join it is not. Equivalent expressions can differ by a factor of hundreds in the tuples they produce.
- SQL works on bags; relational completeness is a floor, not a ceiling, and the algebra cannot express transitive closure.

**Next:** [L02](L02_SQL_Queries_Joins_Grouping_And_NULL.md) turns these operators into SQL and shows what the SQL form of each does with NULL, duplicates and order.

## 10. Reading

- DSC Ch 1 *Introduction*, Ch 2 *Introduction to the Relational Model* (the syllabus lists the verified chapter titles).
- Do next: [Lab 1](../labs/LAB1_SQL_Queries.md) uses the data set above; [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md) exercises 1-4 use the evaluator.
