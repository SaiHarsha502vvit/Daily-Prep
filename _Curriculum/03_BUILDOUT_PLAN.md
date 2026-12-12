# Curriculum Build-Out — Plan, Standard and Honest Status

> **Baseline from 2026-11-29.** At the start of the rebuild, 15 of the 32 CSE course pages were wrappers and no course had been checked against the standard below. The table records later progress. Use the status alongside the lesson-level verification evidence when choosing material to study.

The reading order is [PROGRAMME.md](PROGRAMME.md). This page is for whoever is building: what "done" means, how a course is rebuilt, and where each course stands.

The [folder-by-folder repair plan](04_FOLDER_REPAIR_PLAN.md) records the audit and the [S01–S08 delivery queue](04_FOLDER_REPAIR_PLAN.md#course-folders-under-_curriculum). Use that queue for folder status and the programme for prerequisite order.

## Repair plan for the degree and industry tracks

The degree builds the ability to explain, implement and reason from first principles. The industry tracks apply that knowledge to building, testing, releasing and operating software. Use the existing programme and its prerequisites for both routes. Give each concept a primary lesson and link to it from applied labs and case studies.

### Initial audit, 2026-12-11

| Finding | Evidence and repair |
| --- | --- |
| Completion labels and lesson review measure different things | The programme records B2-ADS and B3-OS as meeting the course standard. The published [clarity tracker](CLARITY_PROGRESS.md) records 15 of 1,315 teaching pages reviewed under its later clarity process. Keep both measures and show what was verified for each lesson. Recheck linked material when it changes. |
| Course inventory and the working tree differ | The B3-DB programme row describes syllabus-stage work, but the folder already has 14 lecture pages, eight lab pages and six exercise sheets. The file-role CSV lacks the new B3-DB lectures and labs. Verify the project, exam and check scripts before promoting the course. |
| A named prerequisite is still a gap | TRK-SDET requires B2-SE, but the programme has no B2-SE course. Build an assessed foundation from the existing Git, design and testing material so a working SDET can demonstrate prior knowledge and proceed. |
| The SDET content has a bridge to software design, with delivery taught in a different stage | The [SDET-to-SDE bridge](../21_SDET_Playwright_Automation/08_SDET_to_SDE_Bridge/README.md) teaches CS, OOP and TypeScript. The [reliability stage](../21_SDET_Playwright_Automation/06_CI_CD_And_Reliability/README.md) teaches CI and test reliability. Connect them to writing an application and operating a release through one assessed project. |
| A legacy explanation contradicts its course material | The [SQL chapter's Reality Check](../08_SQL/08_Subqueries_CTEs.md#reality-check) claimed that `NOT IN` with a `NULL` returns false for all rows. For inputs `1` and `2` against `(1, NULL)`, the results are false and unknown respectively. `WHERE` keeps neither. Follow the comparisons before explaining the filter, then link to [B3-DB L02](S03/CSE302_Databases_And_SQL/lectures/L02_SQL_Queries_Joins_Grouping_And_NULL.md) for the full treatment. |
| Another high-impact claim needs review | [Enterprise distributed patterns](../10_Enterprise_Systems/09_Distributed_Patterns.md) uses 2PC to explain atomic updates to two rows in one database. Audit the section's claims about ordinary local transactions versus coordination across participants. Reuse B3-DB for local transaction mechanics and MS-DSYS for distributed commit. |
| Some navigation is broken below the entry points | The baseline link checker reported 190 failures across the repository, including Java chapter heading links. The sampled entry pages for the programme, databases, SDET, API testing, enterprise and DevOps passed. Inspect reported failures on active learning paths first and confirm anchor failures against rendered headings. |

### Order of work

| Order | Repair | Evidence required to move on |
| --- | --- | --- |
| 1 | Establish the baseline from the programme, file roles and clarity tracker. Review current work before editing. For each issue record the course ID, file and section, failing claim or missing prerequisite, learner impact, and a source or reproduction. | Each priority finding points to a concrete repair. Distinguish files that exist, material that was reviewed, and examples that ran. |
| 2 | Finish a vertical slice in B3-DB. Start with `NULL`, joins and transaction behaviour. Trace the same data through lecture, SQL lab and homework. Check the lab reference and wrong solutions, then review the project and exam that the syllabus promises. | Each worked result is reproducible. The learner can predict it, explain why it changes with a different input, and solve a fresh problem. Promote course status only after the full checklist below. |
| 3 | Fill the foundations that block the industry route. Assemble the B2-SE course from existing material and add a diagnostic for B1-PROG and B2-SE skills. Continue with the relevant B3-OS and B4-NET units before deployment and diagnosis. | The learner implements a small feature from a blank starting point, tests a boundary case, reads a failure trace and can explain the code. The syllabus links exact prerequisites and remedial exercises. |
| 4 | Build one enterprise project across TRK-BACKEND, TRK-SDET and TRK-PLATFORM. Use the order and inventory domain already in the repo. Start with a Java/Spring API and PostgreSQL, then add TypeScript/Playwright checks and deliver the same service through CI and containers. | One assessed project produces application code, meaningful tests, a repeatable deployment, and an incident report backed by logs and test results. |
| 5 | Expand by prerequisite cluster. Apply the same verification to the rest of the BSc, then the MSc core, specialisations and research projects as their prerequisites become ready. Repair remaining industry topics in the courses that own them. | Each BSc course has graded homework, runnable labs, a project and an exam. MSc work adds primary readings, proofs or reproducible experiments, comparisons between approaches, and a research or engineering report with stated limitations. |

### How to rewrite an explanation

1. Start with a question the learner can answer by the end. Use the smallest example that makes the problem visible.
2. Show the initial input and trace each decision or change in state. Introduce technical terms, notation and assumptions where they first matter.
3. State the precise rule. Change one input so the learner can predict what changes and see where the rule applies.
4. Check the result against a primary source or derivation and run the example in the named environment. For performance claims, include the relevant setup and observed plan or measurement.
5. Give the learner an independent task with a hint and a worked solution. In labs, run the checker against a reference and plausible wrong solutions. Have a reviewer read the explanation and attempt the prediction before revealing the result.

### Teaching and assessment by term

The bachelor’s uses the sequence in the [TUM study plan for summer semester 2026](https://www.cit.tum.de/cit/studium/studiengaenge/bachelor-informatik/studienplan/). Use the lecture to derive the rule, an *Übung* (tutorial) to apply it with guidance, a homework problem to transfer it to new inputs, and a lab or *Praktikum* to observe the result. Include proofs for mathematical claims and executed checks for software behaviour. Base the final assessment on the reference module where its format is published. The sequence from lecture to tutorial and programming homework is described in [TUM IN0006](https://dse.in.tum.de/teaching/eist-26/).

The master’s makes each assessment answer a stated outcome. Require learners to critique a source, state assumptions, defend their choice of method, and report what their evidence supports. Build from short exercises and seminar reviews to an independent project. Require a written and oral review of a peer’s work and a defence of the learner’s own thesis. These practices follow the published [KTH DA2210 course memo](https://www.kth.se/kurs-pm/DA2210/DA221020262-10137) and the [KTH DA231X degree project syllabus](https://www.kth.se/student/kurser/kurs/DA231X?l=en).

| Term | Evidence of progress |
| --- | --- |
| B1 | Write, test and explain a program from a specification. Prove a simple discrete claim and predict a machine-level trace before running it. |
| B2 | Derive time and space bounds, justify a program invariant, solve a matrix problem, inspect an architecture lab result and release a compatible change. |
| B3 | Explain a database and OS outcome using a trace. Derive a bound or limit in analysis and justify a defensive control against a stated threat. |
| B4 | Diagnose a request using observations at each network layer. Prove a language or probability result and present a critical reading in a seminar. |
| B5 | Measure numerical error, complete a team *Praktikum* with review evidence, and pass the assessments of the chosen electives. |
| B6 | Complete the remaining electives. Submit a bachelor’s thesis with a question, sources, method, evidence and discussion. |
| M1 | Critique a paper, model an AI problem, justify an advanced algorithm, and defend a networking or security design with evidence. |
| M2 | Complete the remaining common-core work and lay the foundations of a chosen specialisation through a proof, analysis or measured comparison. |
| M3 | Carry out a substantial investigation in the chosen specialisation. Review another report and submit a scoped thesis proposal. |
| M4 | Produce the independent degree project, share materials sufficient for checking its evidence, review a peer’s thesis, defend the work and revise the final report. |
| Industry tracks | Demonstrate the core workflow in the chosen track through code, checks, and a release or handoff with observable results. Connect backend, SDET and platform work through the shared service project below. |

Use each row to review the corresponding [programme courses](PROGRAMME.md). The recorded course status below remains the measure of what a learner can complete today.

### Enterprise project milestones

| Milestone | Independent work | Acceptance evidence |
| --- | --- | --- |
| Build | Turn order and stock requirements into an API contract and schema. Implement the service and migrations from a starter with the requirements and interfaces. | Unit and database integration tests show that stock cannot go negative and a retried request creates one order. Explain where each invariant is enforced. |
| Test | Write API and browser tests with isolated fixtures and assertions tied to business outcomes. | The suite passes on the correct app and catches seeded defects such as duplicate orders, stale status and incorrect totals. Explain why each assertion belongs at its test level. |
| Release and operate | Package the service, run the checks in CI, deploy to a local environment, and diagnose an injected application failure. | A versioned build, a repeatable deployment, a smoke test, a rollback or recovery drill, and a short incident report show what happened and how service was restored. |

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

## Recorded course status

| Programme ID | Course folder | Current form | Status |
| --- | --- | --- | --- |
| B1-PROG | CSE102 | Seven Java lessons and graded labs, two sheets, a command-line project and final exam | ✅ 2026-12-11 |
| B1-ARCH | CSE104 | Five lessons and checked labs, worked homework, processor-trace project and exam | ✅ 2026-12-11 |
| B1-DISC | CSE101 | 12 corrected chapters, five graded labs, worked homework, proof portfolio and exam | ✅ 2026-12-11 |
| B2-SE | CSE205 | Five lessons and checked labs, two worked sheets, compatible release project and final exam | ✅ 2026-12-11 |
| B2-ADS | CSE201 (CSE202 merged) | 13 lectures, 7 Java labs with graders and mutants, 7 sheets, project, exam | ✅ 2026-12-10 |
| B2-FPV | CSE206 | Five lessons and checked labs, two worked sheets, booking batch project and exam | ✅ Reviewed 2026-12-12 |
| B2-LA | CSE103 | 14 existing chapters, three checked labs, two worked sheets, a graded SVD image project, and a 90-minute exam with marking criteria. Duplicate guided pages are archived. | ✅ Assessed path complete 2026-12-12 |
| B2-ARCHLAB | CSE204 | Ten existing chapters, three checked labs, two worked sheets, a checked architecture timing-budget project, and a 90-minute final with marking criteria. | ✅ 2026-12-12 |
| B3-DB | CSE302 | 14 lectures, eight checked labs, six homework sheets, a ticket-office project and a final exam | ✅ 2026-12-11 |
| B3-OS | CSE401 | 12 lectures, 7 labs with graders, 6 sheets, project, exam. All 12 lectures passed the lesson gate and the final four lectures' demos were rerun in WSL. | ✅ Assessed path 2026-11-30. Lecture review 2026-12-12. |
| B3-SEC | CSE403 | 13 existing chapters. Chapter 13 now includes a checked authorization exercise. Audit the cryptography and identity chapters, then build defensive labs, worked sheets, a review project, and a marked exam. | 🟨 In development |
| B3-AN | — | Gap | ⬜ |
| B4-NET | CSE402 | Five lessons and checked labs, two worked sheets, an HTTPS release qualification project and a 90-minute exam | ✅ 2026-12-11 |
| B4-TCS | CSE303 | 11 chapters | 🟨 |
| B4-PROB | CSE203 | 12 existing chapters, two checked labs, two worked sheets, a calibration project, and a marked 90-minute exam. | ✅ 2026-12-12 |
| B4-SEM | — | Gap | ⬜ |
| B5-NUM | CSE304 | 12 chapters | 🟨 |
| B5-PRAK | CSE801 | Capstone chapters (partial fit) | 🟨 |
| B5-ELEC-OOD | CSE301 | Three checked Java labs, two worked sheets, a checked parking-lot capstone, and a marked 90-minute final. | 🔨 Assessments ready. Reading audit open. |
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
