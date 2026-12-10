# Curriculum Build-Out — Plan, Standard and Honest Status

> **Correction (2026-11-29).** The previous version of this page recorded all 32 CSE courses as "Complete", counting a README that only points into topic folders as a finished course. Measured against the standard below, **no course is complete yet**: 17 courses have real chapters, 15 are wrapper pages of roughly 700–2,600 words, and CSE401 and CSE402 are single pages. The old table is in git history (commit before 2026-11-29).

The reading order is [PROGRAMME.md](PROGRAMME.md). This page is for whoever is building: what "done" means, how a course is rebuilt, and where each course stands.

## Course definition of done (decision D016)

A course is ✅ only when all of these exist and have been checked:

1. **Syllabus** — intended learning outcomes, prerequisites (by programme ID), weekly plan with hours, assessment.
2. **Lectures** in order — each derives its topic from the problem it solves, explains every diagram ("How to read this diagram"), and shows examples whose output was produced by running them (the environment is named once).
3. **Labs** — setup, numbered steps, *expected output*, and a *check command*; nothing to download that the lab does not name.
4. **Exercise sheets** — graded difficulty, worked solutions in `<details>` blocks.
5. **Project** — deliverables, acceptance criteria, rubric.
6. **Exam** — questions with grading criteria and model answers.
7. **Reading list** — chapter pointers verified against each book's table of contents (see `22_DevOps/BOOKS.md` for the method).
8. **Correctness review** — every command and claim either run or marked "not verified here".
9. **Mapping** — every existing file the course uses is listed in the course syllabus and in `00_CURRICULUM/audit/file_roles.csv`; nothing it replaces is deleted (superseded files move to `_archive/` with a recorded mapping).

The templates in [TEMPLATES/](TEMPLATES/) carry the per-artifact checklists.

## How a course is rebuilt

1. **Inventory** the files mapped to the course (`python tools/map_roles.py`, filter by course id); note duplicates with `python tools/find_redundancy.py`.
2. **Write the syllabus first** and get it reviewed: outcomes, sizing to the model module's ECTS, which existing chapters become which lectures, and the real gaps.
3. **Reuse before writing**: existing verified chapters are linked as lectures; new writing fills only the gaps.
4. **Build labs and exercise sheets**, run every lab end to end.
5. **Exam and project**, then the reading list.
6. **Checks**: fences and `<details>` balanced, `tools/mermaid-check` clean, links resolve, `python tools/update_context.py update` and `check --strict-fences` pass.
7. **Update** the status in PROGRAMME.md and the table below; add a CHANGE_JOURNAL entry; commit and push.

At most three agents work in parallel, each on separate files; the coordinator verifies against HEAD before committing.

## Status (measured 2026-11-29)

| Programme ID | Course folder | Current form | Status |
| --- | --- | --- | --- |
| B1-PROG | CSE102 | Wrapper | 🟧 |
| B1-ARCH | CSE104 | 12 chapters | 🟨 |
| B1-DISC | CSE101 | 12 chapters | 🟨 |
| B2-SE | — | Gap | ⬜ |
| B2-ADS | CSE201 (CSE202 merged) | 13 lectures, 7 Java labs with graders and mutants, 7 sheets, project, exam | ✅ 2026-12-10 |
| B2-FPV | — | Gap | ⬜ |
| B2-LA | CSE103 | 14 chapters | 🟨 |
| B2-ARCHLAB | CSE204 | 10 chapters, no lab component | 🟨 |
| B3-DB | CSE302 | Syllabus and lab server written 2026-12-10; lectures in progress | 🔨 |
| B3-OS | CSE401 | 12 lectures, 7 labs with graders, 6 sheets, project, exam | ✅ 2026-11-30 |
| B3-SEC | CSE403 | 13 chapters (crypto-heavy) | 🟨 |
| B3-AN | — | Gap | ⬜ |
| B4-NET | CSE402 | Single page + `22_DevOps` networking chapters | 🟥 |
| B4-TCS | CSE303 | 11 chapters | 🟨 |
| B4-PROB | CSE203 | 12 chapters | 🟨 |
| B4-SEM | — | Gap | ⬜ |
| B5-NUM | CSE304 | 12 chapters | 🟨 |
| B5-PRAK | CSE801 | Capstone chapters (partial fit) | 🟨 |
| B5-ELEC-OOD | CSE301 | Wrapper over `06_OOP_Design` | 🟧 |
| B5-ELEC-IR | CSE404 | 8 chapters | 🟨 |
| B5-ELEC-HCI | CSE802 | Chapters | 🟨 |
| B5-ELEC-COMP | CSE701 | 10 chapters | 🟨 |
| B-SOFTSKILLS | CSE803 | Chapters | 🟨 |
| B6-THESIS | — (CSE801 partial) | Gap | ⬜ |
| M1-RM | — | Gap | ⬜ |
| M1-AI | CSE703 | Wrapper (ML only) | ⬜ |
| M1-SEC | — | Gap (builds on B3-SEC) | ⬜ |
| M1-AALG | CSE704 | 9 chapters | 🟨 |
| M1-NET | — | Gap (builds on B4-NET) | ⬜ |
| MS-SWTECH | CSE701 + others | Partial material | ⬜ |
| MS-DSYS | CSE702 | 9 chapters + `22_DevOps` 24–35 | 🟨 |
| MS-DATA | — | Partial material in `25_Python_ML_DL_NLP` | ⬜ |
| MS-TCS | — | Partial (CSE303, CSE704, CSE403) | ⬜ |
| M4-THESIS | — | Gap | ⬜ |
| TRK-PLATFORM | CSE603 + `22_DevOps` | Large, partly verified; course structure missing | 🟨 |
| TRK-SDET | `21_SDET_Playwright_Automation` | Large, graded labs exist | 🟨 |
| TRK-BACKEND | CSE601, 602, 604 + `07_Modern_Java` | Wrappers over chapters | 🟧 |
| TRK-FRONTEND | CSE501–504 + `15`–`19` | Wrappers over chapters | 🟧 |
| TRK-MOBILE | `23_Mobile_Dev_And_Testing` | Chapters (owned by another session) | 🟨 |
| TRK-ML-ENG | `25_Python_ML_DL_NLP` | Partial | ⬜ |
