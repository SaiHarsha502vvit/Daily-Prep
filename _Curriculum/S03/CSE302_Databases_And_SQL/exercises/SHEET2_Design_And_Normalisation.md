> **Navigation**: [← B3-DB syllabus](../README.md) · Weeks 4-6 · Lectures: [L04](../lectures/L04_Entity_Relationship_Design.md), [L05](../lectures/L05_Functional_Dependencies_And_Normal_Forms.md), [L06](../lectures/L06_Integrity_Views_Triggers_And_Application_Access.md) · Lab: [Lab 3](../labs/LAB3_Design_And_Normalisation.md)

# Exercise Sheet 2 — Design and Normalisation

**How to use this sheet.** Work on paper first, then compare with the solution. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md): outcome 3 is designing a schema from a requirement, 4 is normalising, 5 is protecting data with constraints, views, privileges and parameterised statements) and the lecture section it draws on. Ordering: ★ warm-up, ★★ core, ★★★ exam-level. Every computed answer is reproduced by [`../labs/lab3/sheet2_check.py`](../labs/lab3/sheet2_check.py), which runs the SQL on the private server and prints one `[PASS]` line per claim; run it from `labs/lab3/` with `python sheet2_check.py` after reading a solution.

---

### Exercise 1 ★★ — An ER model from prose (outcome 3; L04 sections 1–16)

A small library keeps these records. **Members** have a card number, a name and optionally an e-mail address; no two members share an e-mail address. **Books** have an ISBN and a title. The library owns several **copies** of each book, numbered 1, 2, 3, ... within the book; each copy stands on one shelf. A member **borrows** a copy for a period of days; the history of loans is kept, and a copy cannot be on two loans at the same time. A member may have at most 5 open loans.

(a) List the entities, name the weak one, and give the (min, max) pairs for member and copy in *borrows*. (b) Write the DDL. (c) Which rule can your keys not enforce, and what tool of L06 would?

<details><summary>Solution</summary>

(a) Entities: member (key `card_no`), book (key `isbn`), copy, loan. **Copy is weak**: its number is only unique within a book, so its key is (`isbn`, `copy_no`). The relationship *borrows* has attributes (the period), so it becomes the table `loan`. Member in *borrows*: (0, N); copy in *borrows*: (0, N) over time, but never two at the same moment (an overlap rule, not a cardinality).

(b)

```sql
create extension btree_gist;
create table member (card_no int primary key, name text not null, email text unique);
create table book (isbn text primary key, title text not null);
create table copy (isbn text not null references book on delete cascade,
                   copy_no int not null check (copy_no > 0), shelf text not null,
                   primary key (isbn, copy_no));
create table loan (loan_id int generated always as identity primary key,
                   card_no int not null references member,
                   isbn text not null, copy_no int not null,
                   during daterange not null check (not lower_inf(during) and not upper_inf(during)),
                   foreign key (isbn, copy_no) references copy,
                   exclude using gist (isbn with =, copy_no with =, during with &&));
```

The script confirms: a duplicate e-mail is refused (23505), two members without e-mail are accepted, a copy of an unknown book is refused (23503), a second loan of the same copy that overlaps is refused (23P01), a loan starting on the day the previous one ends is accepted (a `daterange` is half-open), and copy 1 of a second book is accepted.

(c) "At most 5 open loans per member" is a maximum above 1: no key counts. The script shows a sixth loan accepted. A trigger that counts (and a lock on the member row so that two sessions cannot both pass), or a counter column with a `CHECK (open_loans <= 5)` kept up to date by triggers, would enforce it (L06 sections 4 and 6).

</details>

**Grading.** Full: copy identified as weak with the composite key, loan as a table with the overlap rule as an exclusion constraint or an honest statement that keys cannot express it, and the limit of 5 named as not enforced by keys. Partial: a correct schema that gives `copy_no` as the sole key of `copy`, or that checks overlap only in prose. None: one table with repeated member data per loan.

---

### Exercise 2 ★ — Reading cardinalities (outcome 3; L04 section 5)

```mermaid
erDiagram
    WARD ||--|{ BED : "contains"
    PATIENT |o--o| BED : "occupies"
    NURSE }o--o{ WARD : "covers"
    PATIENT ||--o{ ADMISSION : "has"
```

**How to read this diagram.** Boxes are entity sets and lines are relationship sets with a verb. At each end, the symbols say how many of the entity *at that end* take part for one entity at the other end (a bar for "at least one", a circle for "zero is allowed", `||` for exactly one, a crow's foot for "many").

(a) Give the (min, max) pair of each of the eight line ends, as "entity in relationship". (b) The hospital adds the rule "every ward is covered by at least one nurse". Which pair changes, and can primary and foreign keys enforce it?

<details><summary>Solution</summary>

The symbol next to an entity says how many of *that entity* relate to one instance of the entity at the other end. (a) *contains*: Ward (1, N) (a ward has one or more beds), Bed (1, 1) (a bed is in exactly one ward). *occupies*: Patient (0, 1) (a patient occupies at most one bed), Bed (0, 1) (a bed holds at most one patient). *covers*: Nurse (0, N), Ward (0, N). *has*: Patient (0, N), Admission (1, 1).

(b) The ward's pair in *covers* becomes (1, N). Keys cannot enforce it: it is a minimum of 1 on the many side, the same situation as "every site has a room" in L04. A deferrable constraint trigger, as in L06 section 3, checks it at commit time.

</details>

**Grading.** Full: all eight pairs, read from the correct side, and the minimum-1 rule recognised as unenforceable by keys. Partial: six or seven pairs right, or the pairs read from the wrong side consistently (swapped meaning, correct reasoning). None: counting only one end per line.

---

### Exercise 3 ★ — Closures and keys (outcome 4; L05 sections 8–10)

R(A, B, C, D, E, F) with F = { A → B, B → C, CD → E, E → A, F → D }. Compute the closures of {A, F}, {F}, {C, F} and {B, D}. Then find all candidate keys and the prime attributes.

<details><summary>Solution</summary>

{A, F}⁺: F → D gives D; A → B gives B; B → C gives C; CD → E gives E: **ABCDEF**, so AF is a superkey. {F}⁺ = **DF** (F → D, and nothing starts from D alone). {C, F}⁺: F → D; CD → E; E → A; A → B: **ABCDEF**. {B, D}⁺: B → C; CD → E; E → A: **ABCDE**, no F: F is on no right side, so it is in every key and BD is not a superkey.

Keys: F must be in every key; {F}⁺ = DF is not enough. Adding one attribute: AF, BF, CF and EF all reach everything (the cycle A → B → C → (with D) E → A means each of A, B, C, E gets all the others); DF adds nothing. So the **candidate keys are AF, BF, CF, EF**, and the prime attributes are **A, B, C, E, F**; D is the only non-prime attribute.

</details>

**Grading.** Full: all four closures and all four keys, with the argument that F is in every key. Partial: closures right, keys incomplete (for example only AF). None: closures computed by guessing, without applying the rules to a growing set.

---

### Exercise 4 ★★ — A minimal cover (outcome 4; L05 section 11)

Find a minimal cover of G = { A → BC, B → C, AB → D, D → A, C → D }. Show the three steps.

<details><summary>Solution</summary>

Step 1, single right sides: A → B, A → C, B → C, AB → D, D → A, C → D.

Step 2, extraneous left attributes. Only AB → D has a two-attribute left side. Is A extraneous? Compute {B}⁺ under the current set: B → C, C → D, D → A, so D ∈ {B}⁺, and A is extraneous: AB → D becomes **B → D**.

Step 3, redundant FDs. A → C follows from A → B and B → C: remove it. B → D follows from B → C and C → D: remove it. Nothing else is redundant: removing A → B leaves {A}⁺ = {A}; removing B → C leaves B with nothing; removing C → D leaves C with nothing; removing D → A leaves D with nothing.

**Cover: A → B, B → C, C → D, D → A** (a cycle through four attributes). The script confirms that it is equivalent to G, that no rule is redundant, that every left side is one attribute, and that dropping A from AB → D keeps the set equivalent.

</details>

**Grading.** Full: the three steps in the right order and the cycle as the result. Partial: a correct cover reached by a different valid order, or the right cover without the working. None: a set that is not equivalent to G, or one that still contains B → D or A → C.

---

### Exercise 5 ★★ — A BCNF decomposition that loses a dependency (outcome 4; L05 sections 22–25)

A clinic records, for each patient P, the doctor D who treats them for a specialty S. The rules: a patient has one doctor per specialty (PS → D), and a doctor has one specialty (D → S). (a) Find the candidate keys and say whether R(P, D, S) is in 3NF and in BCNF. (b) Decompose into BCNF. (c) Give two inserts, one into each table, that both tables accept and whose join violates PS → D. (d) Give a 3NF design that enforces both rules with keys.

<details><summary>Solution</summary>

(a) Keys: **PS** (PS → D, D → S) and **PD** (D → S). D → S has a left side that is not a superkey ({D}⁺ = DS), so R is **not in BCNF**; but S is prime (it is in the key PS), so R **is in 3NF**.

(b) Split on D → S into **(D, S)** and **(P, D)**. The shared attribute D is a key of (D, S), so the split is lossless.

(c) With `doctor_spec(doctor primary key, specialty)` and `patient_doc(patient, doctor references doctor_spec, primary key (patient, doctor))`: insert doctors (Ward, cardiology) and (Hale, cardiology), then `('Pia', 'Ward')` and `('Pia', 'Hale')` into `patient_doc`. Both are accepted. The join shows Pia with **2** doctors in cardiology, violating PS → D. The script checks that D → S is preserved by the fragments but PS → D is not (it needs P and S together, and no fragment holds both).

(d) Keep the 3NF table and enforce D → S with a composite foreign key:

```sql
create table doc_spec3 (doctor text primary key, specialty text not null, unique (doctor, specialty));
create table pat_doc3 (patient text not null, specialty text not null, doctor text not null,
                       primary key (patient, specialty),
                       foreign key (doctor, specialty) references doc_spec3 (doctor, specialty));
```

The primary key enforces PS → D; the foreign key enforces D → S. The script shows a second cardiologist for Pia refused (23505), a doctor with the wrong specialty refused (23503), and a second specialty with its own doctor accepted.

</details>

**Grading.** Full: both keys, 3NF but not BCNF with the prime-attribute reason, the lossless split, two accepted inserts with the join showing the violation, and a design where the server refuses both. Partial: everything except (d), or a correct (c) with the dependency named wrongly. None: claiming the decomposition preserves PS → D.

---

### Exercise 6 ★★ — A lossless proof by chase (outcome 4; L05 sections 18–20)

R(A, B, C, D, E) with F = { A → C, B → C, C → D, DE → C, CE → A } is split into R₁ = AD, R₂ = AB, R₃ = BE, R₄ = CDE, R₅ = AE. Show with a chase that the decomposition is lossless. Is it still lossless without R₅?

<details><summary>Solution</summary>

Initial tableau (a_X known, bᵢX unknown in row i):

| | A | B | C | D | E |
| --- | --- | --- | --- | --- | --- |
| R₁ | a | b1B | b1C | a | b1E |
| R₂ | a | a | b2C | b2D | b2E |
| R₃ | b3A | a | b3C | b3D | a |
| R₄ | b4A | b4B | a | a | a |
| R₅ | a | b5B | b5C | b5D | a |

A → C: R₁, R₂ and R₅ agree on A (all known), so their C cells are equated (b1C = b2C = b5C). B → C: R₂ and R₃ agree on B, so b3C joins them: one unknown C value is shared by R₁, R₂, R₃, R₅. C → D: those four rows now agree on C, so their D cells become the known a_D. DE → C: R₃ and R₄ agree on D and E (both known), so R₃'s C becomes the known a_C, and with it the shared C of R₁, R₂, R₅. CE → A: R₃, R₄ and R₅ now all have known C and E, so their A cells are equated, and R₅'s known A reaches R₃ and R₄. Row R₃ = (a, a, a, a, a): **lossless**.

Without R₅ the chase ends with no all-known row: **lossy** (the script computes both answers with its own chase). R₅ is the only row that is known on both A and E; without it, CE → A can only equate the two unknown A cells of R₃ and R₄, and E is never determined by anything, so the E cells of R₁ and R₂ stay unknown.

</details>

**Grading.** Full: a tableau, each step named with its FD, an all-known row, and the second answer. Partial: correct final answer with the chase skipped or unjustified. None: applying the binary test to a five-way split.

---

### Exercise 7 ★★★ — A fourth-normal-form case (outcome 4; L05 section 27)

A table `ctb (course, teacher, book)` records that every teacher of a course uses every book of the course. It holds: (DB, Ng, Ullman), (DB, Ng, Garcia), (DB, Rao, Ullman), (DB, Rao, Garcia), (OS, Ng, Tanenbaum). (a) State the multivalued dependency. (b) Is the table in BCNF? (c) Decompose into 4NF and check by counting that the join gives the original back. (d) A new book Silberschatz is added for DB by inserting only (DB, Ng, Silberschatz). What does the table now claim, and how many rows are missing?

<details><summary>Solution</summary>

(a) **course ↠ teacher** (and equivalently course ↠ book): for a given course, the set of teachers is independent of the set of books. (b) The only key is all three columns and there are no FDs: **in BCNF**, but not in 4NF (course is not a superkey of the MVD). (c) Split into `ct (course, teacher)` (3 rows) and `cb (course, book)` (3 rows). Their join has **5 rows** and `join except original` has **0** rows: lossless. (d) The table now says Silberschatz is a book of the course taught by Ng and not by Rao, which contradicts the MVD. The script counts **1 missing row**, (DB, Rao, Silberschatz): in the 4NF design the same fact is one row in `cb`.

</details>

**Grading.** Full: the MVD stated in both forms, BCNF but not 4NF, a decomposition with the counts, and the missing row. Partial: the decomposition without the justification. None: proposing a key to fix it.

---

### Exercise 8 ★★ — A deferrable constraint (outcome 5; L06 section 6)

`dept (dept_id, name, manager_id not null)` and `emp (emp_id, name, dept_id not null references dept)`: every department has a manager who is an employee, and every employee belongs to a department. (a) Add the foreign key from `dept.manager_id` to `emp` as plain constraints: show that the first department and its manager cannot be inserted in either order. (b) Make it work with one change. (c) What happens at `COMMIT` if the manager's row is never inserted?

<details><summary>Solution</summary>

(a) Inserting the department first fails because the manager does not exist (23503); inserting the manager first fails because the department does not exist (23503). Each row needs the other. (b) Declare the second foreign key `deferrable initially deferred`: `alter table dept add constraint dept_manager foreign key (manager_id) references emp deferrable initially deferred;`. One deferrable constraint is enough: the other is satisfied by inserting the department first in the transaction. In one transaction (`begin; insert into dept values (1, 'ER', 100); insert into emp values (100, 'Ann', 1); commit;`) both inserts are accepted. (c) The `COMMIT` fails with SQLSTATE 23503 and the whole transaction, including the department row, is rolled back; the script shows the department count stays 1 after the failed attempt.

</details>

**Grading.** Full: both failures explained by the circular need, the deferrable declaration, the transaction, and the failure at commit with rollback of everything. Partial: `ALTER ... DISABLE TRIGGER`-style workarounds that remove the constraint. None: making `manager_id` nullable without saying that this changes the rule.

---

### Exercise 9 ★★★ — An injection analysis (outcome 5; L06 sections 17–19)

```sql
create function report_unsafe(p_customer text, p_min int, p_sort text)
returns table (order_id int, customer text, total int) language plpgsql as $$
begin
    return query execute 'select order_id, customer, total from orders where customer = '''
        || p_customer || ''' and total >= ' || p_min || ' order by ' || p_sort;
end $$;
```

(a) Which of the three parameters is an injection point? For each, give an input that makes the function do something it should not (the database has the tables `orders` and `staff_login`). (b) Write the safe version.

<details><summary>Solution</summary>

(a) **`p_customer`** is pasted between quotes: the input `x' or '1'='1` returns all three orders (the script: 3 rows, against 1 for a normal call). **`p_sort`** is pasted as SQL: the input `(select 1 / (count(*) - count(*)) from staff_login)` executes a subquery on another table (the script: division by zero, SQLSTATE 22012). **`p_min`** is *not* an injection point, because it has type `int`: a text such as `'0 or 1=1'` fails with 22P02 before the function body runs.

(b) A value goes in as a parameter; a column name is chosen from a fixed list:

```sql
create function report_safe(p_customer text, p_min int, p_sort text)
returns table (order_id int, customer text, total int) language plpgsql as $$
declare col text := case p_sort when 'total' then 'total' when 'order_id' then 'order_id'
                                when 'customer' then 'customer' end;
begin
    if col is null then raise exception 'invalid sort column' using errcode = '22023'; end if;
    return query execute format('select order_id, customer, total from orders where customer = $1 and total >= $2 order by %I', col)
        using p_customer, p_min;
end $$;
```

The script: the quote attack returns 0 rows, the subquery in `p_sort` is refused with 22023, and a legal sort returns the order.

</details>

**Grading.** Full: both injection points with working inputs, the reason `p_min` is safe, parameters for the values and an allow-list (or `%I` after an allow-list) for the identifier. Partial: only `p_customer` found, or quotes "escaped" by a hand-written replace. None: validating the input with a blacklist of words.

---

### Exercise 10 ★★ — Privileges (outcome 5; L06 section 15)

A school table `grade (student_id, class_id, teacher_id, score, remark)`. Rules: a **teacher** sees and changes the `score` of the grades of their own classes only (rows with their `teacher_id`), cannot change anything else and cannot delete; a **student** sees only their own grades and changes nothing; a **counsellor** sees which students are in which classes but never the scores or remarks. The application sets `app.uid` after login. Write the roles, grants and policies.

<details><summary>Solution</summary>

```sql
create role teacher_x; create role counsellor_x; create role student_x;
grant select, update (score) on grade to teacher_x;
grant select (student_id, class_id) on grade to counsellor_x;
grant select on grade to student_x;
alter table grade enable row level security;
create policy t_rows on grade for all to teacher_x
    using (teacher_id = current_setting('app.uid')::int)
    with check (teacher_id = current_setting('app.uid')::int);
create policy s_rows on grade for select to student_x using (student_id = current_setting('app.uid')::int);
create policy c_rows on grade for select to counsellor_x using (true);
```

Column grants fix *which columns*, policies fix *which rows*. The script, run as each role: teacher 7 sees 2 of the 4 rows, teacher 8 sees 2; student 1 sees 2 and cannot update (42501); the counsellor reads 4 student ids but `sum(score)` is refused (42501); teacher 7 updates 1 row of their own class and **0 rows** of another teacher's class (the policy hides them; no error); the teacher cannot delete or change `remark` (42501 both). The names `app.uid` rather than `app.user`: `user` is a reserved word and the setting must be a valid name.

</details>

**Grading.** Full: column grants and row policies combined correctly, the `WITH CHECK` on the teacher policy (so a teacher cannot move a row to another teacher), and the remark that RLS trusts whoever sets `app.uid`. Partial: only table-level grants, or policies without column grants. None: using views without privileges so that the base table stays readable.
