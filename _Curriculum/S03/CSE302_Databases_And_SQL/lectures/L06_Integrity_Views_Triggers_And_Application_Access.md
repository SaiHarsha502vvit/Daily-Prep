> **Navigation**: [← B3-DB syllabus](../README.md) · Week 6 · Previous: [L05](L05_Functional_Dependencies_And_Normal_Forms.md) · Exercises: [Sheet 2](../exercises/SHEET2_Design_And_Normalisation.md) · Lab: [Lab 3](../labs/LAB3_Design_And_Normalisation.md)

# L06 — Integrity, Views, Triggers, Privileges and Application Access

| | |
| --- | --- |
| **Why this matters** | Put each data rule where it still holds when several programs write to the database. |
| **What you can do afterwards** | (1) say for each kind of constraint (CHECK, UNIQUE, foreign key actions, deferrable constraints, partial unique indexes, exclusion constraints) which bad row it refuses, which it lets through (including with NULL), and why; (2) show with two live sessions that a check in the application lets a bad state in and that the same rule inside the schema does not; (3) explain which views can be written to, what `WITH CHECK OPTION` adds, and when a materialised view is stale; (4) write row and statement triggers, and list what triggers hide; (5) grant the least privilege with column grants and row-level security; (6) show the text of the statement that really arrives at the server in an injection, and explain why a parameter stops it and what it cannot do; (7) say which `ALTER TABLE` commands rewrite a table and which lock they take, and plan a change without downtime. |
| **You need** | [L01](L01_Relational_Model_And_Algebra.md) (keys, NULL, the two-programs example of section 10), [L02](L02_SQL_Queries_Joins_Grouping_And_NULL.md) (NULL in comparisons), [L04](L04_Entity_Relationship_Design.md) (the clinic schema, what keys cannot enforce), [L05](L05_Functional_Dependencies_And_Normal_Forms.md) (rules that keys carry); B3-OS helps for the lock discussion |
| **Reading** | DSC Ch 4 *Intermediate SQL*, Ch 9 *Application Development*; PG Ch 5 *Data Definition* |
| **Time and route** | Two sittings of about 100 minutes: Part 1 is sections 1–8 (the database refuses bad rows), Part 2 is sections 9–24 (views, triggers, privileges, programs, changing a live table). Sections 1–8 cover constraints and races. Sections 9–16 cover views and access. Sections 17–22 cover application boundaries and schema changes. Use Sheet 2. |
| **Verified on** | PostgreSQL 17.4, Python 3.13. Every table and output below is printed by [`../labs/lab3/demo_l06.py`](../labs/lab3/demo_l06.py); run `python demo_l06.py <command>` from `labs/lab3/`, with the command named next to each result. Sessions A, B, C are live connections opened by `pgcourse.py`. The clinic schema is [`clinic_schema.sql`](../labs/lab3/clinic_schema.sql). |

## Before you start

[L04](L04_Entity_Relationship_Design.md) describes what keys enforce. [L02](L02_SQL_Queries_Joins_Grouping_And_NULL.md) distinguishes false from unknown in SQL predicates.

## The big picture

**The whole lecture in five sentences.** A rule that every program must remember will be forgotten by one of them, so the safest place for a rule is the schema, where the server checks it for everybody. Each kind of constraint refuses one kind of bad row, and every one of them has a corner (NULL, timing, circular references) where it lets something through that you did not expect. Views, triggers and privileges decide who sees what and what happens automatically, and each hides something that you must make findable. A program that builds SQL as text gives its users the power to write SQL, and the cure is to send values separately from the statement. Finally, a change to a live table can queue every reader behind it, so you must know which commands rewrite and which lock they take.

```mermaid
flowchart LR
    A["Application attempt"] --> B["Database rule"]
    B --> C["Accepted state"]
    C --> D["Observed result"]
```

**How to read this diagram.** Start with a write attempt. The database either enforces the invariant or exposes that the rule needs a different mechanism. Verify the outcome from a separate connection.

---

# Part 1 — The database refuses bad rows

## 1. The rule that lived in the booking screen

The clinic's front-desk program has a function `book(doctor, time)`. It asks the database "is this doctor free?", and if the answer is yes, it inserts the appointment. Everyone agrees this is correct, and for a year it is. Then on a busy Monday two receptionists book the same doctor for 9:00, and both bookings go through. Nobody wrote a bug.

There are two places where a rule can live:

| | A rule kept by the **program** | A rule kept by the **database** |
| --- | --- | --- |
| Who checks it | every program that touches the data, each in its own code | the server, once, for everybody |
| What happens when a new program is written | its author must remember the rule | nothing to remember |
| What happens when two programs run at once | may both pass the check (section 8) | the second one waits and is refused |

L04 ended with rules that keys could not carry: a minimum of one room per site, a maximum of eight appointments a day, a circular reference between site and doctor. This lecture supplies the tools for them, starting with the constraints you know and the places where each one surprises people. **Each section asks the same three questions: what do we want to prevent, what is the bad row, and what does the server say?**

## 2. CHECK: a rule about one row, and what it does with NULL

**What we want to prevent.** A room with no seats. Rule 2 of the clinic says a room has a number of seats, and the number must make sense.

**The bad row.** Room 3 of site 1 with 0 seats (`python demo_l06.py constraints`):

```text
$ python demo_l06.py constraints
insert into room values (1, 3, 0);
ERROR:  new row for relation "room" violates check constraint "room_seats_check"
DETAIL:  Failing row contains (1, 3, 0).
```

**The refusal.** The table was declared with `seats int not null default 1 check (seats > 0)`, a **CHECK constraint**: a condition on the columns of **one row**, checked on every insert and update.

**Now a corner.** Take a fresh table with `x int check (x > 0)`. **Guess first:** can you insert NULL?

```text
$ python demo_l06.py constraints
create table t_check (x int check (x > 0));
CREATE TABLE
insert into t_check values (5), (null);
INSERT 0 2
```

Yes. Both rows are in:

| x | `x > 0` | what CHECK does |
| --- | --- | --- |
| 5 | true | accepts |
| NULL | **unknown** | accepts |

**What happened?** A CHECK refuses a row only when its condition is **false**. With NULL, `x > 0` is *unknown* (L02): "we do not know whether a missing number is positive". Unknown is not false, so the row passes.

**The repair.** If a missing value must be refused too, say so with `NOT NULL`. Repeat the experiment:

```text
$ python demo_l06.py constraints
create table t_check2 (x int not null check (x > 0));
CREATE TABLE
insert into t_check2 values (null);
ERROR:  null value in column "x" of relation "t_check2" violates not-null constraint
DETAIL:  Failing row contains (null).
insert into t_check2 values (-1);
ERROR:  new row for relation "t_check2" violates check constraint "t_check2_x_check"
DETAIL:  Failing row contains (-1).
insert into t_check2 values (5);
INSERT 0 1
```

Now NULL and -1 are refused by two different constraints, and 5 passes.

**What people mix up.** "CHECK means: the condition must be true." It means: the condition must **not be false**. Whenever a CHECK looks at a column that may be NULL, ask what the row does when the column is NULL.

## 3. UNIQUE and NULL: two unknowns are not the same value

**What we want to prevent.** Two patients with the same e-mail address (rule 5 of L04). **The bad row:** a second patient whose address is already taken. L04, section 10, showed that it is refused. The interesting question is the opposite one: three patients have *no* address (Bo, Di, and Fay, who arrives now). Are they not equal to one another?

```text
$ python demo_l06.py constraints
insert into patient (name, born, email) values ('Fay', '1985-05-05', null);
INSERT 0 1
select count(*) as patients_without_email from patient where email is null;
 patients_without_email 
------------------------
                      3
```

| patient | email |
| --- | --- |
| Bo | NULL |
| Di | NULL |
| Fay | NULL |

**What happened?** `UNIQUE` refuses two rows only when it can say that their values are **equal**. Is NULL equal to NULL? Two unknown values may or may not be the same, so the answer is "unknown", and unknown is not a collision. Three unknown e-mails are three different unknowns. That is exactly what rule 5 wants.

**When you want the opposite.** Sometimes one NULL is allowed but not two (at most one row without a value). PostgreSQL 15 and newer has `unique nulls not distinct`:

```text
$ python demo_l06.py constraints
create table t_nn (email text unique nulls not distinct);
CREATE TABLE
insert into t_nn values (null);
INSERT 0 1
insert into t_nn values (null);
ERROR:  duplicate key value violates unique constraint "t_nn_email_key"
DETAIL:  Key (email)=(null) already exists.
```

| Constraint | NULL and NULL | Used when |
| --- | --- | --- |
| `unique` (default) | different: both allowed | "optional, but unique when present" |
| `unique nulls not distinct` | the same: second refused | "at most one row without a value" |

## 4. Foreign key actions: what happens to the children when a parent goes

**What we want to prevent.** A child row pointing to a parent that no longer exists. But when the parent is deleted, what should happen to the children? There is no single answer, so the foreign key lets you choose. We try three on the same data (`python demo_l06.py fk_actions`). A parent table with two rows, and three child tables, one per choice:

| id | label |
| --- | --- |
| 1 | one |
| 2 | two |

| child table | id | p (the parent it points to) |
| --- | --- | --- |
| c_cascade | 1 | 1 |
| c_cascade | 2 | 1 |
| c_setnull | 1 | 1 |
| c_setnull | 2 | 1 |
| c_restrict | 1 | 2 |

**Do it, one choice at a time.** First delete parent 1, which has two children in `c_cascade` and two in `c_setnull`.

**`ON DELETE CASCADE`: the children go too.**

| c_cascade: id | p |
| --- | --- |
| (no rows) | |

Right for a room whose site is deleted (L04, section 7: a room is nothing without its site).

**`ON DELETE SET NULL`: the children stay, the pointer is cleared.**

| c_setnull: id | p |
| --- | --- |
| 1 | NULL |
| 2 | NULL |

Right for an optional link, such as a course whose professor leaves (L01, section 9).

**`ON DELETE RESTRICT`: the parent may not go.** Delete parent 2, which `c_restrict` still points to:

```text
$ python demo_l06.py fk_actions
delete from parent where id = 2;
ERROR:  update or delete on table "parent" violates foreign key constraint "c_restrict_p_fkey" on table "c_restrict"
DETAIL:  Key (id)=(2) is still referenced from table "c_restrict".
```

Right for patients with appointments: history must not vanish. The child row stays as it was, and the parent row 2 stays too.

| Action | Parent deleted | Children | Use for |
| --- | --- | --- | --- |
| `CASCADE` | gone | deleted | parts that cannot live alone |
| `SET NULL` | gone | kept, pointer cleared | optional links |
| `RESTRICT` / `NO ACTION` (default) | **refused** | untouched | records that must stay |

The default (`NO ACTION`) is the safest: refuse. The difference between `RESTRICT` and `NO ACTION` appears only for deferrable constraints, the next topic (the manual describes it; not verified here).

## 5. A partial unique index: "only one open entry at a time"

**What we want to prevent.** The clinic has a waiting list. A patient may be on it many times over the years, but only **one entry may be open** at a time. **The bad row:** a second open entry for patient 1. A plain `UNIQUE (patient_id)` would forbid *all* second entries, including the new one after the first was closed. We need a promise that covers only some rows (`python demo_l06.py constraints`):

```text
$ python demo_l06.py constraints
create unique index one_open_entry on waitlist (patient_id) where closed_at is null;
CREATE INDEX
```

A **partial unique index** has a `WHERE`: the promise "no two rows with the same `patient_id`" only covers rows where `closed_at is null`. Now four steps:

| Step | Statement | Result | Table afterwards |
| --- | --- | --- | --- |
| 1 | insert patient 1 | accepted | entry 1: open |
| 2 | insert patient 1 again | **refused**: a second open entry | unchanged |
| 3 | close entry 1 (`closed_at` set) | accepted | entry 1: closed |
| 4 | insert patient 1 again | accepted: no open entry exists | entry 1 closed, entry 3 open |

```text
$ python demo_l06.py constraints
insert into waitlist (patient_id) values (1);
INSERT 0 1
insert into waitlist (patient_id) values (1);
ERROR:  duplicate key value violates unique constraint "one_open_entry"
DETAIL:  Key (patient_id)=(1) already exists.
update waitlist set closed_at = timestamptz '2027-03-01 10:00+00' where patient_id = 1;
UPDATE 1
insert into waitlist (patient_id) values (1);
INSERT 0 1
select entry_id, patient_id, closed_at from waitlist order by 1;
 entry_id | patient_id |       closed_at        
----------+------------+------------------------
        1 |          1 | 2027-03-01 10:00:00+00
        3 |          1 | 
```

| entry_id | patient_id | closed_at |
| --- | --- | --- |
| 1 | 1 | 2027-03-01 10:00:00+00 |
| 3 | 1 | NULL |

The second entry has id 3, not 2: the refused insert of step 2 used up the counter value 2 (L04, section 21). The exclusion constraint of L04 is the last member of this family: `UNIQUE` generalised from "no two rows equal" to "no two rows in conflict".

🔬 **Section Challenge — what is accepted?**

**Challenge 1 (Predict):** A table has `a int, b int, unique (a, b), check (a > b)`. Which of these inserts are accepted, in order: (1, NULL), (1, NULL), (NULL, 5), (2, 5), (3, 1)? Which constraint refuses each refused one?

<details><summary>Answer</summary>

(1, NULL): accepted; `a > b` is unknown because b is NULL, so the check passes, and the key has a NULL in it, so it cannot collide. (1, NULL) again: accepted, for the same reasons (NULLs are distinct). (NULL, 5): accepted; `NULL > 5` is unknown. (2, 5): **refused by the check**, since 2 > 5 is false. (3, 1): accepted. A refusal needs a definitely-false check or a definitely-equal key.

</details>

## 6. Two tables that need each other: deferrable constraints

**What we want to prevent.** A site without a head, and a doctor without a home site. But rules 1 and 4 make each table refer to the other: the site needs its head doctor, and the doctor needs the site. **Guess first:** in what order can you insert the first site and its head? (`python demo_l06.py deferred`)

**Try one order: the site first.**

```text
$ python demo_l06.py deferred
insert into site values (1, 'Harbour', 10);
ERROR:  insert or update on table "site" violates foreign key constraint "site_head_works_here"
DETAIL:  Key (head_doctor, site_id)=(10, 1) is not present in table "doctor".
```

The site refers to doctor 10, who does not exist yet.

**The other order: the doctor first.**

```text
$ python demo_l06.py deferred
begin;
insert into staff values (10, 'Dr Okafor', '2015-03-01', 'doctor');
insert into doctor values (10, 'doctor', 'L-1001', 'general', 1);
ERROR:  insert or update on table "doctor" violates foreign key constraint "doctor_home_site_fkey"
DETAIL:  Key (home_site)=(1) is not present in table "site".
```

The doctor refers to site 1, which does not exist yet. **Neither order works.**

**The way out: let a check wait.** A constraint declared `DEFERRABLE` can be told to check **at the end of the transaction** instead of at the end of each statement. The clinic schema declares `site_head_works_here` (the two-column foreign key of L04, section 12: the head must be a doctor *of this site*) as `DEFERRABLE INITIALLY IMMEDIATE`: normally immediate, but a transaction may defer it. Repeat the experiment, this time deferring:

```text
$ python demo_l06.py deferred
begin;
set constraints site_head_works_here deferred;
insert into site values (1, 'Harbour', 10);
insert into staff values (10, 'Dr Okafor', '2015-03-01', 'doctor');
insert into doctor values (10, 'doctor', 'L-1001', 'general', 1);
commit;
COMMIT
```

| Step | Statement | Check of `site_head_works_here` | State |
| --- | --- | --- | --- |
| 1 | `set constraints ... deferred` | – | – |
| 2 | insert site 1 with head 10 | **waits** | site without a doctor (temporarily broken) |
| 3 | insert staff 10 | – | |
| 4 | insert doctor 10 with home site 1 | – | now both exist |
| 5 | `commit` | **checked now: passes** | consistent |

**What if the commit-time check fails?** Insert a site whose head does not exist (99), look at the table inside the transaction, then commit:

```text
$ python demo_l06.py deferred
begin;
set constraints site_head_works_here deferred;
insert into site values (2, 'Hill', 99);
select count(*) as sites_inside_the_transaction from site;
 sites_inside_the_transaction 
------------------------------
                            2
commit;
ERROR:  insert or update on table "site" violates foreign key constraint "site_head_works_here"
DETAIL:  Key (head_doctor, site_id)=(99, 2) is not present in table "doctor".
select count(*) as sites_after from site;
 sites_after 
-------------
           1
```

| Moment | Sites in the table (as seen by this transaction) |
| --- | --- |
| before | 1 (Harbour) |
| inside the transaction, after the insert | 2 (the half-built Hill is visible to its own transaction) |
| after the failed `commit` | 1: the whole transaction was rolled back, Hill never existed |

**The name and the rule.** A **deferrable** constraint is checked at `COMMIT`, and a failed check at commit rolls the whole transaction back. Inside the transaction the database is allowed to be temporarily inconsistent; between transactions it never is.

**What people mix up.** "Deferred" does not mean "switched off". The check always runs; only its moment changes.

## 7. "At least one": a constraint trigger that waits for the commit

**What we want to prevent.** Rule 8 of L04: every site has at least one room. **The bad state:** a site with no room (L04, section 16, gap 1: the Dunes site was accepted with 0 rooms). A foreign key cannot say it, because the site must be inserted before its first room.

**The tool.** The same deferral that solved section 6 solves this, with a **constraint trigger**: an ordinary trigger function (section 12 treats triggers in general) attached to the table as a deferrable constraint, so that it runs at commit time. In two parts. First, a function that raises an error when the site just inserted has no room (`python demo_l06.py mincard`):

```text
$ python demo_l06.py mincard
create function site_needs_room() returns trigger language plpgsql as $$
begin
    if not exists (select 1 from room where site_id = new.site_id) then
        raise exception 'site % has no room', new.site_id using errcode = '23514';
    end if;
    return null;
end $$;
```

`new` is the row just inserted; `not exists (select 1 from room where ...)` asks "is there no room of this site?"; `raise exception` refuses the transaction. Second, the declaration that runs this function after each inserted site, but only at the end of the transaction:

```text
$ python demo_l06.py mincard
create constraint trigger site_has_room after insert on site deferrable initially deferred for each row execute function site_needs_room();
begin;
insert into site values (1, 'Harbour');
insert into room values (1, 1);
commit;
COMMIT
begin;
insert into site values (2, 'Hill');
commit;
ERROR:  site 2 has no room
```

| Transaction | Statements | At `COMMIT` | Result |
| --- | --- | --- | --- |
| first | insert site 1, insert its room 1 | the trigger finds a room | accepted |
| second | insert site 2 only | the trigger finds no room | **refused**: `site 2 has no room`; the transaction is rolled back |

**What happened?** The check ran after both statements of the first transaction, so the order inside it did not matter; in the second there was no room to find.

**The limit.** This trigger runs on **insert of a site**. To protect the rule completely we also need a trigger for deleting the last room, and one for moving a room to another site: the minimum cardinality of L04 costs one trigger per way of breaking it.

**In short:** a deferrable constraint is checked at `COMMIT`, which is what circular references and "at least one" rules need.

## 8. Two programs at once: why "check, then insert" is a race

**The situation.** Back to Monday. The front-desk code does two steps:

1. `select count(*) from booking where doctor = 10 and during overlaps the new time`
2. if the count is 0: insert the booking

Each step is correct. **Guess first:** two receptionists run this in the same second. Can both bookings succeed? (This is the picture of L01, section 10, with a booking instead of a seat.) Two live sessions, A and B, each in its own transaction (`python demo_l06.py race`):

| Step | Session A | Session B | Table `booking_app` |
| --- | --- | --- | --- |
| 1 | begin | begin | empty |
| 2 | counts overlapping rows: **0** | | empty |
| 3 | | counts overlapping rows: **0** | empty |
| 4 | inserts 09:00–09:30 for doctor 10 | | (A's row, not yet committed) |
| 5 | | inserts 09:00–09:30 for doctor 10 | (both rows, neither committed) |
| 6 | commit | | A's row is visible |
| 7 | | commit | **both rows exist** |

```text
$ python demo_l06.py race
A> begin
B> begin
A> select count(*) from booking_app where doctor = 10 and during && tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00')
   0
B> select count(*) from booking_app where doctor = 10 and during && tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00')
   0
A> insert into booking_app (doctor, during) values (10, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))
B> insert into booking_app (doctor, during) values (10, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))
A> commit
B> commit
A> select id, doctor, during from booking_app order by id
   1 | 10 | ["2027-03-01 09:00:00+00","2027-03-01 09:30:00+00")
   2 | 10 | ["2027-03-01 09:00:00+00","2027-03-01 09:30:00+00")
```

| id | doctor | during |
| --- | --- | --- |
| 1 | 10 | 09:00–09:30 |
| 2 | 10 | 09:00–09:30 |

**What happened?** Both checks (steps 2 and 3) ran **before either insert** (steps 4 and 5) was visible to the other session. Both answers were "free", so both inserts went ahead. The code was correct *for one user*; the failure needs two.

```mermaid
sequenceDiagram
    participant A as Session A
    participant T as table booking_app
    participant B as Session B
    A->>T: step 1: count overlapping rows
    T-->>A: 0
    B->>T: step 1: count overlapping rows
    T-->>B: 0
    A->>T: step 2: insert the booking
    B->>T: step 2: insert the booking
    A->>T: commit
    B->>T: commit
    Note over A,B: both checks ran before either insert was visible
```

**How to read this diagram.** Time runs downward. Each session first asks (step 1) and then writes (step 2). Both questions are answered before either insert happens, so both answers say "free". The thing to notice is that the window between the question and the write is where the rule is unprotected; no amount of care in one program removes it, because the other program is somebody else's code.

**Repeat the experiment with the rule in the schema.** The table `booking` has the exclusion constraint of L04, `exclude using gist (doctor with =, during with &&)`:

| Step | Session A | Session B | What happens |
| --- | --- | --- | --- |
| 1 | begin; inserts 09:00–09:30 for doctor 10 | | A's row exists, not yet committed |
| 2 | | inserts the same booking | B **waits**: A's row might still be rolled back |
| 3 | commit | | A's row is permanent |
| 4 | | (its insert returns) | **refused**, SQLSTATE `23P01` |
| 5 | | | one row in the table |

```text
$ python demo_l06.py race
A> begin
A> insert into booking (doctor, during) values (10, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))
B> insert into booking (doctor, during) values (10, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))
   B is waiting for a lock held by A: True
A> commit
B  (its INSERT now returns)
   ERROR: conflicting key value violates exclusion constraint "booking_doctor_during_excl" (SQLSTATE 23P01)
A> select id, doctor, during from booking order by id
   1 | 10 | ["2027-03-01 09:00:00+00","2027-03-01 09:30:00+00")
```

**Why does B wait and not fail at once?** Because A's row might not survive. **Guess first:** what if A had rolled back instead of committing? (`python demo_l06.py race_rollback`)

```text
$ python demo_l06.py race_rollback
A> begin
A> insert into booking (doctor, during) values (11, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))
B> insert into booking (doctor, during) values (11, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))
   B is waiting for a lock held by A: True
A> rollback
B  (its INSERT now returns)
A> select id, doctor, during from booking order by id
   2 | 11 | ["2027-03-01 09:00:00+00","2027-03-01 09:30:00+00")
```

B's insert is **accepted** (its id is 2: A's rolled-back insert had used id 1). The constraint decides correctly in both cases, and your code only has to handle one new error (SQLSTATE `23P01`), by telling the receptionist that the slot is taken.

**The practical rule: write the check in the schema, and let the application handle the refusal.** The application-side check may remain as a friendly early message, but it is never the guard. L11 and L12 explain the locks and snapshots behind the waiting.

**What people mix up.** "A single statement is atomic, so it is safe." See the challenge below.

🔬 **Section Challenge — is the rule safe?**

**Challenge 2 (Explain):** A programmer protects "at most one open waiting-list entry per patient" with `insert into waitlist select ... where not exists (select 1 from waitlist where patient_id = 1 and closed_at is null)`, one statement, no constraint. Is it safe under two concurrent sessions? What single line makes it safe?

<details><summary>Answer</summary>

Not safe in PostgreSQL's default isolation level. Both sessions' `NOT EXISTS` run on a snapshot that does not contain the other's uncommitted row, so both insert (`python demo_l06.py race_waitlist`: the first part ends with two open entries). A single statement does not make the check atomic against other transactions. The line that does is the partial unique index of section 5, `create unique index one_open_entry on waitlist (patient_id) where closed_at is null`: the second insert then waits for the first and fails with SQLSTATE `23505` (the second part of the same run).

</details>

**Part 1 in short**

- A rule kept by the program can be missed by another program; a rule in the schema is checked once, for everybody.
- Each constraint has a corner: `CHECK` passes NULL, `UNIQUE` lets many NULLs in, a foreign key needs a decision about children, circular references and "at least one" need a check at commit.
- "Check, then insert" is a race between two programs; the same rule as a constraint makes the second writer wait and then fail.

---

# Part 2 — Views, triggers, privileges, programs, and changing a live table

## 9. A view: a question with a name

**The situation.** Reception must see patients' names and e-mail addresses, and has no business with birth dates. You could make a copy of the table without that column, but then there are two copies to keep equal (L05, section 1, all over again). Better: give the question a name.

**Do it** (`python demo_l06.py views`):

```sql
create view v_patient_contact as select patient_id, name, email from patient;
```

**What happened?** Nothing was stored. A **view** is a query with a name; every time you select from `v_patient_contact`, the server runs `select patient_id, name, email from patient` for you. The table behind it is the single source of truth, so the view can never be out of date.

**Can reception also write through it?** A simple view can be written to: the server rewrites `update v_patient_contact ...` into an update of the one table underneath. Let us change Ada's address:

```text
$ python demo_l06.py views
update v_patient_contact set email = 'ada@new.example.org' where patient_id = 1;
UPDATE 1
select patient_id, email from patient where patient_id = 1;
 patient_id |        email        
------------+---------------------
          1 | ada@new.example.org
```

| | patient 1's e-mail |
| --- | --- |
| before | ada@example.org |
| after the update **through the view** | ada@new.example.org (in the table `patient`) |

**And a view that joins two tables?** Here the rewriting is ambiguous: which table should `patient = 'X'` change? The server refuses:

```text
$ python demo_l06.py views
create view v_appt_names as select a.appt_id, p.name as patient, a.during from appointment a join patient p using (patient_id);
CREATE VIEW
update v_appt_names set patient = 'X' where appt_id = 1;
ERROR:  cannot update view "v_appt_names"
DETAIL:  Views that do not select from a single table or view are not automatically updatable.
HINT:  To enable updating the view, provide an INSTEAD OF UPDATE trigger or an unconditional ON UPDATE DO INSTEAD rule.
```

The catalog says which views can be written to:

| table_name | is_updatable |
| --- | --- |
| v_appt_names | NO |
| v_patient_contact | YES |

**The rule.** A view that selects from one table (or one updatable view), without grouping, `DISTINCT` or similar, is updatable automatically (the manual lists the exact conditions). Otherwise you write the rewriting yourself, with an `INSTEAD OF` trigger (the error message's hint names it). Views are also the tool for *logical data independence* (L01, section 11): when a table is split, a view with the old name and the old columns keeps old programs working.

## 10. The row that vanishes: WITH CHECK OPTION

**The situation.** A view of adult patients: `born < 2007-01-01`. A receptionist inserts through it a patient born in 2015.

**Guess first:** is the insert refused? (`python demo_l06.py views`)

```text
$ python demo_l06.py views
create view v_adults as select patient_id, name, born from patient where born < date '2007-01-01';
CREATE VIEW
insert into v_adults (name, born) values ('Gus', '2015-06-01');
INSERT 0 1
select count(*) as visible_in_view from v_adults where name = 'Gus';
 visible_in_view 
-----------------
               0
select count(*) as stored_in_table from patient where name = 'Gus';
 stored_in_table 
-----------------
               1
```

| Where we look | Rows named Gus |
| --- | --- |
| through the view `v_adults` | 0 |
| in the table `patient` | 1 |

**What happened?** The row was accepted, stored, and is invisible through the very view that inserted it. The view's `WHERE` is applied when *reading*, not when *writing*.

**The fix.** `WITH CHECK OPTION` makes the view enforce its own `WHERE` on writes. Repeat the experiment on a view with it, and add a second wrong change: an update that would move a row *out* of the view:

```text
$ python demo_l06.py views
create view v_adults_checked as select patient_id, name, born from patient where born < date '2007-01-01' with check option;
CREATE VIEW
insert into v_adults_checked (name, born) values ('Hal', '2015-06-01');
ERROR:  new row violates check option for view "v_adults_checked"
DETAIL:  Failing row contains (7, Hal, 2015-06-01, null).
update v_adults_checked set born = '2020-01-01' where name = 'Ada';
ERROR:  new row violates check option for view "v_adults_checked"
DETAIL:  Failing row contains (1, Ada, 2020-01-01, ada@new.example.org).
```

Both the insert and the update are refused: a row written through the view must still be visible through it.

## 11. A materialised view: a stored answer, and when it is out of date

**The situation.** A report counts patients per birth year. With millions of rows, running the query for every look is expensive. Store the answer.

**Do it** (`python demo_l06.py views`):

```text
$ python demo_l06.py views
create materialized view mv_patients_per_year as select extract(year from born)::int as yr, count(*) as patients from patient group by 1;
SELECT 6
```

A **materialised view** stores the result rows, like a table. Reading is cheap; keeping it right is your job. Look at the year 1962, then add a patient born in 1962, and look again:

| Step | Statement | `mv_patients_per_year`, year 1962 | live count in `patient` |
| --- | --- | --- | --- |
| 1 | (just created) | 1 | 1 |
| 2 | insert Ivy, born 1962 | **1** (stale) | **2** |
| 3 | `refresh materialized view` | 2 | 2 |

```text
$ python demo_l06.py views
insert into patient (name, born) values ('Ivy', '1962-02-02');
INSERT 0 1
select yr, patients from mv_patients_per_year where yr = 1962;
  yr  | patients 
------+----------
 1962 |        1
select count(*) as live_1962 from patient where born between '1962-01-01' and '1962-12-31';
 live_1962 
-----------
         2
refresh materialized view mv_patients_per_year;
REFRESH MATERIALIZED VIEW
select yr, patients from mv_patients_per_year where yr = 1962;
  yr  | patients 
------+----------
 1962 |        2
```

**What happened?** The stored answer says 1 until `REFRESH` runs. A plain refresh **locks** the view against readers while it rebuilds. `REFRESH ... CONCURRENTLY` lets readers continue, but needs a unique index on the view. Without one:

```text
$ python demo_l06.py views
refresh materialized view concurrently mv_patients_per_year;
ERROR:  cannot refresh materialized view "public.mv_patients_per_year" concurrently
HINT:  Create a unique index with no WHERE clause on one or more columns of the materialized view.
create unique index on mv_patients_per_year (yr);
CREATE INDEX
refresh materialized view concurrently mv_patients_per_year;
REFRESH MATERIALIZED VIEW
```

**The question to ask every time:** how old may this answer be, and who triggers the refresh? Nothing refreshes it by itself.

| | Plain view | Materialised view |
| --- | --- | --- |
| Stores | the question | the answer |
| Reading | runs the query | reads stored rows |
| Out of date? | never | from the first change of the base table until the next refresh |

**In short:** a view is a stored question, a materialised view a stored answer, and only the answer can be out of date.

## 12. A trigger: code the database runs for you

**The situation.** The clinic wants an audit trail: whenever a patient's e-mail address changes, record the old and the new one. No constraint can do that (a constraint refuses; it does not write). What we need is a **trigger**: a function that the database calls automatically when rows are inserted, updated or deleted.

**Do it** (`python demo_l06.py triggers`). The trigger fires *after* an update of `email`, once per row, and only `when` the address really changed:

```text
$ python demo_l06.py triggers
create trigger patient_email_audit after update of email on patient for each row when (old.email is distinct from new.email) execute function audit_patient_email();
```

Now three updates, and we watch the audit table:

| Step | Statement | Rows updated | Audit rows added | Why |
| --- | --- | --- | --- | --- |
| 1 | set patient 1's e-mail to `ada@new.example.org` | 1 | **1** | the address changed |
| 2 | set patient 1's *name* to `Ada L.` | 1 | 0 | `AFTER UPDATE OF email`: the e-mail column is not in the statement |
| 3 | `update patient set email = lower(email)` | 5 | 0 | all five were already lower case: `old.email is distinct from new.email` is false for every row |

```text
$ python demo_l06.py triggers
update patient set email = 'ada@new.example.org' where patient_id = 1;
UPDATE 1
update patient set name = 'Ada L.' where patient_id = 1;
UPDATE 1
update patient set email = lower(email);
UPDATE 5
select patient_id, old_email, new_email from patient_audit order by audit_id;
 patient_id |    old_email    |      new_email      
------------+-----------------+---------------------
          1 | ada@example.org | ada@new.example.org
```

| patient_id | old_email | new_email |
| --- | --- | --- |
| 1 | ada@example.org | ada@new.example.org |

Three updates, one audit row. **Put the filter in `WHEN`, not in the function:** then the function is not even called for rows that do not matter.

**The name and the parts.** A trigger has an *event* (insert, update, delete), a *moment* (before or after the row changes), a *scope* (each row, or each statement) and a function. `NEW` is the row after the change, `OLD` the row before.

## 13. Row triggers and statement triggers

**The situation.** An update of three rows. Should the function run three times, or once? Both are useful.

- A **row trigger** (`for each row`) fires once for every affected row.
- A **statement trigger** (`for each statement`) fires once per statement, and can see **all** affected rows at once through a **transition table**: a read-only table of the new (or old) rows of this statement.

**Do it** (`python demo_l06.py triggers`): both kinds on the table `drug`, three rows, one update of all of them.

```text
$ python demo_l06.py triggers
create trigger t_row after update on drug for each row execute function log_row();
create trigger t_stmt after update on drug referencing new table as changed for each statement execute function log_stmt();
update drug set name = name || '!';
UPDATE 3
select kind, count(*) as firings, sum(n) as rows_seen from fire_log group by kind order by kind;
   kind    | firings | rows_seen 
-----------+---------+-----------
 row       |       3 |         3
 statement |       1 |         3
```

| Kind | Times it ran | Rows it saw |
| --- | --- | --- |
| row trigger | 3 | 1 each, 3 in all |
| statement trigger | 1 | **3 at once**, through the transition table `changed` |

**When to use which.** A statement trigger when the work is one set operation (a summary, a bulk audit): one run, however many rows. A row trigger when each row needs its own treatment.

## 14. What a trigger hides

A trigger is code that runs without being called. That is its use and its danger. **Guess first:** a `BEFORE UPDATE` row trigger returns NULL for the aspirin row. After `update drug set name = 'renamed'` on a table of three drugs, how many rows does the server report?

```text
$ python demo_l06.py triggers
create trigger a_keep before update on drug for each row execute function keep_asp();
CREATE TRIGGER
update drug set name = 'renamed';
UPDATE 2
select drug_code, name from drug order by 1;
 drug_code |   name   
-----------+----------
 AMX       | renamed
 ASP       | Aspirin!
 STA       | renamed
```

| drug_code | name before | name after |
| --- | --- | --- |
| AMX | Amoxicillin! | renamed |
| ASP | Aspirin! | **Aspirin!** (unchanged) |
| STA | Statin! | renamed |

`UPDATE 2` on a table of three rows, no error, no warning: a `BEFORE` row trigger that returns NULL silently cancels the change for that row.

**Three more things triggers do quietly.** They fire in the alphabetical order of their names (hence `a_keep` runs first). They can change what is stored (a trigger that lower-cases an e-mail means the stored value is not the inserted one). And they appear in no table definition that a developer reads first.

**The defence is to make them findable** (the demo ends with it):

```text
$ python demo_l06.py triggers
select tgname, tgrelid::regclass as on_table, tgenabled from pg_trigger where not tgisinternal order by tgrelid::regclass::text, tgname;
       tgname        | on_table | tgenabled 
---------------------+----------+-----------
 a_keep              | drug     | O
 t_row               | drug     | O
 t_stmt              | drug     | O
 patient_email_audit | patient  | O
```

A design note should say why each of these exists. **Prefer a constraint when one can say the same thing**: it is declared where the table is declared, shows in `\d`, and cannot silently skip a row.

**In short:** a trigger is useful exactly where no constraint can say the same thing, and it hides its work, so keep it findable.

## 15. Privileges: who may do what (columns)

**The situation.** Reception needs patients' names, may correct e-mail addresses, but must not see birth dates and must not delete patients. PostgreSQL's answer is a **role** with the **least privilege** that gets the job done, and privileges can be given for single columns.

**Do it** (`python demo_l06.py privileges`). Create a role, grant it two things, switch to it, and try five statements:

```text
$ python demo_l06.py privileges
create role desk_demo;
grant select (patient_id, name) on patient to desk_demo;
grant update (email) on patient to desk_demo;
set role desk_demo;
```

| # | Statement as `desk_demo` | Result | Why |
| --- | --- | --- | --- |
| 1 | `select * from patient` | **refused** | `*` names the birth date and e-mail, which the role may not read |
| 2 | `select patient_id, name from patient limit 2` | accepted | exactly the two granted columns |
| 3 | `update patient set email = ... where patient_id = 1` | accepted | update on `email` is granted |
| 4 | `update patient set name = 'Ada X' ...` | **refused** | no update on `name` |
| 5 | `delete from patient where patient_id = 5` | **refused** | no delete privilege at all |

```text
$ python demo_l06.py privileges
select * from patient;
ERROR:  permission denied for table patient
select patient_id, name from patient order by 1 limit 2;
 patient_id | name 
------------+------
          1 | Ada
          2 | Bo
update patient set email = 'ada@new.example.org' where patient_id = 1;
UPDATE 1
update patient set name = 'Ada X' where patient_id = 1;
ERROR:  permission denied for table patient
delete from patient where patient_id = 5;
ERROR:  permission denied for table patient
```

**What happened?** The role may read two columns and change one, and nothing else. The error message says "table", not "column": that is how PostgreSQL reports a missing privilege.

**What column privileges do not do.** They stop accidents on **columns**, not on **rows**: every row of the allowed columns is visible. The next section adds rows.

## 16. Row-level security: which rows

**The situation.** A doctor should see only his own appointments. A column grant cannot say that. A **policy** can: a condition that each row must satisfy for the role to see or change it (`python demo_l06.py privileges`):

```text
$ python demo_l06.py privileges
create role doctor_demo;
grant select on appointment to doctor_demo;
alter table appointment enable row level security;
create policy own_rows on appointment for select to doctor_demo using (doctor_id = current_setting('app.doctor_id')::int);
```

The condition reads a **session setting**, `app.doctor_id`, which the application sets after the doctor logs in. The table holds three appointments: two of doctor 10, one of doctor 11.

| Who | Setting | Rows returned by `select appt_id, doctor_id from appointment` |
| --- | --- | --- |
| the table's owner (the demo's own superuser) | – | all 3 |
| `doctor_demo` | `app.doctor_id = '10'` | appointments 1 and 2 |
| `doctor_demo` | `app.doctor_id = '11'` | appointment 3 |

```text
$ python demo_l06.py privileges
select count(*) as rows_for_the_owner from appointment;
 rows_for_the_owner 
--------------------
                  3
set role doctor_demo;
set app.doctor_id = '10';
select appt_id, doctor_id from appointment order by 1;
 appt_id | doctor_id 
---------+-----------
       1 |        10
       2 |        10
set app.doctor_id = '11';
select appt_id, doctor_id from appointment order by 1;
       3 |        11
```

**Two cautions.** First, the setting `app.doctor_id` is only as trustworthy as the code that sets it: row-level security tells the database *which rows go with which identity*, it does not authenticate anybody. Second, owners and superusers bypass policies unless the table is declared `FORCE ROW LEVEL SECURITY`; **test your policies as the role that will really use them.**

**In short:** grant the smallest set of columns and rows that the job needs, and test as that role.

## 17. SQL injection: the statement that really arrives

**The situation.** The front-desk program finds a patient by name. Whoever wrote it built the statement as **text**, by joining the typed name into a string:

```text
"select patient_id, name from patient where name = '" + name + "'"
```

The same idea can live inside the database, as a function. Here is a deliberately vulnerable one, written for this lecture, next to a table `staff_login` that a patient search has no business reading:

```sql
create function find_patients_unsafe(p_name text) returns table (patient_id int, name text) language plpgsql as $$
begin
    return query execute 'select patient_id, name from patient where name = ''' || p_name || '''';
end $$;
```

**Do it: type three things into the search box.** The question is always the same: *which text arrives at the server?* (`python demo_l06.py injection_text`)

| Typed | The statement that arrives at the server |
| --- | --- |
| `Ada` | `select patient_id, name from patient where name = 'Ada'` |
| `' or '1'='1` | `select patient_id, name from patient where name = '' or '1'='1'` |
| `x' union select staff_id, pass_hash from staff_login --` | `select patient_id, name from patient where name = 'x' union select staff_id, pass_hash from staff_login --'` |

**Read the second row.** The typed quote closed the string early. What follows it, `or '1'='1`, is not a name any more: it is SQL, and the last quote of the original statement closes the new text. The condition `name = '' or '1'='1'` is true for every row. The server does not know which part the programmer wrote and which part the user typed; it only sees one string.

**Read the third row.** The first quote closes the string, `union select ...` appends a second query that reads the password table, and `--` turns the rest of the line (the original closing quote) into a comment.

**What the results are** (`python demo_l06.py injection`):

```text
$ python demo_l06.py injection
select * from find_patients_unsafe('Ada');
 patient_id | name 
------------+------
          1 | Ada
select * from find_patients_unsafe($$' or '1'='1$$);
 patient_id | name 
------------+------
          1 | Ada
          2 | Bo
          3 | Cy
          4 | Di
          5 | Ed
select * from find_patients_unsafe($$x' union select staff_id, pass_hash from staff_login --$$);
 patient_id |     name      
------------+---------------
         30 | h$77be-secret
         10 | h$9f2a-secret
```

| Typed | Rows returned |
| --- | --- |
| `Ada` | 1: Ada |
| `' or '1'='1` | all 5 patients |
| `x' union select ...` | no patient at all: the two password hashes, shown as if they were patients |

**The name.** This is **SQL injection**: input that was meant to be data became part of the SQL. The cause is not a missing check for quotes. The cause is that **data and statement travelled in one string**.

**It can be worse than reading.** If the interface accepts several statements in one request (the *simple* protocol of PostgreSQL does), the typed text can contain a second statement. The script builds the statement as the application would, with the input `x'; delete from patient; --`, and sends it:

```text
$ python demo_l06.py injection
the application builds:  select patient_id, name from patient where name = 'x'; delete from patient; --'
patients before: 5
patients after:  0
```

Two statements arrived: a harmless select, and `delete from patient`. Five patients before, none after.

## 18. Parameters: the value travels separately from the statement

**The idea in words.** In the unsafe version the server reads the statement **after** the user's text has been inserted into it. Turn that round: let the server read the statement first, with a **placeholder** where the value goes, and attach the value afterwards. Then the value cannot become SQL, because the SQL has already been read.

```mermaid
flowchart LR
    subgraph T["Statement built as text"]
        T1["input text"] --> T2["joined into the SQL string"] --> T3["parse: input can change the meaning"] --> T4["execute"]
    end
    subgraph P["Parameterised statement"]
        P1["SQL with $1 placeholder"] --> P2["parse once: the structure is fixed"] --> P3["bind: the value is attached as data"] --> P4["execute"]
    end
```

**How to read this diagram.** The top path mixes the user's text into the statement before the parser sees it, so the text can add keywords. The bottom path parses first, so the shape of the statement is fixed before any user input exists; the value is attached afterwards and cannot be anything but a value. The thing to notice is that the difference is the order of two steps, not any cleverness in escaping.

**The same three inputs, through a parameter** (`python demo_l06.py injection_text`):

| Typed | The statement | The value bound to `$1` |
| --- | --- | --- |
| `Ada` | `select patient_id, name from patient where name = $1` | `Ada` |
| `' or '1'='1` | `select patient_id, name from patient where name = $1` | `' or '1'='1` |
| `x' union select ... --` | `select patient_id, name from patient where name = $1` | `x' union select staff_id, pass_hash from staff_login --` |

The statement is **the same text every time**. What the second row means to the server: "find the patient whose name is exactly the 12 characters `' or '1'='1`", and there is none:

```text
$ python demo_l06.py injection_text
select count(*) as ada_only from patient where name = 'Ada';
 ada_only 
----------
        1
select count(*) as or_1_equals_1 from patient where name = '' or '1'='1';
 or_1_equals_1 
---------------
             5
select count(*) as parameter_with_the_same_text from patient where name = $$' or '1'='1$$;
 parameter_with_the_same_text 
------------------------------
                            0
```

(The first two counts are the two statements of the table of section 17; the third compares the whole typed text with the `name` column, as a strange name.) The safe function does the same inside the database, with `execute ... using p_name`:

```text
$ python demo_l06.py injection
select * from find_patients_safe($$' or '1'='1$$);
 patient_id | name 
(0 rows)
select * from find_patients_safe($$x' union select staff_id, pass_hash from staff_login --$$);
(0 rows)
select * from find_patients_safe('Ada');
          1 | Ada
```

The two attack strings return no rows, the honest name still works. The same holds for a prepared statement in a session (the demo reloads the five patients first) and for the attack with the `delete`:

| Step | Session S | Result |
| --- | --- | --- |
| 1 | `select count(*) from patient` | 5 |
| 2 | `prepare find(text) as select patient_id, name from patient where name = $1` | the statement is parsed now, with a hole |
| 3 | `execute find('x''; delete from patient; --')` | 0 rows: nobody has that name |
| 4 | `select count(*) from patient` | **5**: nothing was deleted |

```text
$ python demo_l06.py injection
S> select count(*) from patient
   5
S> prepare find(text) as select patient_id, name from patient where name = $1
S> execute find('x''; delete from patient; --')
   (0 rows)
S> select count(*) from patient
   5
```

**What people mix up.** Parameters are not "escaping done for you". Escaping tries to make a string safe inside the statement; parameters keep it out of the statement.

## 19. What a parameter cannot be

A placeholder stands for a **value**. It cannot stand for a table or column name, because the parser needs the names to build the plan before any value is bound:

```text
$ python demo_l06.py injection
S> prepare bad(text) as select count(*) from $1
   ERROR: syntax error at or near "$1" (SQLSTATE 42601)
```

**So what do you do when the table must be chosen** (a report tool, say)? The identifier has to go into the text, and then it must be quoted **as an identifier**: `format('%I', name)` does that. The attack text becomes one (nonexistent) table name:

```text
$ python demo_l06.py injection
select rows_of('patient; delete from patient');
ERROR:  relation "patient; delete from patient" does not exist
```

Or check the name against a fixed list of allowed tables before using it.

**The rules for application code:**

| What you send | How |
| --- | --- |
| a **value** | always as a parameter, never joined into the text |
| a table or column **name** | only through `%I`, or from an allow-list |
| everything | with the least privilege that the job needs (section 15), because then even a successful injection is limited to what the role may do |

**In short:** parse first, bind later: a value can never change the shape of the statement, and an identifier is not a value.

## 20. Changing a live table: which commands rewrite it?

**The situation.** The clinic is open from 7:00 to 20:00 and the table `patient` is read all day. A change to its structure runs while the readers are connected. Two questions decide whether it is safe, and we take them in turn: **does the command write a new copy of the whole table** (a long job, however fast the disk), and **which lock does it take, and who waits for it** (section 21).

**How to see a rewrite.** A table lives in a file; the number of the file is `pg_relation_filenode`. A command that rewrites the table writes a **new file**, and the number changes. The demo makes a table of 100,000 rows, runs each command, and compares the file number before and after (`python demo_l06.py alter`):

```text
$ python demo_l06.py alter
command                                              table rewritten?
add column z int                                     no
add column c1 int default 7                          no
add column created_at timestamptz default now()      no
add column c2 float default random()                 yes (new file)
alter column id type bigint                          yes (new file)
alter column amount type numeric(12,2)               no
alter column amount type numeric(12,3)               yes (new file)
alter column code type varchar(40)                   no
alter column code type varchar(10)                   yes (new file)
alter column z set not null (after filling z)        no
add check (id > 0)                                   no
add check (id < 10000000) not valid                  no
validate constraint small_id                         no
add column g generated always as (id * 2) stored     yes (new file)
drop column pad                                      no
create index on big (code)                           no
```

**Read it in groups.**

| Group | Rewrites? | Why |
| --- | --- | --- |
| Add a column with **no default** or a **constant** default (`7`, `now()`) | no | a constant default is stored once in the catalog and applied when old rows are read (`now()` counts: it is the same value for the whole statement) |
| Add a column whose default must be **computed per row** (`random()`, a generated column) | **yes** | every row needs its own stored value |
| Change a type so that the **stored bytes change** (`int` to `bigint`, `numeric(12,2)` to `(12,3)`, `varchar(40)` to `varchar(10)`) | **yes** | every row must be written again |
| Change a type to a **looser limit** (`numeric(10,2)` to `(12,2)`, `varchar(20)` to `(40)`) | no | the stored bytes stay valid |
| Add a constraint (`set not null`, `add check`) | no | but it must **scan** the table to verify every row, holding a strong lock while it scans |
| `add check ... not valid`, then `validate constraint` later | no | `NOT VALID` skips the scan for old rows; `VALIDATE` scans under a weaker lock |
| Drop a column | no | instant, and frees nothing: the bytes stay in the rows until they are rewritten |

**Do not confuse a rewrite with an `UPDATE`.** An ordinary `UPDATE` keeps the file, but writes a second version of every row inside it:

```text
$ python demo_l06.py alter
pages before: 1344, pages after: 2479
same file as before the update: True
```

## 21. The lock queue: one idle reader and one ALTER stop everybody

**The situation.** Most `ALTER TABLE` commands need an `ACCESS EXCLUSIVE` lock, which conflicts with **everything**, even a plain `SELECT`. **Guess first:** session A has read the table inside an open transaction and does nothing else. Session B issues `ALTER TABLE ... ADD COLUMN`, which needs a millisecond of real work. Then session C runs a plain `SELECT`. Which of the three waits? (`python demo_l06.py locks`)

| Step | Session A | Session B | Session C | Who waits |
| --- | --- | --- | --- | --- |
| 1 | `begin; select count(*) from big` (holds an `ACCESS SHARE` lock until it ends) | | | nobody |
| 2 | | `alter table big add column z int` | | **B** waits for A |
| 3 | | | `select count(*) from big` | **C** waits too, **behind B** |
| 4 | `commit` | the ALTER runs | | |
| 5 | | | the SELECT runs | |

```text
$ python demo_l06.py locks
A> begin
A> select count(*) from big
   1000
B> alter table big add column z int
   B waits for a lock: True
C> select count(*) from big
   C (a plain SELECT) waits for a lock: True
A> select l.mode, l.granted, x.application_name as session from pg_locks l join pg_stat_activity x using (pid) where l.relation = 'big'::regclass and l.locktype = 'relation' order by l.granted desc, x.application_name
   AccessShareLock | t | A
   AccessExclusiveLock | f | B
   AccessShareLock | f | C
```

| Session | Lock | Granted? |
| --- | --- | --- |
| A | AccessShareLock | yes |
| B | AccessExclusiveLock | **no**, waiting |
| C | AccessShareLock | **no**, waiting |

**What happened?** B waits for A's open transaction to end. C asks for a lock that does *not* conflict with A's, and still waits, because lock requests are served **in order**, and B, first in line, blocks every later request. One idle transaction plus one `ALTER` stops all readers of the table.

```mermaid
sequenceDiagram
    participant A as A: open reader
    participant B as B: ALTER TABLE
    participant C as C: later SELECT
    A->>A: holds ACCESS SHARE until commit
    B->>A: wants ACCESS EXCLUSIVE: waits
    C->>B: wants ACCESS SHARE: waits behind B
    A->>A: commit
    B->>B: ALTER runs, commits
    C->>C: SELECT runs
```

**How to read this diagram.** Lanes are sessions; time runs downward. A gets its lock first. B asks for a lock that conflicts with A's, so B waits. C asks for a lock that does *not* conflict with A, yet waits, because B is first in line. The thing to notice is that C's delay is caused by A, which has done nothing wrong: it merely stayed in a transaction.

**The remedy: give up instead of queueing.** Set a `lock_timeout` for the `ALTER`, so that it stops waiting and the line moves on; retry later:

```text
$ python demo_l06.py locks
B> set lock_timeout = '300ms'
B> alter table big add column z2 int
   ERROR: canceling statement due to lock timeout (SQLSTATE 55P03)
C> select count(*) from big
   1000
```

B stops after 300 ms, and C is served at once.

**Indexes have the same issue in a milder form.** `CREATE INDEX` takes a `SHARE` lock, which lets readers in and makes writers wait; `CREATE INDEX CONCURRENTLY` takes the weaker `SHARE UPDATE EXCLUSIVE`, which does not conflict with writes. The demo shows the first (an `INSERT` waits behind the ordinary build) and the weaker lock (an `INSERT` does not wait while it is held):

```text
$ python demo_l06.py locks
A> create index big_v on big (v)
A> select mode from pg_locks where relation = 'big'::regclass and pid = pg_backend_pid()
   ShareLock
B> insert into big values (5000, 1)
   an INSERT waits while the index build runs: True
A> lock table big in share update exclusive mode
B> insert into big values (5001, 1)
   an INSERT waits while a SHARE UPDATE EXCLUSIVE lock is held: False
```

## 22. Expand and contract: a change that needs no downtime

**The situation.** Some changes cannot be made safe in one command. Renaming `patient.email` to `contact_email` breaks every program that still uses the old name, at the moment of the rename. The method that works takes four steps, and each one is safe, short and can be undone:

1. **Expand.** Add the new structure next to the old one.
2. **Migrate.** Move the data, and the programs, in small steps.
3. **Both work.** Old and new programs run side by side.
4. **Contract.** When nobody uses the old structure, remove it.

**Do it on 2,503 patients** (`python demo_l06.py expand`).

**Step 1, expand.** The new column is added (instant: no default), and a trigger keeps the two columns equal for every new write, whichever column a program writes:

```text
$ python demo_l06.py expand
alter table patient add column contact_email text;
create trigger sync_email before insert or update on patient for each row execute function sync_email();
select count(*) as rows_to_copy from patient where contact_email is distinct from email;
 rows_to_copy 
--------------
         2503
```

**Step 2, migrate.** Copy the old rows in batches of 1,000, each its own short transaction, so that no lock is held long:

```text
$ python demo_l06.py expand
update patient set contact_email = email where patient_id in (select patient_id from patient where contact_email is distinct from email order by patient_id limit 1000);
UPDATE 1000
UPDATE 1000
UPDATE 503
select count(*) as rows_still_to_copy from patient where contact_email is distinct from email;
 rows_still_to_copy 
--------------------
                  0
```

| Batch | Rows copied | Rows still to copy |
| --- | --- | --- |
| 1 | 1000 | 1503 |
| 2 | 1000 | 503 |
| 3 | 503 | 0 |

**Step 3, both work.** An old program writes `email`; a new one writes `contact_email`; the trigger makes both columns follow:

```text
$ python demo_l06.py expand
update patient set email = 'old-code@example.org' where patient_id = 1;
update patient set contact_email = 'new-code@example.org' where patient_id = 2;
 patient_id |        email         |    contact_email     
------------+----------------------+----------------------
          1 | old-code@example.org | old-code@example.org
          2 | new-code@example.org | new-code@example.org
```

**Step 4, contract**, after every program uses the new name: drop the trigger and the old column.

```text
$ python demo_l06.py expand
drop trigger sync_email on patient;
alter table patient drop column email;
```

Three small steps replace one risky command, and at every moment a rollback is possible.

**In short:** check whether a command rewrites the table and which lock it takes; use `lock_timeout`, and split risky changes into expand, migrate, contract.

🔬 **Section Challenge — will it rewrite, will it block?**

**Challenge 3 (Choose):** On a table of 500 million rows in constant use, rank by risk: (a) `add column notes text`; (b) `add column created_at timestamptz default now()`; (c) `alter column amount type numeric(12,3)` from `numeric(10,2)`; (d) `add check (qty >= 0)`. Name a safer way for the risky ones.

<details><summary>Answer</summary>

The table of section 20 answers (a) and (b): both are instant, because a default that is not computed per row is evaluated once and stored in the catalog (`now()` is stable within a statement, so it counts). (c) changes the scale, which changes the stored bytes: a full rewrite under an `ACCESS EXCLUSIVE` lock (changing only the precision, 10 to 12 with scale 2, would not rewrite). The safe way is expand and contract: a new column, a batched copy, a switch. (d) scans all rows under a strong lock; the safe way is `add check (...) not valid`, which is instant, followed by `validate constraint`, which scans under a weaker lock that lets reads and writes continue. Rank: (c), then (d), then (a) and (b). Pair every one of them with `lock_timeout`.

</details>

## 23. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Two bookings for one slot after a busy hour | Rule checked by the application ("check, then insert") | A query for overlapping pairs; the race demo | An exclusion or unique constraint; handle SQLSTATE `23P01` and `23505` in code |
| A column accepts NULL although a CHECK is there | `CHECK` accepts unknown | `select ... where x is null` | Add `NOT NULL` |
| An update reports fewer rows than expected, with no error | A `BEFORE` trigger returned NULL for some rows | `select tgname from pg_trigger where not tgisinternal` | Remove the silent skip, or raise an error |
| Reports show last night's numbers | Materialised view not refreshed | the last refresh is not recorded anywhere: add a log | Schedule `REFRESH`; add a unique index for `CONCURRENTLY` |
| A row inserted through a view cannot be found through it | View with a `WHERE` and no check option | compare the count in the view and in the table | `WITH CHECK OPTION` |
| A search box returns every row, or the password table | Statement built by string concatenation | Grep the code for `+ name +`, `f"...{name}..."` | Parameters for values; `%I` or an allow-list for identifiers |
| The whole site freezes for minutes during a deploy | `ALTER TABLE` waits behind an open transaction and everyone queues behind it | `pg_locks` with `granted = false` | `lock_timeout` and retry; expand and contract |
| An `ALTER ... TYPE` runs for an hour | The command rewrote the table | Compare `pg_relation_filenode` before and after on a copy | New column, batched copy, switch |

## 24. The lecture on one page

- **Where rules live.** In the schema: it is checked once, for every program, and it holds when two programs run at once. A "check, then insert" in the program is a race (the same booking twice); the same rule as a constraint makes the second writer wait and then fail.
- **Corners of constraints.** `CHECK` passes NULL; `UNIQUE` lets many NULLs in; foreign key actions decide the children's fate (cascade, set null, refuse); a partial unique index covers some rows only; deferrable constraints wait for `COMMIT`, which circular references and "at least one" need.
- **Views and triggers.** A view is a stored question (writable if it has one table; `WITH CHECK OPTION` stops rows leaving it); a materialised view is a stored answer that goes stale. A trigger fills the gaps where no constraint can, and hides its work, so make it findable.
- **Privileges.** Least privilege: column grants for what a role may read or change, row-level security for which rows; test as that role.
- **Programs.** Injection is data becoming SQL because both travel in one string. A parameter is parsed before the value exists, so it stays a value; it cannot be a name.
- **Live changes.** Some `ALTER TABLE` commands rewrite the table; most take an `ACCESS EXCLUSIVE` lock that queues every reader behind it. Use `lock_timeout`, and expand and contract.

**Can you explain it?** Close the page and tell somebody, or the wall: why can two receptionists both book the same doctor, and why can they not once the rule is an exclusion constraint? What does `CHECK (x > 0)` do with NULL? What exactly does the server receive when somebody types `' or '1'='1` into a search box built by concatenation, and what does it receive with a parameter? Why does one idle transaction plus one `ALTER` freeze a table? If you get stuck on one, go back to that section. If not, do [Lab 3](../labs/LAB3_Design_And_Normalisation.md).

**Next:** L07 opens the second half of the course: how rows lie on pages and how the buffer manager keeps pages in memory, the layer on which every page count of L05's denormalisation measurement was made.

## Common misconceptions

A `CHECK` predicate that yields unknown does not reject a row. Add `NOT NULL` when missing data itself violates the requirement.

## Key terms

A deferred constraint checks at transaction end. A view names a query. A grant gives a role permission on an object.

## Self-test

Predict the result before opening the answers.

1. Does `CHECK (qty > 0)` reject NULL?
2. How can two sessions both pass a check that a key is unused?
3. Why would you defer checking a foreign key?
4. How can a reader see a summary without base-table access?
5. Why pass application values separately from a SQL statement?
6. What should you measure during a live schema change?

<details><summary>Worked answers</summary>

1. No. Add `NOT NULL` to require a value.
2. Both can read before either inserts. A uniqueness constraint arbitrates the writes.
3. Two changes can temporarily violate it inside a transaction while the committed state is valid.
4. Grant the reader access to a view that exposes just the summary and check the reader's effective privileges.
5. The query grammar and supplied values have different roles. Bind each value through the driver interface.
6. Check lock waits, whether the command rewrites stored data, and whether older clients can still read and write.

</details>

## Reading

- DSC Ch 4 *Intermediate SQL*; Ch 9 *Application Development*.
- PG Ch 5 *Data Definition* (constraints, privileges, row security); the manual's chapters on triggers and on explicit locking.
- Practice material in this repository: [dynamic queries with parameters and an allow-list](../../../../08_SQL/33_SQL_Security_Injection.md#24-dynamic-queries-safe-patterns) (the pattern of section 19) and [which schema operations are safe on a large table](../../../../08_SQL/50_Schema_Design_From_Requirements.md#81-which-operations-are-safe) (compare with the measured table of section 20; the chapter's "usually a full rewrite" for type changes has the exceptions that table shows).
