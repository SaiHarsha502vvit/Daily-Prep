> **Navigation**: [← B3-DB syllabus](../README.md) · Week 1 · Lab: [Lab 1](../labs/LAB1_SQL_Queries.md) · Exercises: [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md) · Next: [L02](L02_SQL_Queries_Joins_Grouping_And_NULL.md)

# L01 — The Relational Model and Relational Algebra

| | |
| --- | --- |
| **Why this matters** | Give each fact one place to live, then assemble just the rows that answer a question. |
| **What you can do afterwards** | (1) look at a file or table and find the redundancy, update, insertion and deletion problems in it; (2) split it into tables that do not have them; (3) explain primary key, foreign key and NULL with an example; (4) answer questions with the operators of relational algebra, one step at a time, and write the same in SQL; (5) show why two queries with the same answer can cost very different amounts of work, and prove when a filter may be moved; (6) say where SQL differs from the algebra, and what neither can express without recursion. |
| **You need** | B1-PROG (basic programming), B1-DISC (sets, "for all", "there exists") |
| **Reading** | DSC Ch 1 *Introduction*, Ch 2 *Introduction to the Relational Model* |
| **Time and route** | Two sittings of about 90 minutes: Part 1 is sections 1–10, Part 2 is sections 11–20. Sections 1–10 explain the design problem. Sections 11–21 build the query language. Try Sheet 1 after tracing a join. |
| **Verified on** | PostgreSQL 17.4, Python 3.13. Every table and number below is printed by [`../labs/lab1/demo_l01.py`](../labs/lab1/demo_l01.py); the command to repeat it is given in each section. |

## Before you start

A set keeps one copy of each value. A predicate says whether a row satisfies a condition. The course begins with programming and set notation from [discrete mathematics](../../../S01/CSE101_Discrete_Mathematics/README.md).

## The big picture

**The whole lecture in five sentences.** If you write everything into one file, the same fact ends up in many places, and then changing, adding and deleting go wrong. The cure is to give every kind of thing its own table and to connect the tables with keys. Once the data is split, you need a way to put it together again for each question: that is relational algebra, a small set of operations on tables. SQL is built on it. And because the meaning of each operation is exact, the database may rearrange your query to make it cheaper.

```mermaid
flowchart LR
    A["Registration file"] --> B["Repeated facts"]
    B --> C["Separate tables"]
    C --> D["Query result"]
```

**How to read this diagram.** Follow one title change through the repeated file and the split schema. Keys connect the split tables when a query needs them.

---

# Part 1 — Why tables, and why more than one

## 1. Start with one file for everything

You are asked to look after the course registrations of a small university. You have to remember:

- **students** (Ines, who studies CS),
- **courses** (C1, called Programming),
- **professors** (Kern, who belongs to CS),
- **registrations** (Ines takes C1).

Everybody's first idea is one file with one line per registration, and everything we know written on that line. Here is that file. Run `python demo_l01.py file` to print it yourself.

| student | major | course | title | professor | dept |
| --- | --- | --- | --- | --- | --- |
| Ines | CS | C1 | Programming | Kern | CS |
| Ines | CS | C2 | Data Structures | Kern | CS |
| Ines | CS | C3 | Databases | Lund | CS |
| Jonas | CS | C1 | Programming | Kern | CS |
| Jonas | CS | C2 | Data Structures | Kern | CS |
| Jonas | CS | C4 | Linear Algebra | Wu | Math |
| Kira | Math | C1 | Programming | Kern | CS |
| Kira | Math | C4 | Linear Algebra | Wu | Math |
| Kira | Math | C5 | Analysis | Wu | Math |
| Lukas | Math | C1 | Programming | Kern | CS |
| Lukas | Math | C4 | Linear Algebra | Wu | Math |
| Mara | CS | C1 | Programming | Kern | CS |
| Mara | CS | C2 | Data Structures | Kern | CS |
| Nils | | C1 | Programming | Kern | CS |
| Olga | Physics | C4 | Linear Algebra | Wu | Math |
| Olga | Physics | C5 | Analysis | Wu | Math |

It looks fine. You can open it in any spreadsheet, and every line makes sense on its own:

> "Ines, who studies CS, takes C1, which is called Programming and is taught by Kern from the CS department."

But read that sentence again and count the facts in it. There are four, and they are about four different things:

| Part of the line | It is a fact about… |
| --- | --- |
| Ines studies CS | a **student** |
| C1 is called Programming, and Kern teaches it | a **course** |
| Kern belongs to CS | a **professor** |
| Ines takes C1 | a **registration** |

**Remember this:** one line mixes facts about four different things. Every problem in the next four sections comes from this one decision.

We will now do four ordinary things to the file and watch what breaks.

## 2. Problem 1: Redundancy, the same fact written again and again

**Look.** Here are all lines about course C1 (`python demo_l01.py redundancy`):

| student | major | course | title | professor | dept |
| --- | --- | --- | --- | --- | --- |
| Ines | CS | C1 | **Programming** | **Kern** | **CS** |
| Jonas | CS | C1 | **Programming** | **Kern** | **CS** |
| Kira | Math | C1 | **Programming** | **Kern** | **CS** |
| Lukas | Math | C1 | **Programming** | **Kern** | **CS** |
| Mara | CS | C1 | **Programming** | **Kern** | **CS** |
| Nils | | C1 | **Programming** | **Kern** | **CS** |

**Ask yourself.** How many courses do you see? One. How often did we write down its title? Six times.

```text
the fact 'C1 is called Programming' is written 6 times
the fact 'Kern belongs to CS' is written 9 times
the whole file: 16 lines, but only 5 different courses
```

**The name.** Storing the same fact more than once is called **redundancy**.

**Why is that bad?** Disk space is cheap, so the six copies of "Programming" are not the real issue. The real issue is this: *if a fact is stored nine times, then nine places must agree with each other, forever.* Nothing in the file makes them agree. The next problem shows what happens when they stop.

**Do not mix these up.** Six lines that mention C1 are not wrong in themselves. Six students really do take it, and "who takes C1" is six different facts. Redundant is only what gets *repeated without saying anything new*: the title, the professor, the department.

## 3. Problem 2: Update anomaly, changing one fact in many places

**The situation.** Professor Kern moves from CS to the new department Informatics. In the real world, *one* thing has changed.

**What must be done in the file?** Kern appears on 9 lines, so 9 lines must be changed.

**What can go wrong?** A program goes through the file and changes line after line. After the third line the power fails, or somebody closes the laptop. Here is the file now, Kern's lines only (`python demo_l01.py update`):

| student | course | professor | dept | |
| --- | --- | --- | --- | --- |
| Ines | C1 | Kern | Informatics | changed |
| Ines | C2 | Kern | Informatics | changed |
| Jonas | C1 | Kern | Informatics | changed |
| Jonas | C2 | Kern | **CS** | not reached |
| Kira | C1 | Kern | **CS** | not reached |
| Lukas | C1 | Kern | **CS** | not reached |
| Mara | C1 | Kern | **CS** | not reached |
| Mara | C2 | Kern | **CS** | not reached |
| Nils | C1 | Kern | **CS** | not reached |

Now ask the file a simple question: *which department is Kern in?*

```text
which department is Kern in? the file answers: CS and Informatics
```

Two answers, and no way to tell from the file which one is right.

**The name.** This is an **update anomaly**: changing one real-world fact needs changes in many places, and if some are missed, the data contradicts itself.

**The same thing in your life.** You get a new phone number. Your bank, your doctor, your library and your employer each have the old one written down. Tell three of them and forget one, and from then on the world has two phone numbers for you.

**The actual problem** is not that the program crashed. Programs crash, and people forget. The problem is that there were nine copies to keep in step.

## 4. Problem 3: Insertion anomaly, a fact with no place to live

**The situation.** The university plans a new course for next term: C7, Compilers, taught by Lund. It exists, it has a title, it has a professor. Nobody has registered yet.

**Try to add it to the file.** Every line is a registration, so a line needs a student. Which student?

| student | major | course | title | professor | dept |
| --- | --- | --- | --- | --- | --- |
| **?** | **?** | C7 | Compilers | Lund | CS |

There is none. You can leave C7 out, or invent a student who does not exist. Both are bad, and the first is what usually happens (`python demo_l01.py insertion`):

```text
courses the university offers:     C1 C2 C3 C4 C5 C6 C7
courses you can find in the file:  C1 C2 C3 C4 C5
```

C6 and C7 exist in the university but not in its records.

**The name.** This is an **insertion anomaly**: you cannot store one fact (a course exists) without another, unrelated fact (somebody takes it).

**The tempting repair** is to write empty fields: no student, no major, then C7. But then that line is not a registration any more. Every program that counts lines to count registrations is now wrong, and nobody told it.

## 5. Problem 4: Deletion anomaly, deleting one thing and losing another

**The situation.** Only one student takes C3, Databases: Ines. She changes her mind and withdraws.

**Before** (`python demo_l01.py deletion`):

| student | major | course | title | professor | dept |
| --- | --- | --- | --- | --- | --- |
| Ines | CS | C3 | Databases | Lund | CS |

We do the obvious thing and delete her line. **After:**

```text
after: lines that mention course C3: 0
after: lines that mention professor Lund: 0
```

**What did we want to forget?** One fact: *Ines takes C3.*

**What did we really forget?** Four facts:

1. Ines takes C3 — intended.
2. The course C3 exists and is called Databases — not intended.
3. Lund teaches it — not intended.
4. There is a professor Lund, in CS — not intended. It was the only line with that name.

**The name.** This is a **deletion anomaly**: removing one fact silently destroys others that happened to live on the same line.

It is the most dangerous of the four, because nothing looks wrong. No error, no contradiction. Something is just gone, and you notice months later, when somebody asks who used to teach Databases.

## 6. One cause, one cure

Put the four side by side and the pattern is hard to miss:

| Problem | What you tried | What went wrong | Why |
| --- | --- | --- | --- |
| Redundancy | nothing yet | one fact is stored 9 times | the fact about Kern is repeated on every registration |
| Update anomaly | change Kern's department | the file says two things | 9 copies, only 3 changed |
| Insertion anomaly | add course C7 | no line for it | a course can exist only next to a student |
| Deletion anomaly | remove one registration | a course and a professor vanish | their facts lived only on that line |

The cause is the same each time: **facts about different things share one line.** So the cure is:

> Give every kind of thing its own table, and write every fact exactly once, in the table of the thing it is about.

We found four kinds of things in section 1, so we need four tables:

```mermaid
flowchart LR
    one["One file: student, major, course, title, professor, dept"]
    one --> S["student: who is there, and what do they study?"]
    one --> C["course: which courses exist, and who teaches them?"]
    one --> P["professor: who are they, and which department?"]
    one --> E["enrolment: who takes what?"]
```

**How to read this diagram.** The box on the left is the old file with its six columns. Each arrow takes out the facts about one kind of thing and gives them a table of their own. Read the question in each box on the right: that table answers this question and nothing else. The thing to notice is that the six columns were answers to *four* different questions.

Here is our data in the new form. Students and professors get a number, so that two people with the same name stay two people:

**professor**

| pid | name | dept |
| --- | --- | --- |
| 1 | Kern | CS |
| 2 | Lund | CS |
| 3 | Wu | Math |
| 4 | Ilves | Math |

**course**

| cid | title | pid |
| --- | --- | --- |
| C1 | Programming | 1 |
| C2 | Data Structures | 1 |
| C3 | Databases | 2 |
| C4 | Linear Algebra | 3 |
| C5 | Analysis | 3 |
| C6 | Logic | *(nobody yet)* |
| C7 | Compilers | 2 |

**student** (first three of eight)

| sid | name | major |
| --- | --- | --- |
| 1 | Ines | CS |
| 2 | Jonas | CS |
| 3 | Kira | Math |

**enrolment** (first five of sixteen)

| sid | cid |
| --- | --- |
| 1 | C1 |
| 1 | C2 |
| 1 | C3 |
| 2 | C1 |
| 2 | C2 |

Look at what `enrolment` says: "1 – C3" means *student number 1 takes course C3*, that is Ines and Databases. It holds only numbers that point to the other tables. That is exactly the fact "Ines takes C3", with nothing else mixed in.

This way of splitting has a name and a theory behind it, **normalisation**. L05 shows how to find the right split for any table, and how to prove that nothing was lost.

## 7. Does it really help? The same four changes again

Do not take my word for it. `python demo_l01.py split` repeats all four changes on the new tables.

**Redundancy.** "Kern belongs to CS" now stands in exactly one place: the first row of `professor`.

**Update.** Kern moves to Informatics:

```text
rows changed: 1
departments of Kern now: ['Informatics']
```

Nine lines have become one row. With only one copy there is nothing that could disagree.

**Insertion.** C7 without students is no problem, and a brand-new course C8 is none either:

| cid | title | registrations |
| --- | --- | --- |
| C7 | Compilers | 0 |
| C8 | Networks | 0 |

**Deletion.** Ines withdraws from C3. We delete one row of `enrolment`:

| cid | title | taught by | registrations |
| --- | --- | --- | --- |
| C3 | Databases | Lund | 0 |

The registration is gone. The course and its professor are still there.

| Problem | One big file | Four tables |
| --- | --- | --- |
| How often is "Kern belongs to CS" stored? | 9 times | once |
| Change Kern's department | 9 lines, may stop half-way | 1 row |
| Add a course without students | impossible | one row in `course` |
| Ines withdraws from C3 | the course disappears | only the registration disappears |

**"But now I cannot read it any more!"** That is a fair objection. In the old file you saw at a glance that Ines takes Programming with Kern; now you see "1 – C1". The good news is that you can always get the old view back by joining the tables along the numbers (`python demo_l01.py joinback`):

| student | major | course | title | professor | dept |
| --- | --- | --- | --- | --- | --- |
| Ines | CS | C1 | Programming | Kern | CS |
| Ines | CS | C2 | Data Structures | Kern | CS |
| Ines | CS | C3 | Databases | Lund | CS |

So we **store** the facts separately, each once, and **combine** them whenever somebody wants to look. How combining works is the subject of Part 2.

## 8. Keys: how the tables hold together

Splitting gives us a new job: "1 – C3" is only useful if "1" certainly means Ines. Two simple ideas take care of that.

**A primary key: "which one exactly?"** Suppose two students are called Ines. The name does not tell you which one is meant; the number does. A **primary key** is a column, or a group of columns, whose value is different in every row, so it points to exactly one row.

| Table | Primary key | In words |
| --- | --- | --- |
| student | `sid` | no two students share a number |
| course | `cid` | no two courses share a code |
| professor | `pid` | no two professors share a number |
| enrolment | `sid` **and** `cid` together | one student may take many courses, one course has many students, but the same *pair* occurs only once |

The last row deserves a second look. Could `sid` alone be the key of `enrolment`? No: student 1 appears three times. Could `cid`? No: C1 appears six times. Only the pair is unique. A key made of several columns is called a **composite key**.

(The exact words, for later: a **superkey** is any set of columns in which no two rows agree. A **candidate key** is a superkey from which you cannot leave a column out. The **primary key** is the candidate key you choose.)

**A foreign key: "this number must really exist."** In `course`, the column `pid` holds the number of a professor. What if somebody writes 99 there, and there is no professor 99? Then the course points into nothing. A **foreign key** is a column whose value must exist as a key in another table. The database checks this for you.

```mermaid
erDiagram
    professor ||--o{ course : teaches
    course ||--o{ enrolment : "is taken in"
    student ||--o{ enrolment : "has"
    professor {
        int pid PK
        text name
        text dept
    }
    course {
        text cid PK
        text title
        int pid FK
    }
    student {
        int sid PK
        text name
        text major
    }
    enrolment {
        int sid PK,FK
        text cid PK,FK
    }
```

**How to read this diagram.** Each box is a table, PK marks its primary key and FK a foreign key. On a connecting line, the two short strokes mean "exactly one" and the crow's foot means "any number, also none". So the top line says: one professor teaches any number of courses. The thing to notice is `enrolment`: it has two crow's feet. "A student takes many courses" and "a course has many students" together form a **many-to-many** relationship, and such a relationship always needs a table of its own.

**Let us try to break it.** `python demo_l01.py refuse` sends six statements to the server. Guess which ones it accepts:

| We try to store… | The database says |
| --- | --- |
| a second student with number 1 | refused: duplicate key value |
| the same registration twice | refused: duplicate key value |
| a course taught by professor 99 | refused: violates foreign key constraint |
| *delete* professor Kern, who still has courses | refused: violates foreign key constraint |
| a student without a name | refused: null value in column "name" |
| a course without a professor | **accepted** |

The fourth one surprises many people. The foreign key works in both directions: you may not point to something that does not exist, *and* you may not remove something others are still pointing to. Compare that with section 5, where a whole course vanished without a word.

The last one is accepted on purpose. That brings us to one more small but important idea.

## 9. NULL: "we do not know"

Course C6, Logic, has no professor yet. What should stand in its `pid`? Not 0, since there is no professor 0. Not an empty text, since the column holds numbers. The database has a special mark for this: **NULL**, meaning "no value is known here".

Three cases from our data:

| Where | NULL means |
| --- | --- |
| `course.pid` of C6 | nobody has been assigned yet |
| `student.major` of Nils | he has not chosen yet |
| `exam.grade` of Ines in C3 | the exam has not been graded yet |

NULL is not zero, and it is not an empty text. And now the part that trips up everybody once: if you do not know a value, you cannot say whether it equals another one. *Is Nils's major CS?* We do not know. *Is it not CS?* We do not know that either. So a comparison with NULL is neither true nor false; its result is **unknown**. For now, just remember that this is so. L02 shows the traps that follow from it.

## 10. Two programs at the same moment

The four anomalies had to do with the *shape* of the data. Here is a fifth problem, which has to do with *time*.

**The situation.** One seat is left in C3. The program writes the number of free seats into a small file. To register somebody, it does three things: **read** the number, **check** that it is greater than zero, **write** it back, one smaller. Two students click "register" in the same second, so two copies of the program run (`python demo_l01.py seat`):

| Step | Program A | Program B | In the file |
| --- | --- | --- | --- |
| 1 | reads 1 | | 1 |
| 2 | | reads 1 | 1 |
| 3 | 1 > 0, fine. Writes 0, tells its user "registered" | | 0 |
| 4 | | 1 > 0, fine. Writes 0, tells its user "registered" | 0 |

Two people have the last seat. Each program did everything right; they just did it at the same time. Program B decided on the basis of a number that was no longer true.

"Then let the program lock the file while it works." Good idea, and it works, until a second program (a report, a backup) opens the file and knows nothing of the lock, or until the machine crashes while the lock is held and nobody can register any more. Bit by bit, every application would grow its own little database system.

A real one has this built in. The check and the change go into one statement, and the second one has to wait for the first (`python demo_l01.py db`):

```sql
update seat set free = free - 1 where cid = 'C3' and free > 0
```

A's statement changes one row. B's statement waits until A is finished, then looks again, finds 0 free seats, and changes nothing, so B can tell its user "sorry, full". How this waiting works, and when it is not enough, is the subject of L11 and L12.

**Part 1 in short**

- One file for everything stores facts about different things on one line. That causes **redundancy** and the **update**, **insertion** and **deletion anomalies**.
- One table per kind of thing, every fact once: all four problems disappear.
- A **primary key** says which row exactly. A **foreign key** says that what you point to must exist. **NULL** says "not known".
- A database also protects you when several programs work at the same time.

🔬 **Section Challenge — Find the anomalies**

A library keeps one table: `loan(book_id, title, author, reader_id, reader_name, reader_address, due)`, one row per book that is currently lent out.

**Challenge 1 (Find):** Give one example each of an update, an insertion and a deletion anomaly in this table.

**Challenge 2 (Repair):** Split it into tables. Name the primary key and the foreign keys of each.

<details><summary>Answer</summary>

**1.** *Update:* a reader with four borrowed books moves house. Her address is on four rows; change three, and the library has two addresses for her. *Insertion:* a new book that nobody has borrowed cannot be stored, because every row is a loan. The same holds for a reader who has registered but not borrowed yet. *Deletion:* when a book is returned and its row is deleted, its title and author are forgotten, and perhaps the reader too, if it was her only loan.

**2.** Three kinds of things, so three tables:

| Table | Columns | Primary key | Foreign keys |
| --- | --- | --- | --- |
| book | book_id, title, author | book_id | – |
| reader | reader_id, name, address | reader_id | – |
| loan | book_id, reader_id, due | book_id | book_id → book, reader_id → reader |

Why is `book_id` alone the key of `loan`, and not the pair? Because the table holds *current* loans, and one copy of a book can be lent to only one reader at a time. If the library also wanted to keep past loans, the same book would appear several times, and the key would need the date as well. The key depends on what a row *means*; nobody can tell you the key without knowing that.

</details>

---

# Part 2 — Asking questions: relational algebra

## 11. Say what you want, not how to get it

You want a list of everybody who takes C4. With a file, your program has to say *how*: open the file, read line after line, compare the third field, print the first. If the file becomes large, you build an index file, and then you have to rewrite **every program** so that it uses the index.

With a database you only say *what*: "the students who take C4". The system decides how to find them. If somebody adds an index tomorrow, the same question can be answered with less work. We tried it on a table with 20,000 rows (`python demo_l01.py independence`):

| | How the server found the rows | Rows found |
| --- | --- | --- |
| before the index | `Seq Scan`: read the whole table | 10 |
| after the index | `Bitmap Index Scan`: look it up | the same 10 |

Not one letter of the query was changed. This is called **physical data independence**: the way data is stored may change without changing the questions. Its sibling, **logical data independence**, means that even the tables may change while old programs keep working, because you show them a *view* that looks like the old table (L06).

There is a condition for all this. If the system may choose the way, it must know exactly what your question *means*, so that every way it considers gives the same answer. That exact meaning is what the rest of this lecture is about.

## 12. What is a table, exactly?

Everyday word first, then the mathematical one:

| You say | The theory says | Example |
| --- | --- | --- |
| table | **relation** | student |
| row | **tuple** | (3, Kira, Math, 2022) |
| column | **attribute** | major |
| the values allowed in a column | **domain** | whole numbers, texts |
| the heading | **schema** | student(sid, name, major, start_year) |

A relation is a **set** of tuples. That one little word has two consequences: there is **no order** (a set has no first element), and there are **no duplicates** (a set contains something or not, but not twice). Keep the second one in mind; in section 18 SQL will go its own way.

From here on we use the complete example, defined in [`../labs/data/university.sql`](../labs/data/university.sql): 55 rows in six tables. Load it with `python pgcourse.py run data/university.sql lab`. Besides the four tables you know, there are two more:

- `prereq(cid, req)`: to take `cid` you need `req` first. C2 needs C1; C3 needs C2 and C4; C5 needs C4; C7 needs C3 and C6.
- `exam(sid, cid, attempt, grade)`: the grades follow the German scale. 1.0 is the best, **4.0 just passes**, and 5.0 is a fail.

| sid | cid | attempt | grade | | sid | cid | attempt | grade |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Ines | C1 | 1 | 1.7 | | 3 Kira | C4 | 1 | 1.0 |
| 1 Ines | C2 | 1 | 2.3 | | 3 Kira | C5 | 1 | 1.7 |
| 1 Ines | C3 | 1 | NULL | | 4 Lukas | C1 | 1 | **5.0** |
| 2 Jonas | C1 | 1 | 2.3 | | 4 Lukas | C4 | 1 | 3.7 |
| 2 Jonas | C2 | 1 | **5.0** | | 5 Mara | C1 | 1 | 1.7 |
| 2 Jonas | C2 | 2 | 3.0 | | 7 Olga | C4 | 1 | 2.3 |
| 3 Kira | C1 | 1 | 2.3 | | 7 Olga | C5 | 1 | 1.7 |

Jonas failed C2 and passed at the second attempt. Nils (6) is registered but has no exam. Pavel (8) is a student but is registered for nothing. They are there on purpose; they will catch careless queries.

## 13. The basic operations, one at a time

**Relational algebra** is a small toolbox. Every tool takes one or two tables and gives back a table, so you can feed the result of one into the next, just as you write (2 + 3) × 4. We go through the tools one by one. `python demo_l01.py ops` prints all results shown here.

**Selection σ: keep some rows.** *Who started in 2024 or later?* Go through the rows and keep those for which the condition is true.

σ<sub>start_year ≥ 2024</sub>(student)

| sid | name | major | start_year |
| --- | --- | --- | --- |
| 4 | Lukas | Math | 2024 |
| 5 | Mara | CS | 2024 |
| 6 | Nils | NULL | 2024 |

SQL: `select * from student where start_year >= 2024`. Careful with the names: the algebra's *selection* is SQL's `WHERE`, not its `SELECT`.

**Projection π: keep some columns.** *Which majors are there?* Keep only the column `major`.

π<sub>major</sub>(student)

| major |
| --- |
| CS |
| Math |
| Physics |
| NULL |

Eight students, but four rows. Why? The result is a set, so equal rows become one. SQL: `select distinct major from student`.

**Union ∪ and difference −: combine two lists of the same kind.** *Who takes C4 or C5?* Union: students 2, 3, 4, 7. *Who takes C4 but not C5?* Difference: students 2 and 4. Both tables must have the same columns, because you cannot put students and courses into one list. In SQL they are called `union` and `except`.

**Product ×: every row beside every row.** Take `course` (7 rows) and `professor` (4 rows) and put each course next to each professor:

| cid | course.pid | professor.pid | name | fits? |
| --- | --- | --- | --- | --- |
| C1 | 1 | 1 | Kern | **yes** |
| C1 | 1 | 2 | Lund | no |
| C1 | 1 | 3 | Wu | no |
| C1 | 1 | 4 | Ilves | no |
| C2 | 1 | 1 | Kern | **yes** |
| … | | | | |

That gives 7 × 4 = 28 rows, and most of them are nonsense: Lund does not teach C1. On its own the product is hardly ever what you want. But somewhere among the 28 rows are exactly the sensible ones, and that leads to the most important tool of all.

**Renaming ρ** only changes a name. You need it when both tables have a column called `name`, so that you can tell the two apart.

## 14. Join: put back together what belongs together

*Which professor teaches which course?* The title is in `course`, the name in `professor`. The number `pid` connects them.

**Build it from what you already have.** Take the product with its 28 rows, and keep those where the two numbers are equal. That is a **join**:

course ⋈ professor = σ<sub>course.pid = professor.pid</sub>(course × professor)

| cid | title | name |
| --- | --- | --- |
| C1 | Programming | Kern |
| C2 | Data Structures | Kern |
| C3 | Databases | Lund |
| C4 | Linear Algebra | Wu |
| C5 | Analysis | Wu |
| C7 | Compilers | Lund |

```sql
select c.cid, c.title, p.name from course c join professor p on p.pid = c.pid
```

**Now count.** We have 7 courses, and the result has 6 rows. Which one is missing, and why?

It is C6, Logic. Its `pid` is NULL, so it finds no partner, and a join shows only rows that have one. Notice that *nobody warned you*. If you counted your courses in this result, you would be wrong by one and never know.

**If you want to keep the lonely ones**, use an **outer join**. The *left* outer join keeps every row of the left table; if there is no partner, it fills the gap with NULL:

| cid | title | name |
| --- | --- | --- |
| C5 | Analysis | Wu |
| **C6** | **Logic** | **NULL** |
| C7 | Compilers | Lund |

(C1 to C4 as before, 7 rows in total.) The *right* outer join does the same for the right table, and the *full* outer join for both; that one would also show Ilves, who teaches nothing.

**If you only want to know whether a partner exists**, there are two smaller joins. They return columns of one table only:

| Question | Name | Result |
| --- | --- | --- |
| Which professors teach something? | **semijoin** ⋉ | Kern, Lund, Wu |
| Which professors teach nothing? | **antijoin** ▷ | Ilves |

Kern appears once in the semijoin, although he teaches two courses. That is the point of it: "does one exist?" does not care how many there are. In SQL you write them with `exists` and `not exists`. You will meet the antijoin again and again, because every question with "without", "never" or "not yet" is one: customers *without* an order, students who have *not yet* paid.

```mermaid
flowchart TB
    q{"What do you want to see?"}
    q -->|"only pairs that fit together"| j["join"]
    q -->|"also rows without a partner"| o["outer join: the gap is filled with NULL"]
    q -->|"only: does a partner exist?"| s["semijoin, in SQL: exists"]
    q -->|"only: is there no partner?"| a["antijoin, in SQL: not exists"]
```

**How to read this diagram.** Start at the question and follow the answer that matches yours. The thing to notice is that the first two branches show columns of both tables, while the last two show one table only and never repeat a row.

## 15. "Every": the question that needs a detour

*Which students have passed **every** course of professor Kern?*

We have tools for "some": a join finds students who passed *a* course of Kern. We have no tool for "every". What do we do? We use a trick you know from everyday life. How do you check that everybody has handed in their homework? You do not look for "everybody". You look for **somebody who has not**. If there is nobody like that, everybody has.

So turn the question round: *find the students who are missing at least one of Kern's courses, and take all the others.* Step by step (`python demo_l01.py every`):

| Step | What we do | Result |
| --- | --- | --- |
| 1 | Who has passed anything at all? | students 1, 2, 3, 4, 5, 7 |
| 2 | Which courses does Kern teach? | C1, C2 |
| 3 | The **wish list**: everybody from step 1 beside every course of step 2 | 6 × 2 = 12 pairs |
| 4 | Cross off every pair that really happened. What remains did *not* come true | 3–C2, 4–C1, 4–C2, 5–C2, 7–C1, 7–C2 |
| 5 | Who appears in what remains? They are missing something | 3, 4, 5, 7 |
| 6 | Everybody from step 1 except those | **1 and 2: Ines and Jonas** |

Check it with the exam table. Ines passed C1 with 1.7 and C2 with 2.3. Jonas passed C1, failed C2 and passed it later. Lukas is missing C1, because his 5.0 is a fail.

This combination is called **division**, written P ÷ K, with P the passed exams and K Kern's courses. As one formula it looks frightening, but you have just done every piece of it:

P ÷ K = π<sub>sid</sub>(P) − π<sub>sid</sub>( (π<sub>sid</sub>(P) × K) − P )

Read it from the inside out: the product is the wish list, the inner minus crosses off, the outer minus takes everybody else. In SQL you say the same with two negations: *a student for whom there is **no** course of Kern that he has **not** passed.*

**A trap to remember.** What if the professor teaches no courses at all, like Ilves? "Passed every course of Ilves" is then true for everybody, since nobody is missing anything. The formula above, however, starts from the students who passed *something*, so Pavel, who has no exam, is left out, while the SQL version with two negations includes him. Neither is wrong; they answer slightly different questions. When you write an "every" query, decide what should happen when the list is empty.

**Grouping γ.** One more operation that every real query language has: make one pile per value and compute something about each pile. *How many registrations does each course have?* C1 has 6, C2 has 3, C3 has 1, C4 has 4, C5 has 2. C6 and C7 do not appear, because without registrations there is no pile. L02 treats grouping properly.

**Sections 13 to 15 in short**

| Tool | Everyday meaning | SQL |
| --- | --- | --- |
| selection σ | keep some rows | `where` |
| projection π | keep some columns | `select distinct` |
| union ∪, difference − | this or that; this but not that | `union`, `except` |
| product × | everything beside everything | `from a, b` |
| join ⋈ | put together what belongs together | `join … on` |
| outer join ⟕ | the same, and keep the lonely ones | `left join` |
| semijoin ⋉, antijoin ▷ | has a partner; has none | `exists`, `not exists` |
| division ÷ | "for every": nobody is missing anything | two `not exists` |

Only six are basic: σ, π, ρ, ∪, − and ×. The rest can be built from them, as you have seen with the join and the division. (Outer joins also need a way to write NULL, and grouping is a genuine addition.)

🔬 **Section Challenge — Using the tools**

**Challenge 3 (Trace):** Compute by hand: π<sub>name</sub>(student ⋈ σ<sub>cid = 'C5'</sub>(exam)). Write down the table after every step.

**Challenge 4 (Choose):** Which tool answers each question? (a) courses nobody has registered for; (b) all students with the courses they take, including those who take none; (c) students who have an exam in C4; (d) students who took every course of Wu.

<details><summary>Answer</summary>

**3.** From the inside out. First σ: the exams in C5 are (3, C5, 1, 1.7) and (7, C5, 1, 1.7), two rows. Then the join with student on `sid`: Kira and Olga, each beside her exam, two rows. Then π: **Kira, Olga**.

**4.** (a) antijoin of course with enrolment: C6 and C7. (b) left outer join, student on the left; Pavel appears with NULL. (c) semijoin; a plain join would work too, but it would list a student twice if she had taken the exam twice. (d) division.

</details>

## 16. Same answer, different amount of work

*Who has passed Linear Algebra (C4)?* Two people write two queries.

- **Plan A:** put every student beside every exam (product), then keep the pairs that fit, are about C4 and are passed.
- **Plan B:** first keep the passed C4 exams, then look up only those students.

Both find Kira, Lukas and Olga. Is it the same amount of work? Let us count how many rows each step hands to the next (`python demo_l01.py pushdown`):

| Plan A, step | Rows | | Plan B, step | Rows |
| --- | --- | --- | --- | --- |
| read student, read exam | 8 + 14 | | read student, read exam | 8 + 14 |
| product | **112** | | keep passed C4 exams | 3 |
| keep what fits | 3 | | join with student | 3 |

On our tiny example it hardly matters. Now the same two plans with 400 students and 2,400 exams:

```text
A: 966,073 rows handed over in total
B:   3,679 rows handed over in total
```

A does about 260 times more. Where does the difference come from? The product has 400 × 2,400 = 960,000 rows: it grows with one table *times* the other. Plan B reads 400 *plus* 2,400 and then works with 270.

**The rule of thumb:** filter early, combine late. In SQL you do not even have to think about it here, because the database turns your query into algebra, looks for a cheaper form with the same meaning, and runs that. This part of a database is called the **optimiser**, and L10 is about it.

## 17. When may a filter move? A small proof, and a case where it fails

The optimiser moved the filter from after the join to before it. Why is it allowed to?

**The claim.** If the condition p looks only at columns of R, then σ<sub>p</sub>(R ⋈ S) = σ<sub>p</sub>(R) ⋈ S.

**The idea in words.** A joined row consists of a piece from R and a piece from S. If p looks only at the R piece, then p does not care whether the S piece has been glued on yet. So it makes no difference whether you throw out the bad R pieces before or after gluing.

**The proof.** We show that a row t is in the left side exactly when it is in the right side.

1. t is in σ<sub>p</sub>(R ⋈ S).
2. That means: t is in R ⋈ S, and p is true for t.
3. That means: t is some r from R glued to some s from S that agree in the shared columns, and p is true for t.
4. p looks only at columns of R, and there t has the values of r. So p is true for t exactly when it is true for r.
5. So: r is in σ<sub>p</sub>(R), s is in S, they agree, and t is the two glued together.
6. That means: t is in σ<sub>p</sub>(R) ⋈ S. ∎

Every step can also be read backwards, so the two sides contain exactly the same rows.

**Does it also work for the outer join?** It is tempting to say "of course, it is nearly the same". Test before you believe. *All students with their passed exams*, as a left outer join, with the condition grade ≤ 4.0 (`python demo_l01.py counterexample`):

| Order | Students in the result |
| --- | --- |
| join first, filter afterwards | 6: without Nils and Pavel |
| filter exams first, join afterwards | 8: all of them |

Follow Pavel, who has no exam.

- *Filter last:* the outer join keeps Pavel and fills his grade with NULL. Then the filter asks: is NULL ≤ 4.0? Unknown. It keeps only what is true, so Pavel is thrown out.
- *Filter first:* the filter sees only exams, and Pavel has none to lose. Then the outer join keeps him, as outer joins do.

Where does our proof break? At step 4. In the outer join, t may contain a NULL that came from *no* row at all. It did not exist before the join, so the condition could not have looked at it earlier.

**In short:** a filter may move below a join to the table it talks about. On the side that an outer join fills with NULL, it may not, because there the answer itself would change. You will meet this again in L02, as the difference between `ON` and `WHERE`.

🔬 **Section Challenge — Moving things around**

**Challenge 5 (Prove):** Show that σ<sub>p</sub>(R ∪ S) = σ<sub>p</sub>(R) ∪ σ<sub>p</sub>(S), in the same style as above.

**Challenge 6 (Find a counterexample):** Is π<sub>A</sub>(R ∩ S) always equal to π<sub>A</sub>(R) ∩ π<sub>A</sub>(S)? One row in each table is enough.

<details><summary>Answer</summary>

**5.** t is on the left ⟺ t is in R or in S, and p is true for t ⟺ (t is in R and p is true) or (t is in S and p is true) ⟺ t is on the right. It works because a selection looks at one row at a time and does not care which table the row came from.

**6.** No. Take R = {(A: 1, B: x)} and S = {(A: 1, B: y)}. The two rows are different, so R ∩ S is empty, and so is its projection. But if you project first, both become {1}, and the intersection is {1}. The projection throws away the very column that made them different.

</details>

## 18. Where SQL goes its own way: duplicates

`select major from student`: how many rows will you get? The algebra says 4, because a result is a set. Ask PostgreSQL (`python demo_l01.py bag`):

```text
SQL: select major from student -> 8 rows; select distinct major -> 4 rows
```

Eight. A table in SQL is not a set but a **bag** (also called multiset): the same row may be in it several times, and the number of times counts.

**Why did they do that?** For two good reasons. First, finding and removing duplicates is work, and it would be done for every query, wanted or not. Second, duplicates often mean something. Two students with a grade of 2.3 are *two* results. If SQL merged them, the average would come out wrong.

With bags, the set operations need to know how often something counts. Take R = {1, 1, 1, 2} and T = {1, 1, 3}:

| SQL | Rule | Result |
| --- | --- | --- |
| `R union all T` | add the counts | 1, 1, 1, 1, 1, 2, 3 |
| `R intersect all T` | take the smaller count | 1, 1 |
| `R except all T` | subtract, not below zero | 1, 2 |
| `R union T` (without `all`) | as sets | 1, 2, 3 |

**What to take with you:** write `distinct`, or leave out `all`, when you mean a set. Otherwise you get a bag.

## 19. What this language cannot say

Algebra describes *steps*. You can also describe only the *result*: "the names of those students for whom a passed C4 exam exists." Written as a formula this is called **tuple relational calculus**:

{ t.name | t ∈ student ∧ ∃e ∈ exam (e.sid = t.sid ∧ e.cid = 'C4' ∧ e.grade ≤ 4.0) }

Read the bar as "such that" and ∃ as "there is". SQL looks a lot like it. **Codd's theorem** (stated here without proof) says that the two can express exactly the same questions, as long as a formula talks only about values that occur in the database. A query language that can do everything the algebra can is called **relationally complete**. SQL is.

But "complete" does not mean "can do everything". Ask: *which courses do I need before C7, directly **or indirectly**?*

```mermaid
flowchart LR
    C1 --> C2 --> C3 --> C7
    C4 --> C3
    C4 --> C5
    C6 --> C7
```

**How to read this diagram.** An arrow X → Y means that X is needed before Y. To answer the question for C7, walk all arrows backwards from C7: first C3 and C6, then C2 and C4, then C1. The thing to notice is that you do not know beforehand how many steps you will need. That depends on the data.

One join takes one step back, two joins take two. `python demo_l01.py closure` counts the pairs "X is needed before Y" that you find:

| Joins | Pairs found |
| --- | --- |
| 0 | 6 |
| 1 | 9 |
| 2 | **10**, complete for this data |

Two joins happen to be enough *here*. Add one more course to the chain and you need three. An algebra expression is written down before anybody sees the data, with a fixed number of joins in it, so for every expression there is a chain that is too long for it. What is missing is a loop: "repeat until nothing new appears". SQL has one, the recursive query, and it is the heart of L03.

🔬 **Section Challenge — Bags and loops**

**Challenge 7 (Predict):** R = {1, 1, 2} and T = {1, 2, 2}. Give R `intersect all` T, R `except all` T and R `union all` T.

**Challenge 8 (Explain):** A company stores who reports to whom: `(employee, manager)`. Why is "everybody below Eva, at any depth" a question for a recursive query?

<details><summary>Answer</summary>

**7.** Intersect all, the smaller count of each: 1 once, 2 once, so {1, 2}. Except all, subtract: 1 has 2 − 1 = 1 left, 2 has 1 − 2, not below zero, so {1}. Union all: {1, 1, 1, 2, 2, 2}.

**8.** One join finds the people who report to Eva, a second one those who report to them, and so on. How deep it goes is a property of the company, and it changes when somebody is promoted. A query with a fixed number of joins handles only a fixed depth.

</details>

## 20. What goes wrong in practice

| What you notice | What is behind it | How to find it | What to do |
| --- | --- | --- | --- |
| The same customer has two addresses | The address is stored in several places | `select name, count(distinct address) … group by name having count(distinct address) > 1` | Give the fact one home (sections 6 and 7) |
| You cannot create a product before its first sale | One table holds both products and sales: insertion anomaly | Ask of each row: what is this a row *of*? | Split the table |
| A count is slightly too small after a join | Rows with NULL, or without a partner, were dropped | Compare `count(*)` before and after the join | Left outer join, or `not null` if a value must be there |
| "Everyone who did all of them" returns strange people | The list behind "all" was empty | Run the query once with an empty list | Decide what empty should mean |
| A left join behaves like an inner join | A condition in `WHERE` threw out the rows filled with NULL | Move the condition into `ON` and compare | Section 17, and L02 |
| Two "identical" queries return different numbers of rows | One keeps duplicates, the other does not | Look for `distinct`, `union`, `union all` | Decide whether you mean a set or a bag |
| Two people got the last seat | Read, check and write were separate steps | Look for a `select` followed by an `update` in the code | One statement, or a lock (L11) |

## 21. The lecture on one page

- **The problem.** One line for everything mixes facts about different things. The result is redundancy, and update, insertion and deletion anomalies.
- **The cure.** One table per kind of thing, every fact once. Primary keys say which row, foreign keys guarantee that a reference leads somewhere, NULL means "not known".
- **The questions.** Selection keeps rows, projection keeps columns, the join puts together what belongs together, outer joins keep the lonely rows, semijoin and antijoin ask "is there one?" and "is there none?". "Every" is answered by looking for somebody who is missing something.
- **The freedom.** Because the meaning is exact, the system may reorder the work. Filtering early made one query 260 times cheaper. It is allowed when the filter looks only at its own side, and not on the NULL side of an outer join.
- **The differences.** SQL counts duplicates. And neither algebra nor plain SQL can follow a chain of unknown length; that needs recursion.

**Can you explain it?** Close the page and tell somebody, or the wall: what is a deletion anomaly, with an example that is *not* from this lecture? Why does a join lose rows without saying so? How do you find "those who did everything"? If you get stuck on one, go back to that section. If not, do [Lab 1](../labs/LAB1_SQL_Queries.md).

**Next:** [L02](L02_SQL_Queries_Joins_Grouping_And_NULL.md) turns all of this into SQL, and shows the tricks that NULL and duplicates play there.

## Common misconceptions

A key identifies a row in its own relation. A foreign key names the row to which another relation refers. A join can produce several rows for the same key on one input.

## Key terms

Selection filters rows. Projection chooses columns. A join pairs rows that satisfy a condition.

## Self-test

Predict the result before opening the answers.

1. A course title appears on eight registration rows. Where should the title be stored?
2. Can a student be recorded before choosing a course after the split?
3. A course has two enrolled students. How many joined rows does its course row produce?
4. What does projecting the major in classical relational algebra do if two rows share the same major?
5. Why does a foreign key not claim that all parents have children?
6. Can an index change the logical result of a query without a specified order?

<details><summary>Worked answers</summary>

1. In one course row identified by the course key.
2. Yes. The student relation has its own key and can receive a row before enrolment.
3. Two, one for each matching enrolment.
4. The resulting set has one copy. SQL needs `DISTINCT` to remove the duplicates explicitly.
5. It checks the target of each child reference. There may be no child rows to check.
6. It preserves the result's rows. The physical output order may differ without `ORDER BY`.

</details>

## Reading

- DSC Ch 1 *Introduction* and Ch 2 *Introduction to the Relational Model*.
- Exercises: [Sheet 1](../exercises/SHEET1_Algebra_And_SQL.md), exercises 1 to 4.

Chapter titles were checked on 2026-12-10 against the book's own slide page; the explanations here are this course's own, not the book's.
