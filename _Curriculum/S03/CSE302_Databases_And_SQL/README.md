> **Navigation**: [← Programme](../../PROGRAMME.md) · Term B3 · Previous course page (kept as reference): [CSE302 wrapper](reference/previous_CSE302_wrapper_2026-10.md)

# B3-DB — Databases

| | |
| --- | --- |
| **Programme ID** | B3-DB (repository folder CSE302) |
| **Modelled on** | TUM IN0008 *Grundlagen: Datenbanken*, 6 ECTS, written exam (*Klausur*), weekly exercises. TUM's public course page (read 2026-12-10) describes it as teaching the elementary concepts of databases and the knowledge needed to use them; the full content list is behind TUM's login and was **not** read. The topic order therefore follows *Database System Concepts*, 7th edition, and the depth of the second half follows the published schedule of CMU 15-445/645 (Fall 2026), which teaches how a database system is built. |
| **Workload** | about 180 hours over 15 weeks (about 12 hours a week: 2 lecture, 2 exercise class, 3 reading, 5 lab and exercises) |
| **Prerequisites** | B1-PROG (programming), B2-ADS (hash tables, sorting, balanced trees and B-trees, graphs, counting operations); B3-OS helps for L07 and L13 (page cache, `fsync`) and can run in parallel |
| **Status** | 🔨 **In rebuild.** The syllabus below is final; lectures, labs and sheets are being written to the [course standard](../../TEMPLATES/course_authoring_guide.md). |

## What this course is for

You can already write programs that keep data in memory. This course is about data that must outlive the program, be shared by many programs at once, survive a crash, and answer questions nobody thought of when it was stored. It has two halves: **using** a database well (L01–L06) and **knowing how it works inside** (L07–L14), because every performance and correctness problem of the first half is explained by the second. After it you can:

1. **Express** queries in relational algebra and in SQL, translate between the two, and predict the result in the presence of NULL and duplicates.
2. **Write** advanced SQL: correlated subqueries, recursive queries and window functions, and say what each computes before running it.
3. **Design** a schema from a written requirement: entity-relationship model, tables, keys and constraints.
4. **Normalise** a schema: compute closures and candidate keys, decompose into 3NF and BCNF, and prove a decomposition lossless.
5. **Protect** data with constraints, views, triggers, privileges and parameterised statements, and choose the right one.
6. **Explain** how rows lie on pages and how the buffer manager works, and compute the page reads of an operation.
7. **Choose and build** indexes: the B+ tree and its alternatives, when an index is used, and what it costs on writes.
8. **Analyse** query execution: cost the join, sort and aggregation algorithms in page reads, read an execution plan, and find the wrong estimate behind a slow one.
9. **Reason** about concurrent transactions: serialisability, locking, snapshots, the anomalies each isolation level allows, and how to write code that stays correct.
10. **Explain** recovery after a crash and what changes when data is spread over several machines.

## Lab environment

- **PostgreSQL 15 or newer** (the course is verified on 17) and **Python 3.10 or newer**. Install PostgreSQL yourself: the installer from postgresql.org on Windows, `sudo apt install postgresql` on Ubuntu, `brew install postgresql@17` on macOS. No Python package is needed.
- The labs use their **own private server**, not the one your installer may have started: [`labs/pgcourse.py`](labs/pgcourse.py) creates it in `~/.dbcourse`, on localhost port 54329, with one user and no password. It can be crashed and deleted at will; that is the point of it.

```bash
cd labs
python check_setup.py           # must end with RESULT: ALL PASS
python pgcourse.py psql         # an SQL prompt; \q leaves
python pgcourse.py stop         # when you are done for the day
```

- **No timing thresholds.** Labs measure **pages read, rows processed and locks waited for**, never seconds, so results do not depend on your machine.

## Weekly plan

"Existing material" names the repository chapters a lecture builds on; the lecture links the exact sections it reuses and teaches the rest itself. DSC is *Database System Concepts*; PG is the PostgreSQL 17 manual.

| Week | Lecture | Existing material it builds on | Reading (verified tables of contents) | Lab / sheet |
| --- | --- | --- | --- | --- |
| 1 | L01 The relational model and relational algebra | `08_SQL/01_Foundations_Database_Basics`, `37_SQL_5WH_Deep_Reasoning` | DSC Ch 1 Introduction, Ch 2 Introduction to the Relational Model | Sheet 1 |
| 2 | L02 SQL I: queries, joins, grouping and NULL | `08_SQL/05_Queries_SELECT_WHERE`, `06_Aggregations_GroupBy`, `07_JOINs_Complete`, `23_SQL_Deep_Reasoning` | DSC Ch 3 Introduction to SQL; PG Ch 7 Queries | Lab 1, Sheet 1 |
| 3 | L03 SQL II: subqueries, recursion and window functions | `08_SQL/08_Subqueries_CTEs`, `09_Window_Functions`, `30_Recursive_Queries_Hierarchical` | DSC Ch 4 Intermediate SQL, Ch 5 Advanced SQL | Lab 2, Sheet 1 |
| 4 | L04 From requirements to tables: the entity-relationship model | `08_SQL/50_Schema_Design_From_Requirements`, `36_Advanced_Data_Modeling` | DSC Ch 6 Database Design Using The E-R Model; Watt Ch 8, Ch 10 | Lab 3, Sheet 2 |
| 5 | L05 Functional dependencies and normal forms | `08_SQL/10_Normalization` | DSC Ch 7 Relational Database Design; Watt Ch 11, Ch 12 | Lab 3, Sheet 2 |
| 6 | L06 Integrity, views, triggers, privileges and application access | `08_SQL/02_DataTypes_Constraints`, `12_Views_StoredProcs_Triggers`, `33_SQL_Security_Injection`, `26_Python_SQL_Integration`, `35_Database_Migration_Schema` | DSC Ch 4 Intermediate SQL, Ch 9 Application Development; PG Ch 5 Data Definition | Sheet 2 |
| 7 | L07 Storage: pages, rows and the buffer manager | `08_SQL/21_Database_Internals`, `47_Theory_Deep_Dive_Database_Internals` | DSC Ch 12 Physical Storage Systems, Ch 13 Data Storage Structures; PG Ch 65 Database Physical Storage | Lab 4, Sheet 3 |
| 8 | L08 Indexes: B+ trees, hash indexes and when they are used | `08_SQL/11_Indexes_Performance`, `49_SQL_Internals_Deep` | DSC Ch 14 Indexing; PG Ch 11 Indexes | Lab 5, Sheet 3 |
| 9 | L09 Query execution: joins, sorting and aggregation | `08_SQL/47_Theory_Deep_Dive_Database_Internals`, `49_SQL_Internals_Deep` | DSC Ch 15 Query Processing | Lab 6, Sheet 4 |
| 10 | L10 Query optimisation: statistics, estimates and plans | `08_SQL/14_Query_Optimization`, `49_SQL_Internals_Deep` | DSC Ch 16 Query Optimization; PG Ch 14 Performance Tips, Ch 68 How the Planner Uses Statistics | Lab 6, Sheet 4 |
| 11 | L11 Transactions I: serialisability and locking | `08_SQL/13_Transactions_ACID` | DSC Ch 17 Transactions, Ch 18 Concurrency Control | Lab 7, Sheet 5 |
| 12 | L12 Transactions II: snapshots, isolation levels and vacuum | `08_SQL/13_Transactions_ACID`, `49_SQL_Internals_Deep` | DSC Ch 18 Concurrency Control; PG Ch 13 Concurrency Control | Lab 7, Sheet 5 |
| 13 | L13 Recovery: the write-ahead log | `08_SQL/21_Database_Internals`, `47_Theory_Deep_Dive_Database_Internals` | DSC Ch 19 Recovery System; PG Ch 28 Reliability and the Write-Ahead Log | Lab 8, Sheet 6 |
| 14 | L14 Beyond one machine: partitioning, replication, distributed commit and other data models | `08_SQL/32_Partitioning_Sharding_Replication`, `22_NoSQL_MongoDB`, `15_Analytics_Warehousing_ETL`, `31_JSON_XML_Modern_SQL` | DSC Ch 20, Ch 21, Ch 23, Ch 10 Big Data | Sheet 6 |
| 15 | Review, project presentation, exam | — | — | Project, exam |

**Books.** Main: Silberschatz, Korth, Sudarshan, *Database System Concepts*, 7th edition (McGraw-Hill); chapter numbers as printed on the book's slide page at db-book.com. Free: *PostgreSQL 17 Documentation* (postgresql.org/docs/17); Watt, *Database Design – 2nd Edition* (opentextbc.ca/dbdesign01, CC BY 4.0). All three tables of contents were read on 2026-12-10. DSC chapters 20, 21 and 23 are *Database System Architectures*, *Parallel and Distributed Storage* and *Parallel and Distributed Transaction Processing*; Watt chapters 8, 10, 11 and 12 are *The Entity Relationship Data Model*, *ER Modelling*, *Functional Dependencies* and *Normalization*.

## Practice layer

The remaining `08_SQL` chapters are practice and applied material, used after the matching sheet: problem sets (`08b`, `17`, `48`, and `20_Interview_Mastery/Problem_Sets_SQL`), guided projects (`18a`, `18b`), analytics with SQL and Python (`24`, `27`–`29`, `34`), production scenarios (`38`–`42`, best after L12) and interview preparation (`19`, `25`, `43`–`46`). `20_CheatSheet_QuickRef` is the reference card.

## Assessment

| Part | Weight | How it is checked |
| --- | --- | --- |
| Labs 1–8 | 30% | Each lab has a grader; a lab counts when it prints `RESULT: ALL PASS` and you can explain the result |
| Project | 20% | A checker that attacks your database with concurrent clients and a crash, plus the rubric |
| Exam | 50% | 90 minutes, written, closed book; questions in the style of the exercise sheets, with grading criteria |

## Course files

Lectures `lectures/L01_…`–`L14_…`; labs `labs/LAB1_…`–`LAB8_…`, each with a `labs/labN/` folder holding the demos, the starter, the grader `check_labN.py` and wrong solutions in `mutants/`; shared server tool `labs/pgcourse.py`; sheets `exercises/SHEET1_…`–`SHEET6_…` (Sheet 1 = L01–L03, 2 = L04–L06, 3 = L07–L08, 4 = L09–L10, 5 = L11–L12, 6 = L13–L14); `project/`; `exam/EXAM.md`. Authoring rules: [course_authoring_guide.md](../../TEMPLATES/course_authoring_guide.md).
