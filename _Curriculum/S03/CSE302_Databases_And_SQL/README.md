> **Navigation**: [← Programme](../../PROGRAMME.md) · Term B3 · Previous course page (kept as reference): [CSE302 wrapper](reference/previous_CSE302_wrapper_2026-10.md)

# B3-DB — Databases

| | |
| --- | --- |
| **Programme ID** | B3-DB (repository folder CSE302) |
| **Modelled on** | TUM IN0008 *Grundlagen: Datenbanken*, 6 ECTS, written exam (*Klausur*), weekly exercises. TUM's public course page (read 2026-12-10) describes it as teaching the elementary concepts of databases and the knowledge needed to use them; the full content list is behind TUM's login and was **not** read. The topic order therefore follows *Database System Concepts*, 7th edition, and the depth of the second half follows the published schedule of CMU 15-445/645 (Fall 2026), which teaches how a database system is built. |
| **Workload** | about 180 hours over 15 weeks (about 12 hours a week: 2 lecture, 2 exercise class, 3 reading, 5 lab and exercises) |
| **Prerequisites** | B1-PROG (programming), B2-ADS (hash tables, sorting, balanced trees and B-trees, graphs, counting operations); B3-OS helps for L07 and L13 (page cache, `fsync`) and can run in parallel |
| **Status** | ✅ **Meets the course standard.** The lecture, lab, homework, project and exam checks are recorded under [Verification](#verification). |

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
| 1 | [L01 The relational model and relational algebra](lectures/L01_Relational_Model_And_Algebra.md) | `08_SQL/01_Foundations_Database_Basics`, `37_SQL_5WH_Deep_Reasoning` | DSC Ch 1 Introduction, Ch 2 Introduction to the Relational Model | [Sheet 1](exercises/SHEET1_Algebra_And_SQL.md) |
| 2 | [L02 SQL I: queries, joins, grouping and NULL](lectures/L02_SQL_Queries_Joins_Grouping_And_NULL.md) | `08_SQL/05_Queries_SELECT_WHERE`, `06_Aggregations_GroupBy`, `07_JOINs_Complete`, `23_SQL_Deep_Reasoning` | DSC Ch 3 Introduction to SQL; PG Ch 7 Queries | [Lab 1](labs/LAB1_SQL_Queries.md), [Sheet 1](exercises/SHEET1_Algebra_And_SQL.md) |
| 3 | [L03 SQL II: subqueries, recursion and window functions](lectures/L03_Subqueries_Recursion_And_Window_Functions.md) | `08_SQL/08_Subqueries_CTEs`, `09_Window_Functions`, `30_Recursive_Queries_Hierarchical` | DSC Ch 4 Intermediate SQL, Ch 5 Advanced SQL | [Lab 2](labs/LAB2_Advanced_SQL.md), [Sheet 1](exercises/SHEET1_Algebra_And_SQL.md) |
| 4 | [L04 From requirements to tables: the entity-relationship model](lectures/L04_Entity_Relationship_Design.md) | `08_SQL/50_Schema_Design_From_Requirements`, `36_Advanced_Data_Modeling` | DSC Ch 6 Database Design Using The E-R Model; Watt Ch 8, Ch 10 | [Lab 3](labs/LAB3_Design_And_Normalisation.md), [Sheet 2](exercises/SHEET2_Design_And_Normalisation.md) |
| 5 | [L05 Functional dependencies and normal forms](lectures/L05_Functional_Dependencies_And_Normal_Forms.md) | `08_SQL/10_Normalization` | DSC Ch 7 Relational Database Design; Watt Ch 11, Ch 12 | [Lab 3](labs/LAB3_Design_And_Normalisation.md), [Sheet 2](exercises/SHEET2_Design_And_Normalisation.md) |
| 6 | [L06 Integrity, views, triggers, privileges and application access](lectures/L06_Integrity_Views_Triggers_And_Application_Access.md) | `08_SQL/02_DataTypes_Constraints`, `12_Views_StoredProcs_Triggers`, `33_SQL_Security_Injection`, `26_Python_SQL_Integration`, `35_Database_Migration_Schema` | DSC Ch 4 Intermediate SQL, Ch 9 Application Development; PG Ch 5 Data Definition | [Sheet 2](exercises/SHEET2_Design_And_Normalisation.md) |
| 7 | [L07 Storage: pages, rows and the buffer manager](lectures/L07_Storage_Pages_Rows_And_The_Buffer_Manager.md) | `08_SQL/21_Database_Internals`, `47_Theory_Deep_Dive_Database_Internals` | DSC Ch 12 Physical Storage Systems, Ch 13 Data Storage Structures; PG Ch 65 Database Physical Storage | [Lab 4](labs/LAB4_Pages_And_Buffer_Manager.md), [Sheet 3](exercises/SHEET3_Storage_And_Indexes.md) |
| 8 | [L08 Indexes: B+ trees, hash indexes and when they are used](lectures/L08_Indexes_B_Plus_Trees_And_Their_Use.md) | `08_SQL/11_Indexes_Performance`, `49_SQL_Internals_Deep` | DSC Ch 14 Indexing; PG Ch 11 Indexes | [Lab 5](labs/LAB5_B_Plus_Trees_And_Index_Choice.md), [Sheet 3](exercises/SHEET3_Storage_And_Indexes.md) |
| 9 | [L09 Query execution: joins, sorting and aggregation](lectures/L09_Query_Execution_Joins_Sorting_And_Aggregation.md) | `08_SQL/47_Theory_Deep_Dive_Database_Internals`, `49_SQL_Internals_Deep` | DSC Ch 15 Query Processing | [Lab 6](labs/LAB6_Execution_And_Optimisation.md), [Sheet 4](exercises/SHEET4_Execution_And_Optimisation.md) |
| 10 | [L10 Query optimisation: statistics, estimates and plans](lectures/L10_Query_Optimisation_Statistics_And_Plans.md) | `08_SQL/14_Query_Optimization`, `49_SQL_Internals_Deep` | DSC Ch 16 Query Optimization; PG Ch 14 Performance Tips, Ch 68 How the Planner Uses Statistics | [Lab 6](labs/LAB6_Execution_And_Optimisation.md), [Sheet 4](exercises/SHEET4_Execution_And_Optimisation.md) |
| 11 | [L11 Transactions I: serialisability and locking](lectures/L11_Transactions_Serialisability_And_Locking.md) | `08_SQL/13_Transactions_ACID` | DSC Ch 17 Transactions, Ch 18 Concurrency Control | [Lab 7](labs/LAB7_Transactions.md), [Sheet 5](exercises/SHEET5_Transactions.md) |
| 12 | [L12 Transactions II: snapshots, isolation levels and vacuum](lectures/L12_Snapshots_Isolation_Levels_And_Vacuum.md) | `08_SQL/13_Transactions_ACID`, `49_SQL_Internals_Deep` | DSC Ch 18 Concurrency Control; PG Ch 13 Concurrency Control | [Lab 7](labs/LAB7_Transactions.md), [Sheet 5](exercises/SHEET5_Transactions.md) |
| 13 | [L13 Recovery: the write-ahead log](lectures/L13_Recovery_And_The_Write_Ahead_Log.md) | `08_SQL/21_Database_Internals`, `47_Theory_Deep_Dive_Database_Internals` | DSC Ch 19 Recovery System; PG Ch 28 Reliability and the Write-Ahead Log | [Lab 8](labs/LAB8_Crash_Recovery.md), [Sheet 6](exercises/SHEET6_Recovery_And_Distribution.md) |
| 14 | [L14 Beyond one machine: partitioning, replication, distributed commit and other data models](lectures/L14_Beyond_One_Machine.md) | `08_SQL/32_Partitioning_Sharding_Replication`, `22_NoSQL_MongoDB`, `15_Analytics_Warehousing_ETL`, `31_JSON_XML_Modern_SQL` | DSC Ch 20, Ch 21, Ch 23, Ch 10 Big Data | [Sheet 6](exercises/SHEET6_Recovery_And_Distribution.md) |
| 15 | Review, project presentation, exam | — | — | [Project](project/PROJECT_Ticket_Office.md), [exam](exam/EXAM.md) |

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

- [Lectures](lectures/), [labs](labs/), and [exercise sheets](exercises/) are linked from the weekly plan.
- [Ticket office project](project/PROJECT_Ticket_Office.md) includes a [rubric](project/RUBRIC.md) and a [checker](project/check_project.py).
- [Final exam](exam/EXAM.md) includes worked answers and an [answer checker](exam/exam_check.py).

## Verification

Checked on Windows 11, PostgreSQL 17.4 and Python 3.13.14 on 2026-12-11. The 14 lectures pass the lesson structure check. All 54 Mermaid diagrams render. Internal course links resolve. The review reran 203 documented lecture commands. Two cautionary demonstrations in L06 were outside this rerun.

Each lab reference passed. Each starter and a representative wrong solution for that lab failed. Lab 8 also passed the reference prediction and rejected the three incorrect predictions. All six sheet check scripts ran. Sheet 4 uses the fixture loaded by `python demo_l10.py load` in `labs/lab6/`.

The ticket office reference passed the acceptance and plan checks. Changing the implementation to accept duplicate seat IDs failed the acceptance check. The exam checker reproduced the worked SQL results, closure, page counts and conflict graph. The [Database System Concepts chapter list](https://www.db-book.com/slides-dir/index.html), [Database Design contents](https://opentextbc.ca/dbdesign01/), and [PostgreSQL 17 contents](https://www.postgresql.org/docs/17/index.html) are the reading references.
