# Start Here

This repository is being rebuilt into a **complete computer-science education in one place**: a bachelor's and a master's programme taught to the standard of a strong European technical university, plus **industry tracks** that take you from the degree material to professional work (platform/DevOps/SRE, test automation, backend, frontend, mobile, ML engineering). The goal for every lesson is to be *understood and then done*: explanations derive ideas from the problem they solve, and each finished course has labs you run, exercises with solutions, a project and an exam. Most courses are not finished yet — section 2 says what is ready today.

> **This page is the only entry point.** Older index pages (`00_MASTER_INDEX`, `WHERE_TO_START`, the path pages) now redirect here; their previous contents are kept in `_archive/entry_points_2026-11/`.

---

## 1. How the repository is organised

| Layer | What it is | Where |
| --- | --- | --- |
| **The programme** | BSc (six terms, B1–B6) then MSc (four terms, M1–M4), each course with prerequisites | [`_Curriculum/PROGRAMME.md`](_Curriculum/PROGRAMME.md) — **the reading order of everything** |
| **Industry tracks** | Professional courses that start once their prerequisite degree courses are done | Listed at the bottom of the programme page |
| **Practice** | Problem sets, daily drills, interview preparation — always attached to the course that teaches the topic | Linked from each course |
| **Reference** | Cheat sheets, mental models, quick references | Linked from the courses that use them |

The numbered topic folders (`02_Data_Structures`, `08_SQL`, `22_DevOps`, …) are the **material**; the programme page says which course each file belongs to and in what order to read it. If a folder name and the programme page disagree, follow the programme page.

## 2. Where you begin

| If you are… | Begin with | Then |
| --- | --- | --- |
| New to computer science | **B1** on the [programme page](_Curriculum/PROGRAMME.md): programming, discrete structures, computer architecture | Follow the terms in order |
| A working developer without a CS degree | The B1–B4 courses whose exams you cannot pass yet (each course page has its exam) | Close the gaps, then pick a track |
| A graduate aiming at industry work | The track you want; it lists the courses it assumes | Do those prerequisite exams first |
| Preparing for interviews | B2-ADS (algorithms and data structures) | Its practice layer, then `PRACTICE-INTERVIEW` |

**What is ready today.** The programme page shows the status of each course. Start at **[B1-PROG, Programming with Java](_Curriculum/S01/CSE102_Programming_Fundamentals/README.md)** to write and test a program from scratch. Take **[B2-SE, Software Engineering](_Curriculum/S02/CSE205_Software_Engineering/README.md)** to implement, review, test and release a change to that program. **[B2-ADS, Algorithms and Data Structures](_Curriculum/S02/CSE201_Data_Structures/README.md)**, **[B3-OS, Operating Systems](_Curriculum/S04/CSE401_Operating_Systems/README.md)**, and **[B3-DB, Databases](_Curriculum/S03/CSE302_Databases_And_SQL/README.md)** also have complete assessments and verified lab paths. Use the prerequisites to choose where to begin.

## 3. What every finished course contains

1. **Syllabus**: learning outcomes, prerequisites, weekly plan, how you are assessed.
2. **Lectures** in order, each deriving its topic from the problem it solves, with explained diagrams and worked examples checked by running them.
3. **Labs** with setup steps, expected output and a check command, so you can tell whether you got it right.
4. **Exercise sheets** with worked solutions to check yourself against.
5. **A project** that combines the course.
6. **An exam** with grading criteria.
7. **A reading list** of book chapters that were checked against each book's table of contents.

## 4. Your lab environment

Use the environment listed in the course syllabus. B1-PROG uses JDK 21. B3-DB uses PostgreSQL and Python and has been checked on Windows. B3-OS uses Linux. On Windows, use **WSL2 with Ubuntu 24.04** for those OS labs. Each lab names its required tools and its check command.

## 5. Status symbols you will see

| Symbol | Meaning |
| --- | --- |
| ✅ | Course meets the standard above |
| 🔨 | Being rebuilt now |
| 🟨 | Chapters exist, not yet checked against the standard |
| 🟧 | Course page only points into topic folders |
| 🟥 | One long page, no course structure yet |
| ⬜ | Not written yet (the programme page names any partial material) |

---

**Next step:** open [`_Curriculum/PROGRAMME.md`](_Curriculum/PROGRAMME.md).
