> **Navigation**: [← B3-DB syllabus](../README.md) · Week 4 · Previous: [L03](L03_Subqueries_Recursion_And_Window_Functions.md) · Next: [L05](L05_Functional_Dependencies_And_Normal_Forms.md) · Lab: [Lab 3](../labs/LAB3_Design_And_Normalisation.md) · Exercises: [Sheet 2](../exercises/SHEET2_Design_And_Normalisation.md)

# L04 — From Requirements to Tables: the Entity-Relationship Model

| | |
| --- | --- |
| **Why this matters** | Turn an ambiguous booking brief into tables and identify what the schema can enforce. |
| **What you can do afterwards** | (1) read a written requirement one sentence at a time and pull out the things, their facts, their connections and the (min, max) numbers on each end of a connection; (2) draw the entity-relationship (ER) diagram, with a weak entity, a three-way relationship and a generalisation; (3) show with real rows why one three-way relationship cannot be replaced by three two-way ones; (4) translate the diagram to tables, rule by rule, and say which rows each rule produces and which wrong rows the server refuses; (5) list what primary and foreign keys cannot enforce, and name the tool of L06 that takes over; (6) compare the three ways to store a hierarchy by the wrong rows each one lets in; (7) choose between surrogate and natural keys, and forbid overlapping bookings with an exclusion constraint. |
| **You need** | [L01](L01_Relational_Model_And_Algebra.md) (tables, primary key, foreign key, NULL), [L02](L02_SQL_Queries_Joins_Grouping_And_NULL.md) (joins) |
| **Reading** | DSC Ch 6 *Database Design Using The E-R Model*; Watt Ch 8 *The Entity Relationship Data Model*, Ch 10 *ER Modelling* |
| **Time and route** | Two sittings of about 90 minutes: Part 1 is sections 1–9, Part 2 is sections 10–21, followed by a practice table and the summary. Sections 1–9 model the brief. Sections 10–16 build and test the schema. Sections 17–21 compare modelling choices. Try Lab 3. |
| **Verified on** | PostgreSQL 17.4, Python 3.13, with the extension `btree_gist` that ships with PostgreSQL. Every table and output below is printed by [`../labs/lab3/demo_l04.py`](../labs/lab3/demo_l04.py); run `python demo_l04.py <command>` from `labs/lab3/`, with the command named next to each result. The schema built in this lecture is [`../labs/lab3/clinic_schema.sql`](../labs/lab3/clinic_schema.sql). |

## Before you start

[L01](L01_Relational_Model_And_Algebra.md) introduces keys and foreign keys. Review how the columns of a composite key identify an instance together.

## The big picture

**The whole lecture in five sentences.** A manager gives you a page of text, and the first job is to turn it into a picture that you and the manager can both check: things, their facts, and the connections between things with "how many" written on each end. The second job is to turn the picture into tables by fixed rules, so that each wrong state the manager fears becomes a row the server refuses. The third job is to find the rules that keys cannot carry (a minimum of one, a maximum of eight, "exactly one kind of staff"), because those are the ones that fail in production. The fourth is to choose keys that survive change, and the fifth is to say "no two bookings overlap" in a way the server can enforce.

```mermaid
flowchart LR
    A["Clinic requirements"] --> B["Entities and relationships"]
    B --> C["Keys and foreign keys"]
    C --> D["Test accepted states"]
```

**How to read this diagram.** Read the brief to find facts and cardinalities. Map them to SQL, then try a state that the brief forbids.

---

# Part 1 — From the requirement to the picture

## 1. The page the clinic manager gives you

You start a job, and the manager of a small clinic hands you one page and says: "Build the database for this." You could open an editor and type `CREATE TABLE`. You would have a first version in an hour, and you would still be fixing it a year later, because the page says things that no table can say unless you think first. This lecture is the thinking that comes before the typing.

Here is the page. Every rule has a number so that we can point at it. We call the clinic the *Harbour Clinic*, and we carry it through L04, L05 and L06.

1. The clinic has **sites**. A site has a name and exactly one **head**, a doctor who works at that site.
2. A site has **rooms**, numbered 1, 2, 3 within the site. Two sites may both have a room 1. A room has a number of seats.
3. **Staff** have a staff number, a name and a hire date. Every staff member is a doctor, a nurse, or administrative staff.
4. A **doctor** has a licence number (no two doctors share one), a specialty, and exactly one home site. A **nurse** has a grade from 1 to 5.
5. **Patients** have a patient number, a name, a birth date and, optionally, an e-mail address. No two patients share an e-mail address.
6. An **appointment** is one patient meeting one doctor in one room of the doctor's home site for a stretch of time. Nobody may be in two appointments at the same time: not the doctor, not the room, not the patient.
7. A doctor can **prescribe** a drug to a patient. The same doctor may prescribe the same drug to the same patient again on another date.
8. Every site has at least one room.
9. A doctor has at most 8 appointments per day.

We will not read this page as a whole. We read it **one sentence at a time**, and after each sentence we add one piece to a picture. The picture is the **entity-relationship model**, and its idea fits in one line: find the things the clinic keeps facts about, the facts, and the connections between things, and for every connection say how many of each side it allows.

**In short:** the ER model is a picture of the requirement that the manager can check; tables come after the picture.

## 2. First sentence: what does the clinic keep facts about?

Take rule 5 alone: *"Patients have a patient number, a name, a birth date and, optionally, an e-mail address."*

**The situation.** You want to know what to write down for patients. Let us write the real data first, as the reception desk would have it (`python demo_l04.py rows` prints this and the other tables of this lecture):

| patient_id | name | born | email |
| --- | --- | --- | --- |
| 1 | Ada | 1980-04-02 | ada@example.org |
| 2 | Bo | 1975-11-30 | NULL |
| 3 | Cy | 1999-07-21 | cy@example.org |
| 4 | Di | 1990-01-09 | NULL |
| 5 | Ed | 1962-12-25 | ed@example.org |

**Do it, step by step.**

1. Each row is about **one patient**: Ada is one, Bo is another. Two patients are never the same row.
2. Each column is **one fact** that we keep about every patient: a number, a name, a birth date, an e-mail address.
3. One column tells the patients apart for certain: `patient_id`. Two patients may share a name (two Adas exist) but not a number.

**What happened?** We found a kind of thing the clinic keeps facts about, and three kinds of words belong to it:

| Word | Meaning | Here |
| --- | --- | --- |
| **entity** | one thing that can be told from every other thing | Ada |
| **entity set** | all things of one kind | all patients |
| **attribute** | one fact kept about each entity | `name`, `born`, `email` |
| **key** | the attribute (or attributes) whose value is different for every entity | `patient_id` |

Bo and Di have NULL in `email` because rule 5 says "optionally": the fact may be unknown or not exist. In the picture we mark that attribute as optional.

**What people mix up.** "Entity" is not "table". An entity set is an idea in the picture; a table is what we build from it later. Most entity sets do become one table each, but not all (a many-to-many connection becomes a table without being an entity set, as section 13 shows).

## 3. How do you tell an entity from an attribute?

A noun in the requirement is either a **thing with facts of its own** or **one fact about another thing**. A test: *does the clinic want to say more about it than its name?*

| Noun in the page | Facts the page keeps about it | So it is |
| --- | --- | --- |
| patient | number, name, birth date, e-mail | an entity set |
| e-mail address | none: it is a fact about a patient | an attribute of patient |
| site | name, head, rooms | an entity set |
| head (rule 1) | "a doctor who works at that site": a doctor already has facts | not new: a **connection** from site to doctor |
| specialty | none; it is a fact about a doctor | an attribute of doctor |
| room | number, seats | an entity set (it can be booked, so we must refer to it) |

The row about the head is the one beginners get wrong. They add a column `head_name` to the site and type the doctor's name there. Then the doctor's name exists twice (here and in the staff list), and L05 will show what that costs. If the thing already exists in the picture, you draw a line to it instead of copying its name.

**In short:** a noun with facts of its own is an entity set; a fact about something is an attribute; a noun that is already an entity is a line.

## 4. Second sentence: connecting two things

Take rule 6: *"An appointment is one patient meeting one doctor in one room ... for a stretch of time."*

**The situation.** Ada comes to see Dr Okafor on 1 March at 09:00. Neither Ada nor the doctor changes; what is new is that they meet. The clinic must remember that meeting. Here are three meetings (`python demo_l04.py rows`):

| appt_id | patient_id | doctor_id | site_id | room_no | during |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 10 | 1 | 1 | ["2027-03-01 09:00:00+00","2027-03-01 09:30:00+00") |
| 2 | 2 | 10 | 1 | 1 | ["2027-03-01 09:30:00+00","2027-03-01 10:00:00+00") |
| 3 | 3 | 11 | 1 | 2 | ["2027-03-01 09:00:00+00","2027-03-01 09:30:00+00") |

**What happened?** Every row connects three things that exist already: a patient, a doctor and a room, and it adds one fact of its own: the time. A connection between things is a **relationship**; all connections of one kind are a **relationship set**. A relationship can carry attributes (here the time), and these belong to the *meeting*, not to the patient or the doctor: Ada has no "time", and neither has Dr Okafor.

Because an appointment has its own number, can be cancelled and is something people refer to, we draw it as a box of its own in the picture, and give it one line to each thing it connects. (Rule 7, a doctor prescribing a drug to a patient, also connects things and carries a date and a quantity, but it has no number of its own; section 8 treats it.)

**The comparison from life.** A relationship is a verb between nouns: "Ada *sees* Dr Okafor". Where the verb carries details (when, how much) the details are attributes of the verb. It stops fitting when the verb has so many details and so much life of its own that it becomes a noun, an appointment, which is how we drew it.

## 5. Third sentence: how many on each end?

Take rules 1, 2 and 8 together: *"A site has rooms ... Every site has at least one room."*

**The situation.** "A site has rooms" does not tell the programmer how many. Can a site have zero rooms? A thousand? Can a room belong to two sites? Let us look at real data (`python demo_l04.py rows`):

| site_id | name | head_doctor |
| --- | --- | --- |
| 1 | Harbour | 10 |
| 2 | Hill | 12 |

| site_id | room_no | seats |
| --- | --- | --- |
| 1 | 1 | 2 |
| 1 | 2 | 1 |
| 2 | 1 | 1 |

**Do it: ask the question twice, once from each end.**

1. *From the site's end:* how many rooms does Harbour have? 2. Hill? 1. By rule 8, never 0. By the page, no upper limit. So: at least 1, at most many.
2. *From the room's end:* how many sites does room (1, 2) belong to? 1. Could it belong to two? No: a room is a room of one site. So: exactly 1.

We write the answer as a pair **(min, max)** next to each end of the line:

| End of the line | (min, max) | Why |
| --- | --- | --- |
| Site, in "has rooms" | (1, N) | rule 8 gives the 1; nothing limits the N |
| Room, in "has rooms" | (1, 1) | rule 2: a room is a room of one site |
| Doctor, in "is head of" | (0, 1) | most doctors head nothing; nobody heads two sites, because each site has *its own* head |
| Site, in "is head of" | (1, 1) | rule 1: exactly one head |
| Doctor, in "works at" | (1, 1) | rule 4: exactly one home site |
| Patient, in "has appointments" | (0, N) | a new patient has had none |
| Appointment, in "has a patient" | (1, 1) | rule 6: one patient |
| Staff, in "is a doctor" | (0, 1) | rule 3: a staff member is a doctor or not |

**What happened?** The minimum says **"must exist"** (0 means optional, 1 means mandatory); the maximum says **"at most how many"** (1 or many). Together they are what the server should enforce.

**What people mix up.** Reading the line from one end only. "A site has rooms" is one end; the other end, "a room has one site", is where the tables come from (section 11). Most first drafts have one end right and the other end never asked.

Two rows of the table are warnings. Rule 9 ("at most 8 appointments per day") is a maximum that is neither 1 nor N, and rule 8 is a minimum of 1 on the "many" side. Both are common in requirements and both are awkward for tables; section 16 measures how awkward.

## 6. The first picture

Now we have a thing (patient), a connection (appointment), and numbers on the ends. Here are all three sentences and the other rules as one picture, in the crow's-foot notation that most tools use:

```mermaid
erDiagram
    SITE ||--|{ ROOM : "has rooms"
    SITE ||--|{ DOCTOR : "employs"
    SITE |o--|| DOCTOR : "is headed by"
    STAFF ||--o| DOCTOR : "may be a"
    STAFF ||--o| NURSE : "may be a"
    PATIENT ||--o{ APPOINTMENT : "books"
    DOCTOR ||--o{ APPOINTMENT : "sees"
    ROOM ||--o{ APPOINTMENT : "hosts"
    DOCTOR ||--o{ PRESCRIPTION : "writes"
    PATIENT ||--o{ PRESCRIPTION : "receives"
    DRUG ||--o{ PRESCRIPTION : "is prescribed in"
    PATIENT {
        int patient_id PK
        string name
        date born
        string email "optional, unique"
    }
    ROOM {
        int site_id PK, FK
        int room_no PK
        int seats
    }
    PRESCRIPTION {
        date issued
        int qty
    }
```

**How to read this diagram.** Each box is an entity set; each line is a relationship set, labelled with the verb of the requirement. The symbols at the end of a line say how many of *that* end take part for each thing at the other end: `||` is exactly one, `|{` is one or more, `o{` is zero or more, and `o|` or `|o` is zero or one. So `PATIENT ||--o{ APPOINTMENT` reads: each appointment has exactly one patient, and a patient has zero or more appointments. `SITE |o--|| DOCTOR` reads: each site has exactly one head, and a doctor heads zero or one site. Read every line twice, once from each end. The thing to notice is that `ROOM` has two key attributes (`site_id` and `room_no`): that is the sign of a weak entity, the next section.

Each sentence added one piece, and it helps to see what:

| Sentence | What it added to the picture |
| --- | --- |
| Rule 5 (patients) | a box `PATIENT` with four attributes; `email` marked optional and unique |
| Rule 6 (appointments) | a box `APPOINTMENT` with three lines, one each to patient, doctor and room |
| Rules 1, 2 and 8 (sites and rooms) | boxes `SITE` and `ROOM`, a line between them with (1, N) and (1, 1) at its ends |
| Rule 7 (prescriptions) | a box `PRESCRIPTION` with its own attributes and three lines (section 8) |
| Rule 3 (staff kinds) | boxes `STAFF`, `DOCTOR`, `NURSE` joined by "may be a" (section 9) |

**What people mix up.** A line drawn with a bar on both ends of `SITE`-`DOCTOR`, `SITE ||--|| DOCTOR`, says "every doctor is the head of exactly one site". The numbers of section 5 say (0, 1) for the doctor, so the symbol must be `|o`. Drawing every line twice, once per end, is what catches this.

🔬 **Section Challenge — reading cardinalities**

**Challenge 1 (Reading):** Write the (min, max) pairs for *Patient* and for *Drug* in the connection *prescription* of rule 7. Then say what would change if the clinic added: "a drug may only be prescribed after a doctor has approved it".

<details><summary>Answer</summary>

Rule 7 says a doctor *can* prescribe, so nothing forces a patient to have a prescription: Patient is (0, N). A drug need not have been prescribed yet either: Drug is (0, N). The new sentence does not change these two ends, because "approved by a doctor" is a **different** connection (doctor approves drug) with its own numbers. The Drug end of *prescription* would only change if someone wrote "every drug is prescribed at least once", which nobody did. The exercise is to resist squeezing two verbs into one line.

</details>

## 7. "Numbered within": the room that cannot exist alone

Look at rule 2 again: *"A site has rooms, numbered 1, 2, 3 within the site. Two sites may both have a room 1."*

**The situation.** Harbour has rooms 1 and 2; Hill has a room 1. Let us give the room table the obvious key, the room number, and try to store Hill's room (`python demo_l04.py weak`):

```text
$ python demo_l04.py weak
create table room_bad (room_no int primary key, site text not null, seats int not null);
insert into room_bad values (1, 'Harbour', 2), (2, 'Harbour', 1);
INSERT 0 2
insert into room_bad values (1, 'Hill', 1);
ERROR:  duplicate key value violates unique constraint "room_bad_pkey"
DETAIL:  Key (room_no)=(1) already exists.
```

**What happened?** The number 1 identifies a room only *inside* a site. Across sites, "room 1" is ambiguous, and the server (rightly) refuses a second one. What identifies a room is the **pair** (site, number). With the site numbers 1 (Harbour) and 2 (Hill) the three rooms are:

| site_id | room_no | seats |
| --- | --- | --- |
| 1 | 1 | 2 |
| 1 | 2 | 1 |
| 2 | 1 | 1 |

**The name.** An entity that cannot be identified without the key of another entity is a **weak entity**. The entity it depends on is its **owner**, the connection is the **identifying relationship**, and the part of the key that the weak entity brings itself (`room_no`) is its **partial key**.

**Repeat the experiment with the pair as the key.** The same demo does it (the table `room_w`, with `on delete cascade` so that rooms follow their site):

```text
$ python demo_l04.py weak
insert into room_w values (1, 1, 2), (1, 2, 1), (2, 1, 1);
INSERT 0 3
insert into room_w values (2, 1, 5);
ERROR:  duplicate key value violates unique constraint "room_w_pkey"
DETAIL:  Key (site_id, room_no)=(2, 1) already exists.
delete from site_w where site_id = 2;
DELETE 1
```

Room 1 now exists at both sites (the three rows above were inserted), the same pair twice is refused, and deleting site 2 (Hill) takes its room with it. What is left is the output of the last line of the demo:

| site_id | room_no | seats |
| --- | --- | --- |
| 1 | 1 | 2 |
| 1 | 2 | 1 |

**Why it matters.** Two consequences follow, and they give the tables of Part 2 their shape: the weak entity's primary key **contains** the owner's key, and when the owner disappears its weak entities disappear with it (a room of a closed site is a room of nothing).

**What people mix up.** A weak entity is not an entity with a weak (unimportant) role. It is weak only in its identity. Weak entities hide in the phrase "numbered within": seats within a flight, lines within an order, rooms within a site.

## 8. Three things at once: why one three-way connection is not three two-way ones

Rule 7: *"A doctor can prescribe a drug to a patient."* One sentence, **three** things.

**The situation.** It is tempting to draw three simple lines instead: "doctor treats patient", "doctor prescribes drug", "patient takes drug". Every line is easy to understand and every table is tiny. **Guess first:** if we store the three small facts separately and then ask "what did Dr Okafor prescribe to Ada?" by joining them, can the answer ever be wrong?

**Before.** Three real prescriptions (`python demo_l04.py ternary2`):

| doctor | patient | drug |
| --- | --- | --- |
| Lindqvist | Ada | statin |
| Okafor | Ada | aspirin |
| Okafor | Bo | statin |

**Do it, step by step.**

1. Cut the table into its three **projections**, keeping only two columns each and dropping duplicate rows (L01, projection):

| doctor | patient |
| --- | --- |
| Lindqvist | Ada |
| Okafor | Ada |
| Okafor | Bo |

| doctor | drug |
| --- | --- |
| Lindqvist | statin |
| Okafor | aspirin |
| Okafor | statin |

| patient | drug |
| --- | --- |
| Ada | aspirin |
| Ada | statin |
| Bo | statin |

2. Now answer a question by joining them. Put the first two tables together on the doctor: each (doctor, patient) meets each (doctor, drug) of the same doctor. Then keep a row only if the third table knows the pair (patient, drug). Here are all combinations, and what the checks say:

| doctor | patient | drug | pair (patient, drug) in the third table? | really prescribed? |
| --- | --- | --- | --- | --- |
| Lindqvist | Ada | statin | yes | yes |
| Okafor | Ada | aspirin | yes | yes |
| Okafor | Ada | statin | **yes** | **no** |
| Okafor | Bo | aspirin | no | no |
| Okafor | Bo | statin | yes | yes |

The row `Okafor | Ada | statin` passes every check and was **never recorded**. Why? Each small fact is true: Okafor treats Ada; Okafor prescribes statins (to Bo); Ada takes a statin (from Lindqvist). But the three small facts do not say *who prescribed what to whom*. That information lives only in the triple.

3. The real join returns exactly that (`python demo_l04.py ternary`):

```text
$ python demo_l04.py ternary
 true_rows | joined_rows 
-----------+-------------
         3 |           4
```

**After.** Three facts went in, four come out. The fourth is **spurious**: a row that the join invents.

**The name.** A relationship between three things is a **ternary relationship**. It carries information that none of its two-way projections carries, and once the triple is dropped the loss cannot be repaired by joining.

**Why it matters.** This is the first meeting with an idea that L05 makes exact: *splitting a table loses information exactly when the join of the parts can invent rows.* In L05 you will test it with a rule instead of an example.

**What to do.** Model a three-way connection as **one** relationship set with three ends, and give it a key that fits the rule. In rule 7 the same doctor may prescribe the same drug to the same patient again on another date, so the key is the three things **plus** the issue date; the table of section 14 has that key.

🔬 **Section Challenge — three-way or three two-way?**

**Challenge 2 (Compute):** A hospital records which *surgeon* operates on which *patient* in which *theatre*. Facts: (S1, P1, T1), (S1, P2, T2), (S2, P1, T2). Split into the three projections, join them back, and list every row that was not recorded.

<details><summary>Answer</summary>

The projections are (S, P) = {S1P1, S1P2, S2P1}, (S, T) = {S1T1, S1T2, S2T2} and (P, T) = {P1T1, P2T2, P1T2}. Join (S, P) with (S, T) on S, then keep a pair only if (P, T) knows it. S1P1 with S1T1 gives P1T1, known: row (S1, P1, T1), recorded. S1P1 with S1T2 gives P1T2, known: row (S1, P1, T2), **not recorded**. S1P2 with S1T1 gives P2T1, unknown: dropped. S1P2 with S1T2 gives P2T2, known: (S1, P2, T2), recorded. S2P1 with S2T2 gives P1T2, known: (S2, P1, T2), recorded. Four rows come out of three; the spurious one is (S1, P1, T2): surgeon S1 operating on patient P1 in theatre T2. It also contradicts the facts, since S1 operates on P1 in T1.

</details>

## 9. One kind of thing, several kinds: generalisation

Rule 3: *"Every staff member is a doctor, a nurse, or administrative staff,"* and rule 4 gives doctors and nurses their own facts.

**The situation.** The clinic has six staff members (`python demo_l04.py rows`):

| staff_id | name | hired | kind |
| --- | --- | --- | --- |
| 10 | Dr Okafor | 2015-03-01 | doctor |
| 11 | Dr Lindqvist | 2018-09-01 | doctor |
| 12 | Dr Moreau | 2020-01-15 | doctor |
| 20 | Nurse Aziz | 2019-05-01 | nurse |
| 21 | Nurse Brandt | 2021-02-01 | nurse |
| 30 | Ms Clark | 2012-06-01 | admin |

All six have a number, a name and a hire date. Only doctors have a licence and a specialty; only nurses have a grade; administrative staff have neither. What is the best picture?

**Two obvious tries.** One big list with every column (licence, specialty, grade) would give every nurse an empty licence and every doctor an empty grade. Three separate lists (doctors, nurses, administrative staff) would write each name and hire date in three places. The ER model has a third idea.

**The name.** A **generalisation** (also *is-a*, or inheritance): *Staff* is the **superclass**; *Doctor* and *Nurse* are **subclasses** that inherit every attribute of staff and add their own.

Two questions fix what the constraints must say, and the requirement must answer both:

| Question | Meaning | Rule 3 says | So the generalisation is |
| --- | --- | --- | --- |
| Can one person be in two subclasses? | disjoint or overlapping | "a doctor, a nurse, **or** administrative staff" | **disjoint** |
| Must every superclass member be in a subclass? | total or partial | administrative staff have no subclass table | **partial** |

These two answers are the second list of things that are hard to enforce. Section 16 measures how hard.

**In short:** Part 1 turned nine sentences into boxes, lines and (min, max) pairs; Part 2 turns them into tables.

---

# Part 2 — From the picture to tables

## 10. Rule 1: every kind of thing becomes a table

**The situation.** Now we build. The first rule is the simplest: each entity set becomes one table, each attribute a column, and the key attribute becomes the `PRIMARY KEY`. We saw the result for patients in section 2. Look at `patient` in [`clinic_schema.sql`](../labs/lab3/clinic_schema.sql):

```sql
create table patient (
    patient_id int  generated always as identity primary key,
    name       text not null,
    born       date not null check (born <= date '2100-01-01'),
    email      text unique
);
```

`PRIMARY KEY` means "different in every row, and never NULL" (L01, section 8). The interesting column is `email`: rule 5 said *optional* and *unique*.

**Try to break it** (`python demo_l04.py refusals`):

```text
$ python demo_l04.py refusals
insert into patient (name, born, email) values ('Fay', '1985-05-05', null);
INSERT 0 1
insert into patient (name, born, email) values ('Gus', '1970-01-01', 'ada@example.org');
ERROR:  duplicate key value violates unique constraint "patient_email_key"
DETAIL:  Key (email)=(ada@example.org) already exists.
```

**What happened?** A third patient without an e-mail address (Fay, next to Bo and Di) was accepted, and a second patient with Ada's address was refused. That is the whole meaning of "optional and unique": **a nullable column with `UNIQUE`**. The server treats NULL as "not known", and two unknown values are not the same value, so any number of NULLs may coexist (L06 shows the exact rule and its escape hatch).

| Part of the picture | Becomes | What refuses wrong rows |
| --- | --- | --- |
| entity set | one table | – |
| key attribute | `PRIMARY KEY` | a second row with the same key |
| optional attribute | nullable column | – |
| unique attribute | `UNIQUE` | a second row with the same value |
| optional and unique | nullable `UNIQUE` | only repeated real values |

## 11. Rule 2: "one on this end" puts a foreign key on the other end

**The situation.** Every appointment has exactly one patient; a patient has many appointments. Look at the three appointments of section 4: the column `patient_id` points to the patient table.

**Do it.** Put the number of the "one" into the table of the "many": the appointment holds `patient_id`. In the schema: `patient_id int not null references patient`.

**What each word of that column does** (`python demo_l04.py refusals`):

```text
$ python demo_l04.py refusals
insert into appointment (patient_id, doctor_id, site_id, room_no, during) values (99, 10, 1, 1, tstzrange('2027-03-02 09:00+00', '2027-03-02 09:30+00'));
ERROR:  insert or update on table "appointment" violates foreign key constraint "appointment_patient_id_fkey"
DETAIL:  Key (patient_id)=(99) is not present in table "patient".
delete from patient where patient_id = 1;
ERROR:  update or delete on table "patient" violates foreign key constraint "appointment_patient_id_fkey" on table "appointment"
DETAIL:  Key (patient_id)=(1) is still referenced from table "appointment".
```

- `references patient` gives "the patient must exist" (there is no patient 99) and also "a patient with appointments cannot be deleted without a decision" (the second error).
- `not null` gives the minimum: **min 1** on the appointment's end. Without it an appointment could have no patient at all.
- The maximum 1 comes from the shape: one cell holds one number, so an appointment points to at most one patient.

**What people mix up.** The foreign key goes on the **many** side, never the other way round. If the patient table held a list of its appointment numbers, we would be back to a cell with several values (L05 treats that as the first normal form).

## 12. Rule 3: "exactly one on both ends" adds UNIQUE

**The situation.** Rule 1: each site has exactly one head, and a doctor heads at most one site. Site 1 (Harbour) is headed by doctor 10, site 2 (Hill) by doctor 12.

**Do it.** Start as in section 11: the site holds the number of its head, `head_doctor int not null references doctor`. That already gives "exactly one head per site". But nothing stops one doctor from heading **two** sites, since the same number may stand in many rows. The cure is one word: `unique`. Run it (`python demo_l04.py refusals`):

```text
$ python demo_l04.py refusals
insert into site values (3, 'Dunes', 10);
ERROR:  duplicate key value violates unique constraint "site_head_doctor_key"
DETAIL:  Key (head_doctor)=(10) already exists.
update site set head_doctor = 11 where site_id = 2;
ERROR:  insert or update on table "site" violates foreign key constraint "site_head_works_here"
DETAIL:  Key (head_doctor, site_id)=(11, 2) is not present in table "doctor".
```

**What happened?** The first statement tried to make doctor 10 the head of a third site: `UNIQUE` refused. The second tried to make doctor 11 the head of Hill; doctor 11 works at Harbour, and the rule says "a doctor who works at that site". The constraint `site_head_works_here` is a foreign key made of **two** columns, `(head_doctor, site_id)`, and it points to the pair `(staff_id, home_site)` of the doctor table. Only a doctor whose home site is this site is accepted. (That target pair is itself declared `unique` in `doctor`, because a foreign key may only point to something unique.)

**The idea.** A foreign key plus `UNIQUE` is a one-to-one relationship. A foreign key made of two columns lets one rule say "this doctor, and at this site" in one stroke. We use the same trick in section 15 for the appointment.

## 13. Rule 4: many on both ends needs a table of its own

**The situation.** Dr Okafor speaks English and Yoruba; Dr Lindqvist speaks English and Swedish. Many doctors per language, many languages per doctor. Where does the foreign key go? Not into `doctor` (a cell would hold two languages), and not into a language table (a cell would hold two doctors).

**Do it.** Make a table whose rows are the *pairs* (`python demo_l04.py rows`):

| staff_id | language |
| --- | --- |
| 10 | English |
| 10 | Yoruba |
| 11 | English |
| 11 | Swedish |

**What happened?** Each row is one fact: "doctor 10 speaks Yoruba". The primary key is the **pair**, `primary key (staff_id, language)`: the same doctor may appear many times and so may the same language, but the same *pair* only once:

```text
$ python demo_l04.py rows
insert into doctor_language values (10, 'English');
ERROR:  duplicate key value violates unique constraint "doctor_language_pkey"
DETAIL:  Key (staff_id, language)=(10, English) already exists.
```

**The name.** This is a **many-to-many** relationship, and it becomes a table without being an entity set. (The enrolment table of L01, section 8, is the same thing.)

## 14. Rules 5 and 6: weak entities and three-way connections have composite keys

We have met both already; here is what each one produces.

**A weak entity** (the room of section 7) has the owner's key plus its own number as the key, and the rows go when the owner goes: `primary key (site_id, room_no)` and `references site on delete cascade`.

**A three-way connection** (the prescription of section 8) becomes **one** table with three foreign keys and the key chosen from the sentence. Rule 7 allows the same doctor, patient and drug on another date, so the date joins the key (`python demo_l04.py rows`):

| doctor_id | patient_id | drug_code | issued | qty |
| --- | --- | --- | --- | --- |
| 10 | 1 | ASP | 2027-03-01 | 30 |
| 10 | 1 | ASP | 2027-04-01 | 30 |
| 11 | 3 | STA | 2027-03-01 | 60 |

The first two rows have the same doctor, patient and drug and differ in the date: allowed. The same four values again are refused, and a prescription on a *new* date is accepted:

```text
$ python demo_l04.py rows
insert into prescription values (10, 1, 'ASP', '2027-04-01', 30);
ERROR:  duplicate key value violates unique constraint "prescription_pkey"
DETAIL:  Key (doctor_id, patient_id, drug_code, issued)=(10, 1, ASP, 2027-04-01) already exists.
insert into prescription values (10, 1, 'ASP', '2027-05-01', 30);
INSERT 0 1
```

**The idea.** The key must say exactly what the sentence says is unique. If rule 7 had said "a patient gets a drug from at most one doctor at a time", the key would be different (patient and drug). The key is read off the cardinalities: fix some ends, and ask how many of the rest can remain.

## 15. What the whole schema enforces

All the rules of sections 10–14, applied to every box and line, give the schema `clinic_schema.sql`. Count what it contains (`python demo_l04.py schema`):

```text
$ python demo_l04.py schema
    kind     | count 
-------------+-------
 foreign key |    11
 check       |     9
 primary key |     9
 unique      |     6
 exclusion   |     3
```

Eleven foreign keys, three exclusion constraints and nine checks: most sentences of the page are now refusals. Here is which sentence became which constraint:

| Sentence | Where it lives |
| --- | --- |
| Rule 1: exactly one head, who works there | `head_doctor int not null unique` and the two-column foreign key `site_head_works_here` |
| Rule 2: rooms numbered within the site | key `(site_id, room_no)`, `on delete cascade` |
| Rule 4: exactly one home site; licence unique | `home_site int not null references site`; `licence text not null unique` |
| Rule 5: e-mail optional and unique | nullable `unique` column |
| Rule 6: the doctor's home site | foreign key `(doctor_id, site_id)` to `doctor (staff_id, home_site)` |
| Rule 6: nobody in two places at once | three exclusion constraints (section 21) |
| Rule 7: the same prescription on another date | key with `issued` |

Rule 6's "in a room of the doctor's home site" deserves a second look. The appointment holds both `doctor_id` and `site_id`, and **one** foreign key `(doctor_id, site_id)` points to the doctor's pair `(staff_id, home_site)`: a doctor can only be booked at the site where the doctor works. The room is checked by a second foreign key `(site_id, room_no)` to the rooms. Both keys use the same `site_id`, so the room's site and the doctor's site must be one and the same.

## 16. What plain keys cannot enforce: three states the server accepts

Rules 8 and 9 and the "total" half of rule 3 are on the page and not in the table above. We do not just claim that keys cannot enforce them; we run them. Each time the questions are: *what do we want to prevent, what is the bad state, does the server accept it?* (`python demo_l04.py limits`)

**Gap 1. A site without a room (rule 8).** Rule 8 says every site has at least one room. We add the site Dunes and its head, and give it no room:

```text
$ python demo_l04.py limits
insert into site values (3, 'Dunes', 13);
INSERT 0 1
commit;
COMMIT
select s.name, count(r.room_no) as rooms from site s left join room r using (site_id) group by s.name order by 1;
  name   | rooms 
---------+-------
 Dunes   |     0
 Harbour |     2
 Hill    |     1
```

Dunes has 0 rooms, accepted. Why can no key refuse it? A foreign key says *every room has a site*. "Every site has a room" is the other direction, and at the moment the site row is inserted the room cannot exist yet, because the room needs the site first. At that moment "a site without a room" is unavoidable; what is needed is a check at the end of the transaction, a deferred constraint trigger (L06, sections 6 and 7).

**Gap 2. A nurse without a nurse row (totality of the generalisation).** We add a staff member of kind `nurse` and no row in the nurse table:

```text
$ python demo_l04.py limits
insert into staff values (22, 'Nurse Cole', '2023-02-01', 'nurse');
INSERT 0 1
select s.staff_id, s.name from staff s where s.kind = 'nurse' and not exists (select 1 from nurse n where n.staff_id = s.staff_id);
 staff_id |    name    
----------+------------
       22 | Nurse Cole
```

The table says "nurse", and the nurse facts (the grade) do not exist. Same cause as gap 1: a minimum of 1 across a connection.

**Gap 3. A ninth appointment on one day (rule 9).** Rule 9 allows 8 per doctor per day. We insert nine half-hour slots from 09:00 to 13:00:

```text
$ python demo_l04.py limits
INSERT 0 9
 doctor_id | appointments_that_day 
-----------+-----------------------
        10 |                     9
```

Nine accepted. A key says "at most **one**": two rows may not have the same key. To say "at most **eight**", something has to count the other rows, and no key counts.

**What the keys do enforce.** Beyond the obvious, composite foreign keys stop two kinds of wrong rows (the last block of the same demo):

```text
$ python demo_l04.py limits
insert into appointment (patient_id, doctor_id, site_id, room_no, during) values (2, 12, 1, 1, tstzrange('2027-03-02 09:00+00', '2027-03-02 09:30+00'));
ERROR:  insert or update on table "appointment" violates foreign key constraint "appointment_doctor_id_site_id_fkey"
DETAIL:  Key (doctor_id, site_id)=(12, 1) is not present in table "doctor".
insert into doctor values (22, 'doctor', 'L-1010', 'general', 1);
ERROR:  insert or update on table "doctor" violates foreign key constraint "doctor_staff_id_kind_fkey"
DETAIL:  Key (staff_id, kind)=(22, doctor) is not present in table "staff".
```

Doctor 12 works at Hill (site 2), so an appointment for him at site 1 is refused. Staff member 22 is a nurse, so a doctor row for number 22 is refused.

| What we want | Keys alone? | Why |
| --- | --- | --- |
| at most 1 (unique value, one head) | yes | `UNIQUE` |
| the other end must exist (foreign key) | yes | `REFERENCES` |
| min 1 on the referenced side (a site has a room) | **no** | the referenced row is created first |
| a maximum above 1 (8 per day) | **no** | a key does not count |
| a row of kind X has its subclass row | **no** | min 1 across a connection |
| a condition across tables | partly | only equalities, with composite keys |

**In short:** keys enforce "at most one" and "this must exist"; a minimum of one on the other end, a maximum above one, and counts need L06.

🔬 **Section Challenge — which rule can a key enforce?**

**Challenge 3 (Choose):** For each requirement, say whether primary, unique or foreign keys alone can enforce it, and name the tool if not. (a) A patient has at most one e-mail address. (b) A nurse works at 1 to 3 sites. (c) Every site has exactly one head, who works at that site. (d) An appointment's room belongs to the same site as the doctor's home site.

<details><summary>Answer</summary>

(a) Yes: one nullable column. "At most one" is exactly what a column is. (b) No: "at least 1" needs a commit-time check and "at most 3" needs counting; use a deferrable constraint trigger (L06). (c) Yes, with the two-column foreign key and one deferral: `head_doctor int not null unique` with `foreign key (head_doctor, site_id) references doctor (staff_id, home_site)` enforces "one head, and he works here"; because site and doctor point to each other, the check has to be `DEFERRABLE` (L06, section 6, runs it). (d) Yes, with the composite foreign key `(doctor_id, site_id)` to `doctor (staff_id, home_site)` plus `(site_id, room_no)` to `room`, because both share `site_id`: the two references together force the room's site to equal the doctor's home site.

</details>

## 17. Staff again: storing a hierarchy, first way (one table)

Section 9 left the hierarchy open: *Staff* with the subclasses *Doctor* and *Nurse*. There are three ways to store it, and the way decides which wrong rows get in. We build all three with the same three staff members and make a wrong insert each time (`python demo_l04.py inherit`).

```mermaid
flowchart LR
    subgraph M1["Mapping 1: one table"]
        T1["staff (id, name, kind, licence, specialty, grade)"]
    end
    subgraph M2["Mapping 2: one table per concrete class"]
        D2["doctor (id, name, licence, specialty)"]
        N2["nurse (id, name, grade)"]
    end
    subgraph M3["Mapping 3: base table plus subclass tables"]
        S3["staff (id, name, kind)"]
        D3["doctor (id, kind, licence, specialty)"]
        N3["nurse (id, kind, grade)"]
        D3 -->|"FK (id, kind)"| S3
        N3 -->|"FK (id, kind)"| S3
    end
```

**How to read this diagram.** Three boxes, three layouts for the same hierarchy. In the first, everything is in one table, and the columns of every subclass are present in every row. In the second, each subclass is a complete table and there is no table for "staff" as such. In the third, a base table keeps the shared columns and each subclass table has a foreign key to it; the arrows say that a subclass row *is* a base row. Notice that mapping 3 has `kind` in the base table **and** in each subclass table: that is what makes the composite foreign key work.

**Mapping 1: everything in one table.**

| staff_id | name | kind | licence | specialty | grade |
| --- | --- | --- | --- | --- | --- |
| 10 | Okafor | doctor | L-1001 | general | NULL |
| 20 | Aziz | nurse | NULL | NULL | 3 |
| 30 | Clark | admin | NULL | NULL | NULL |

Every nurse row has two empty columns, every doctor row one. Four `CHECK` constraints are needed to say "a doctor row has a licence and a specialty and no grade", and so on. Now the wrong insert: an appointment whose "doctor" is staff member 20, a nurse:

```text
$ python demo_l04.py inherit
create table appt1 (appt_id int primary key, doctor_id int not null references staff1);
CREATE TABLE
insert into appt1 values (1, 20);
INSERT 0 1
```

Accepted. The foreign key points to `staff1`, and 20 exists there; the key cannot see that 20 is a nurse. **An appointment with a nurse as the doctor is a legal state of mapping 1.**

## 18. Second way: one table per class

**Mapping 2** has no table for staff at all, only `doctor2` and `nurse2`, each with its own copy of `name`. Same three people, and the wrong insert is now "number 10 is a doctor and a nurse at once":

```text
$ python demo_l04.py inherit
insert into doctor2 values (10, 'Okafor', 'L-1001', 'general');
INSERT 0 1
insert into nurse2  values (10, 'Aziz', 3);
INSERT 0 1
select staff_id, name from doctor2 union all select staff_id, name from nurse2;
 staff_id |  name  
----------+--------
       10 | Okafor
       10 | Aziz
```

| staff_id | name |
| --- | --- |
| 10 | Okafor |
| 10 | Aziz |

There are no empty columns, and a foreign key to `doctor2` can only point at a doctor. The price: the two tables do not know each other, so number 10 is a doctor and a nurse (the disjointness of section 9 is not enforced), a question about *all staff* needs `UNION ALL`, and any table that refers to "any staff member" (an audit log, say) cannot have a foreign key at all.

## 19. Third way: a base table and one table per subclass

**Mapping 3** is the clinic schema. The base table `staff` has number, name, hire date and `kind`; `doctor` and `nurse` add their own columns **and a copy of `kind`**, fixed by `check (kind = 'doctor')`. The trick is the foreign key `(staff_id, kind)` from the subclass to `staff (staff_id, kind)`. Three wrong inserts (`python demo_l04.py inherit`):

```text
$ python demo_l04.py inherit
insert into doctor values (20, 'doctor', 'L-1009', 'general', 1);
ERROR:  insert or update on table "doctor" violates foreign key constraint "doctor_staff_id_kind_fkey"
DETAIL:  Key (staff_id, kind)=(20, doctor) is not present in table "staff".
insert into nurse values (10, 'nurse', 2);
ERROR:  insert or update on table "nurse" violates foreign key constraint "nurse_staff_id_kind_fkey"
DETAIL:  Key (staff_id, kind)=(10, nurse) is not present in table "staff".
insert into doctor (staff_id, licence, specialty, home_site) values (20, 'L-1009', 'general', 1);
ERROR:  insert or update on table "doctor" violates foreign key constraint "doctor_staff_id_kind_fkey"
DETAIL:  Key (staff_id, kind)=(20, doctor) is not present in table "staff".
```

**What happened?** Staff member 20 is a nurse in `staff`, so a doctor row `(20, doctor)` has no matching base row: refused (and refused again when the `kind` is left to its default). Staff member 10 is a doctor, so a nurse row `(10, nurse)` is refused. A staff member can sit in at most one subclass table, because its single `kind` must match. What mapping 3 cannot do is the other half: demand that a base row of kind doctor **has** its doctor row (gap 2 of section 16).

| | One table | One table per class | Base plus subclass tables |
| --- | --- | --- | --- |
| Empty (NULL) columns | many | none | none |
| Question about all staff | one table | `UNION ALL` | the base table |
| Foreign key to "any staff member" | yes | impossible | yes, to the base |
| Foreign key to "doctors only" | needs a `kind` trick | yes, directly | yes, to the subclass table |
| A nurse as the doctor of an appointment | accepted | refused | refused |
| Disjoint | by a `CHECK` on `kind` | not enforced | composite foreign key |
| Total | by `NOT NULL kind` | by construction | not enforced |
| Joins to read a doctor | none | none | one |

There is no best mapping. Use one table when the subclasses differ in few columns; one table per class when they are almost unrelated and nobody refers to the superclass; the base-plus-subclass layout when tables refer to staff in general *and* some to doctors only, as here.

**In short:** the layout of a hierarchy decides which wrong rows the server refuses; the composite foreign key with a `kind` column is how "at most one subclass" becomes a constraint.

## 20. Surrogate keys and natural keys: what happens when the number changes

**The situation.** A doctor's licence number identifies the doctor in the real world. Why not make it the key that appointments refer to? **Guess first:** the medical board renumbers every licence from `L-1001` to `MED-77-1001`. How many rows must the database rewrite if appointments refer to the licence, and how many if they refer to a number the clinic made up?

**Before.** Two designs of the same data: 5,000 appointments of one doctor.

| Design | Doctor table | Appointment table points to |
| --- | --- | --- |
| natural key | `licence` (primary key), `name` | the licence text, in 5,000 rows |
| surrogate key | `doctor_id` (counter, primary key), `licence` (unique), `name` | the number `doctor_id` |

**Do it** (`python demo_l04.py keys`). The licence is changed in the doctor table, and then we count the appointment rows that the same transaction wrote (the hidden column `xmin` holds the number of the transaction that wrote a row version):

```text
$ python demo_l04.py keys
update doctor_n set licence = 'MED-77-1001' where licence = 'L-1001';
UPDATE 1
select count(*) as appt_rows_rewritten from appt_n where xmin::text = txid_current()::text;
 appt_rows_rewritten 
---------------------
                5000
update doctor_s set licence = 'MED-77-1001' where licence = 'L-1001';
UPDATE 1
select count(*) as appt_rows_rewritten from appt_s where xmin::text = txid_current()::text;
 appt_rows_rewritten 
---------------------
                   0
```

| | natural key | surrogate key |
| --- | --- | --- |
| rows changed by the `UPDATE` in the doctor table | 1 | 1 |
| appointment rows rewritten (the foreign key needs `on update cascade`) | **5,000** | **0** |

**The names.** A key that comes from the real world is a **natural key**; a key that the database invents (a counter, `generated always as identity`) is a **surrogate key**.

**The rule.** A key that people can change, mistype, reuse or reformat should not be the key that other tables copy. Keep the natural key as a `UNIQUE` column, so that "no two doctors share a licence" is still enforced, and let a surrogate carry the references. The clinic does this: `doctor.licence` is `unique`, and appointments refer to `staff_id`.

**What people mix up.** Surrogate keys are not free. They hide duplicates: two patient rows with different counters and the same name and birth date are both legal unless you also declare a natural `UNIQUE`. And a counter leaves **gaps** after refused inserts (the next section shows one). A counter is for uniqueness, never for counting.

## 21. "Nobody may be in two appointments at once": keys and time

The hardest sentence of rule 6 is the last one: *nobody may be in two appointments at the same time*.

**The situation.** Dr Okafor has an appointment from 09:00 to 09:30. Another is booked from 09:15 to 09:45. They overlap, and the second must be refused. What can a key do? A key can say "no two appointments with the same doctor and the same start time". Try it (`python demo_l04.py overlap_unique`):

```text
$ python demo_l04.py overlap_unique
insert into appt_u (doctor_id, starts, ends) values (10, '2027-03-01 09:00+00', '2027-03-01 09:30+00');
INSERT 0 1
insert into appt_u (doctor_id, starts, ends) values (10, '2027-03-01 09:15+00', '2027-03-01 09:45+00');
INSERT 0 1
insert into appt_u (doctor_id, starts, ends) values (10, '2027-03-01 09:00+00', '2027-03-01 09:30+00');
ERROR:  duplicate key value violates unique constraint "appt_u_doctor_id_starts_key"
```

| appt_id | doctor_id | starts | ends |
| --- | --- | --- | --- |
| 1 | 10 | 09:00 | 09:30 |
| 2 | 10 | 09:15 | 09:45 |

The overlapping booking (2) is accepted, because its start time is different. Only an exact copy was refused. The rule is about **intervals**, and equality of columns cannot express "these two stretches share a moment".

**The tool.** PostgreSQL has a column type for intervals (`tstzrange`, a range of timestamps), an operator that asks "do these two overlap?" (`&&`), and a kind of constraint that generalises `UNIQUE` from "no two rows are *equal*" to "no two rows *conflict*": the **exclusion constraint**. For the doctor it reads

```sql
exclude using gist (doctor_id with =, during with &&)
```

and means: for any two rows, it must not happen that the doctors are equal **and** the time ranges overlap. `UNIQUE` is the special case where every operator is `=`. (The `gist` index finds a conflict without comparing every pair; the extension `btree_gist`, loaded in the first line of `clinic_schema.sql`, lets it handle `=` on a number.) We add the same constraint for the room (`site_id` and `room_no` together) and for the patient.

**Guess first.** An appointment ends at 09:30 and the next one for the same doctor starts at 09:30. Is that an overlap? Here are five bookings (`python demo_l04.py overlap`); decide for each whether it is refused:

| Step | Request | Who it clashes with | Result |
| --- | --- | --- | --- |
| 1 | patient 1, doctor 10, room 1, 09:00–09:30 | nobody | accepted, id 1 |
| 2 | patient 2, doctor 10, room 2, 09:15–09:45 | doctor 10 is busy until 09:30 | refused by the doctor constraint; id 2 is used up |
| 3 | patient 3, doctor 11, room 1, 09:29–10:00 | room 1 is busy until 09:30 | refused by the room constraint; id 3 is used up |
| 4 | patient 2, doctor 10, room 1, 09:30–10:00 | nobody: step 1 ended at 09:30 | **accepted**, id 4 |
| 5 | patient 1, doctor 11, room 2, 09:10–09:20 | patient 1 is in step 1 | refused by the patient constraint; id 5 is used up |

```text
$ python demo_l04.py overlap
ERROR:  conflicting key value violates exclusion constraint "appointment_doctor_id_during_excl"
ERROR:  conflicting key value violates exclusion constraint "appointment_site_id_room_no_during_excl"
ERROR:  conflicting key value violates exclusion constraint "appointment_patient_id_during_excl"
 appt_id | patient_id | doctor_id | room_no |                       during                        
---------+------------+-----------+---------+-----------------------------------------------------
       1 |          1 |        10 |       1 | ["2027-03-01 09:00:00+00","2027-03-01 09:30:00+00")
       4 |          2 |        10 |       1 | ["2027-03-01 09:30:00+00","2027-03-01 10:00:00+00")
```

**What happened?** Three overlaps were refused, each by the constraint of the matching name, and the adjacent booking was accepted. Look at the identity column: it jumps from 1 to 4, because the two refused inserts of steps 2 and 3 each used up a counter value. That is the gap promised in section 20.

**Why was step 4 accepted?** Look at the brackets in the printed range: `[` includes the start and `)` excludes the end, a **half-open** range. `[09:00, 09:30)` and `[09:30, 10:00)` share no moment. With closed ranges they would share 09:30:

```text
$ python demo_l04.py overlap
 half_open_adjacent | closed_adjacent 
--------------------+-----------------
 f                  | t
```

The column `during` therefore carries a check, `lower_inc(during) and not upper_inc(during) and not lower_inf(during) and not upper_inf(during)`, which makes every stored range half-open and bounded, so the constraint means exactly what the clinic means. A constraint is only as good as the data type that feeds it.

```mermaid
flowchart LR
    a1["stored: 09:00 to 09:30, appointment 1"] -->|"ends where the next one starts: no shared moment"| a4["stored: 09:30 to 10:00, appointment 4"]
    r1["refused: 09:15 to 09:45"] -.->|"shares 09:15 to 09:30"| a1
    r2["refused: 09:10 to 09:20, same patient"] -.->|"shares 09:10 to 09:20"| a1
```

**How to read this diagram.** Boxes are bookings. The solid arrow joins two stored bookings that touch at 09:30 and share no moment, so both are legal. Each dotted arrow leads from a refused request to the stored booking it overlaps, labelled with the shared stretch. Notice that a request is refused because of the shared stretch, not because of equal start times.

**History uses the same tool.** If doctors may move between sites, a table `doctor_site_history (doctor_id, site_id, valid tstzrange)` with `exclude using gist (doctor_id with =, valid with &&)` guarantees that a doctor is at one site at a time. What it cannot guarantee is that there are **no gaps**: again "at least one", as in section 16.

**In short:** an exclusion constraint on a half-open range is `UNIQUE` for overlap.

## 22. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Two bookings for one doctor at once, found at the front desk | Overlap checked in application code only, or with `UNIQUE (doctor_id, start)` | `select a.* from appointment a join appointment b on a.doctor_id = b.doctor_id and a.appt_id < b.appt_id and a.during && b.during` | An exclusion constraint on `(doctor_id, during)`; clean the old data first |
| Spurious facts after splitting a three-way relationship | Three two-way tables replaced one three-way table | Join the three projections and compare the row count with the original | Keep one table with three foreign keys |
| A report shows sites without rooms | Minimum 1 on the many side, checked nowhere | `select ... from site left join room ... having count(room_no) = 0` | A deferrable constraint trigger (L06) or a reporting check |
| A nurse is "doctor" of an appointment | Hierarchy in one table, foreign key to the base | The foreign key target has no `kind` | Composite foreign key with a `kind` column (mapping 3) |
| A licence change takes minutes and locks half the database | Natural key referenced with `ON UPDATE CASCADE` by large tables | `\d table` shows `ON UPDATE CASCADE` on a wide table | Reference a surrogate key |
| Adjacent bookings refused | Closed ranges (`'[]'`) in the data | `select lower_inc(during), upper_inc(during), count(*) ... group by 1, 2` | A `CHECK` that forces `[)` |
| Gaps in the identity column and a worried manager | Refused or rolled-back inserts consume counter values | The gap equals the number of failed inserts | Explain it; a counter is for uniqueness, never for counting |

## 23. The lecture on one page

- **From text to picture.** One sentence at a time: a noun with facts of its own is an entity set, a noun that is an entity already is a line, a fact about a thing is an attribute, and a connection can carry attributes. Every line gets a (min, max) at **both** ends.
- **Special shapes.** "Numbered within" means a weak entity whose key contains the owner's key. A three-way sentence is one three-way relationship; three two-way ones invent rows (3 facts in, 4 out). "Is a" is a generalisation, disjoint or overlapping, total or partial.
- **From picture to tables.** One table per entity set; a foreign key on the "many" end (with `NOT NULL` for min 1); `UNIQUE` on it for one-to-one; a table of pairs for many-to-many; composite keys for weak and three-way.
- **What keys miss.** A minimum of 1 on the referenced side, a maximum above 1, totality of a hierarchy: we ran each and the server accepted the bad state (a site with 0 rooms, a nurse without a nurse row, nine appointments in a day).
- **Hierarchies.** One table lets a nurse be a doctor; one table per class lets 10 be both; base plus subclass tables with `(id, kind)` as foreign key refuses both.
- **Keys over time.** A natural key rewrote 5,000 rows when it changed, a surrogate 0. Overlap is an exclusion constraint on a half-open range.

**Can you explain it?** Close the page and tell somebody, or the wall: why is the line "a site has rooms" read from two ends, and what goes wrong if you read it from one? Why do three small facts not add up to one three-way fact? Which of the rules "at most 1", "at least 1", "at most 8" can a key hold, and why? If you get stuck, go back to the section. If not, do [Lab 3](../labs/LAB3_Design_And_Normalisation.md).

**Next:** [L05](L05_Functional_Dependencies_And_Normal_Forms.md) asks how to tell *within one table* whether a design repeats facts, using functional dependencies; L06 returns to the rules that keys could not carry.

## Common misconceptions

A nullable foreign key permits a relationship to be absent. `UNIQUE` limits repeated references but does not require the referenced parent to be used.

## Key terms

Cardinality bounds how many partners an instance may have. A weak entity gets part of its key from an owner.

## Self-test

Predict the result before opening the answers.

1. A room number is unique within a clinic. What is the natural key?
2. A department has many staff members and each staff member has one department. Where does the foreign key go?
3. Why use a separate table for student enrolment in courses?
4. What does a `UNIQUE` constraint on a foreign key add?
5. Can three pairwise facts always stand in for a fact about a triple?
6. How would you demonstrate that appointment overlap is forbidden?

<details><summary>Worked answers</summary>

1. Clinic ID and room number together.
2. On staff. Use `NOT NULL` when the department is required.
3. Both sides can have many partners. The new table records each student-course pair.
4. At most one referencing row can use a given non-null parent key.
5. No. Pairwise links can permit combinations that were never asserted together.
6. Try two intervals that overlap for the same resource, then two that merely touch under the chosen interval convention.

</details>

## Reading

- DSC Ch 6 *Database Design Using The E-R Model*.
- Watt Ch 8 *The Entity Relationship Data Model*; Ch 10 *ER Modelling*.
- PG Ch 5 *Data Definition* (constraints, exclusion constraints); PG Ch 8 *Data Types* (range types).
- Practice material in this repository: [surrogate versus natural keys](../../../../08_SQL/50_Schema_Design_From_Requirements.md#31-surrogate-vs-natural-keys), checked against the run of section 20.
