# Agent Start Sequence — Lean

This repo is the source of truth. Treat it as a living technical curriculum.

> **Single spine (D015, 2026-11-29).** The reading order of the whole repository is [`PROGRAMME.md`](PROGRAMME.md): a BSc modelled on TUM B.Sc. Informatik (terms B1–B6), an MSc modelled on KTH TCSCM (M1–M4), industry tracks (TRK-*) and a practice layer. Learners enter at [`../START_HERE.md`](../START_HERE.md). Every Markdown file is assigned one course and role in `00_CURRICULUM/audit/file_roles.csv` (regenerate with `python tools/map_roles.py`). A course is finished only when it meets the course definition of done (D016); measure status against that, never by line count.
>
> `00_CURRICULUM/` (the older week-by-week scheduler) and `01_Getting_Started/` are kept as reference, not as reading paths. Course folders `S01`–`S08` keep their names until each course is rebuilt; the programme page, not the folder name, decides the order.

## Find the course and its folders

1. Open the [programme](PROGRAMME.md) and identify the course or industry track by ID. The B1–B6 and M1–M4 labels give the study order. The S01–S08 folder numbers are storage paths.
2. Follow the programme link to the syllabus. Check prerequisites, assessment and the verification notes for the specific lesson or lab.
3. Use the [folder map](01_FILE_MAP.md) for index links, the [file-role CSV](../00_CURRICULUM/audit/file_roles.csv) to find mapped files, and the [folder repair plan](04_FOLDER_REPAIR_PLAN.md) for unresolved work.

## Key Folders

- `01_Getting_Started` — Onboarding, study plans, repo usage
- `02_Data_Structures` — DS internals, variants, production use
- `03_Algorithms` — Sorting, recursion, DP, graphs, greedy
- `04_Patterns_Templates` — Patterns, templates, constraint triggers
- `05_Problem_Solving` — Problems by pattern and topic
- `06_OOP_Design` — OOP, SOLID, design patterns, LLD, system design
- `07_Modern_Java` — Java, JVM, Spring Boot, JPA, security, testing
- `08_SQL` — Joins, windows, CTEs, indexes, analytics, internals
- `09_Career_Reference` — Career guides, behavioral prep, projects
- `10_Enterprise_Systems` — ERP, DDD, finance/order/inventory
- `12_Daily_Practice` — Daily practice plans and problem drills
- `13_Developer_Essentials` — Git, Docker, CI/CD, networking, concurrency
- `14_Mental_Models` — Thinking frameworks, pattern triggers
- `15_React_Frontend` — React, hooks, state, architecture
- `16_JavaScript` — JS language, runtime, browser APIs, async
- `17_TypeScript` — TS type system, generics, practical typing
- `18_CSS_Complete` — CSS layout, architecture, responsive design
- `19_Frontend_Integration` — Browser debugging, build tools, a11y, performance
- `20_Interview_Mastery` — Interview synthesis, problems, scripts
- `25_Python_ML_DL_NLP` — Python, ML, DL, NLP, LLM/RAG, MLOps
- `22_DevOps` — Linux, Docker, Kubernetes, CI/CD, SRE
- `21_SDET_Playwright_Automation` — Playwright + SDET: stage folders, `labs/` (graded hands-on), `framework/`, `challenges/`, `career/`; start at its `README.md`
- `23_Mobile_Dev_And_Testing`, `24_Advanced_API_Testing`, `26_Weekend_SDET_Track` — see each folder's README

See [Known issues](02_KNOWN_ISSUES.md) for current verification and maintenance commands.

## Editing Rules

- Preserve existing content unless the user explicitly asks to remove it.
- Prefer appending or refining over deleting; avoid cross-domain contamination.
- Keep section challenges local to the topic.
- Diagrams are Mermaid (with a "How to read this diagram" note) and tabular data is a Markdown table; see `D014` in `00_CONTEXT/DECISIONS.md`. Open follow-ups are listed in the latest `CHANGE_JOURNAL.md` entry.
- DSA: constraint-first. SQL: SQL-first. Java/Spring: Java-first. Frontend: frontend-first.

## Context Update Rule

After edits, update the folder's `CONTEXT.md` if its scope changed and `00_CONTEXT/DECISIONS.md` if a permanent rule was added. Record the change and what you verified in `00_CONTEXT/CHANGE_JOURNAL.md`. From the repository root, run these PowerShell commands.

```powershell
python tools/map_roles.py
powershell -NoProfile -ExecutionPolicy Bypass -File tools/update_context.ps1 -Mode update
powershell -NoProfile -ExecutionPolicy Bypass -File tools/update_context.ps1 -Mode check -StrictFences
```
