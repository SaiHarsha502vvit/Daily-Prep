# Course Authoring Guide

How to write a course artifact (lecture, lab, exercise sheet, project, exam) so it meets the course definition of done (D016 in `00_CONTEXT/DECISIONS.md`). The reference implementation is the B3-OS pilot: **match these three files in structure, depth and voice** before writing anything else:

- Lecture: `_Curriculum/S04/CSE401_Operating_Systems/lectures/L04_Mutual_Exclusion_And_Locks.md`
- Lab with grader: `_Curriculum/S04/CSE401_Operating_Systems/labs/LAB2_Races_And_Locks.md` and `labs/lab2/`
- Exercise sheet: `_Curriculum/S04/CSE401_Operating_Systems/exercises/SHEET2_Threads_And_Locks.md`

## File layout inside a course folder

| Artifact | Path |
| --- | --- |
| Syllabus | `README.md` (only the coordinator edits it) |
| Lecture N | `lectures/L0N_Title_In_Words.md` (two digits: `L01`…`L12`) |
| Lab N | `labs/LABN_Title.md` plus a folder `labs/labN/` holding every script, the starter `labN_student.py` and the grader `check_labN.py` |
| Exercise sheet N | `exercises/SHEETN_Title.md` |
| Project | `project/PROJECT_Title.md` and `project/RUBRIC.md` (plus a `project/files/` folder if it ships starter code) |
| Exam | `exam/EXAM.md` (questions, grading criteria, model answers) |
| Superseded material | `reference/` |

## Rules for every artifact

1. **Derive before you name.** Open with the problem, show why the obvious approach fails (ideally by running it), and arrive at the mechanism as the fix.
2. **Every number comes from running code.** Show the command and its real output; state the environment once in a "Verified on" row. If something cannot be run here (needs root, other hardware, a cloud account), write **not verified here** and do not invent output.
3. **Every Mermaid diagram is followed by `**How to read this diagram.**`**: what it shows, the flow in order, the one thing to notice. Quote labels that contain parentheses, colons or semicolons; never use `end` or `Loop` as node ids.
4. **Books: chapter numbers and titles only**, taken from a list someone verified against the book's own table of contents (for OS: OSTEP v1.10 titles in the B3-OS syllabus). Do not describe what a chapter contains unless you fetched and read it.
5. **Tools: only what is already installed.** Never download, install or extract packages; if a lab needs a tool, the lab page names it and the learner installs it.
6. **Reuse before writing.** If an existing repo chapter covers an outcome, link to the exact section (with its `#anchor`) instead of copying it, and write new text only for what is missing.
7. **Voice: a friend who is also a good teacher.** Talk to one reader ("you"), in plain words and short sentences, without losing any depth. Never a diary ("I ran", "in my sandbox"). In practice:
   - Open every section with a small concrete situation or question the reader can picture, before any definition.
   - Say the idea in everyday words first, then give it its technical name, then the precise statement or proof.
   - Follow one small example with real values step by step; do not jump over a step because it is "obvious".
   - Ask the reader to guess before you show a result, and name the wrong guess most people make and why it is tempting.
   - Use at most one analogy per idea, and say where it stops being true.
   - After a hard passage, add one sentence starting **In short:** that a tired reader could remember.
   - No slang, no jokes at the reader's expense, no "simply", "obviously" or "trivially", no praise and no filler: friendly means clear and patient, not chatty.
   **The model page is [L01 of the databases course](../S03/CSE302_Databases_And_SQL/lectures/L01_Relational_Model_And_Algebra.md). Every idea gets its own section, and every section follows the same steps:**
   1. **The situation**: something ordinary that somebody wants to do, with the real data in view.
   2. **Before**: show the table, the memory, the files or the code as it is now. Real values, few enough to take in at a glance.
   3. **Do it**, one visible step at a time. No step is skipped because it is "clear".
   4. **After**: show the same picture again, with what changed marked.
   5. **What happened?** in plain words, and only now **the name** for it, in bold.
   6. **Why it matters, or why it works**: "the actual problem is not … but …". The proof comes here, with the idea in words first and one step per line.
   7. **A comparison from everyday life**, if it fits, and where it stops fitting.
   8. **What people mix up**, and how to tell the two apart.
   Then, after a group of ideas: a table that puts them side by side, and **In short** in a few lines. When a fix is introduced, **repeat the same experiment with the fix**, so that the reader sees the difference.
   **Never pack several new ideas into one paragraph.** If a paragraph introduces more than one term in bold, split it. Raw program output is evidence, not explanation: turn it into a table the reader can read, and keep the command so that it can be repeated.
8. **Save early.** Save the file as soon as its outline exists and re-save after every section; usage limits stop agents mid-task and only saved work survives.

## The lesson standard

Every lesson must also meet [LEARNING_DOC_STANDARD.md](LEARNING_DOC_STANDARD.md), the standard the owner of this repository set on 2026-12-11. Rule 7 says how one section is written; the standard says what the whole page must contain. Where the two overlap, the stricter one counts. In this repository its parts have fixed names, so that a reader finds them on every page:

| Part of the page | Name to use | What goes in |
| --- | --- | --- |
| Header table | **Why this matters** | one or two sentences with the real problem |
| Header table | **What you can do afterwards** | abilities somebody could watch (explain, trace, calculate, predict, diagnose) |
| Header table | **Time and route** | core path, deep dives and practice, each with minutes, naming the sections |
| Header table | **Verified on** | versions, and which examples were run |
| Before section 1 | `## Before you start` | the two to five earlier ideas this page really uses, each with a one-line reminder and a link |
| Before section 1 | `## The big picture` | five to eight plain sentences, one map (Mermaid, with labelled arrows and "How to read this diagram"), where this fits, and the questions the page answers |
| Where it applies | `Deep dive` in the heading | proofs, edge cases and history that a first reader may skip; the core path must make sense without them |
| After the lesson | `## Common misconceptions` | the tempting wrong idea, and what is true |
| After the lesson | `## Key terms` | one line each, with the section that teaches it |
| After the lesson | `## Self-test` | six to eight questions from recall to transfer, at least one aimed at a misconception, answers with reasons in one `<details>` block |

Further points that are easy to forget: say what a teaching model leaves out (for example "counts page reads, ignores the processor and the cache"); put the assumption beside the formula; introduce the symbols in a small table when there are more than three; recompute worked numbers by hand, because program output does not prove an explanation; label output that was not run as *illustrative*.

**Do not fill in a form.** A part that teaches nothing on this page (a history section, a decision table, a deep dive) is left out. The recap must not repeat the lesson. A page that fails a critical check is marked **Draft / Needs review**, never finished.

`python tools/lesson_gate.py PAGE.md` finds parts that are missing. It cannot tell whether an explanation is good or true; that is the job of the second reader.

## Lecture

- Header table: learning outcomes (observable verbs: derive, compute, prove, choose, explain why), prerequisites (programme IDs or lecture numbers), reading, time, verified-on.
- Length follows clarity: usually 5,000–9,000 words, divided into parts that fit one sitting each. Never shorten by skipping steps or by merging ideas; remove repetition and side topics instead. Beyond about 9,000 words, split the lecture.
- Numbered sections; 2–4 explained diagrams; 2–3 `🔬 **Section Challenge — topic**` blocks, each with `**Challenge N (Type):**` questions and `<details><summary>Answer</summary>` worked answers specific to the section (numbering continues through the lecture).
- A "what goes wrong in practice" table (symptom, cause, how to find it, fix), a short summary, a "Next" line and the reading list.

## Lab

- Header table: goal, outcomes tested, time, environment, files, **graded by** (the exact check command and the line it must print), verified-on.
- Setup, then numbered steps; each step has a command, an **expected output** block, and a **check** the learner can apply. Include at least one "predict, then run" step.
- A graded task the learner implements in `labN_student.py`, checked by `check_labN.py`, which prints one `[PASS]`/`[FAIL]` line per check, then `RESULT: ALL PASS` or `RESULT: SOME FAILED`, and exits 0 or 1.
- **The grader must be tested three ways before the lab counts:** the empty starter fails; a plausible wrong implementation fails; the reference solution passes. Any timing threshold must also pass under `taskset -c 0,1` (two cores). Record these results in the lab page.
- The reference solution goes in a `<details>` block at the end, with a short explanation of why it is correct.
- Questions for the learner's notes, and clean-up commands.

## Exercise sheet

- 7–10 exercises, ordered ★ warm-up, ★★ core, ★★★ exam-level, each tagged with the learning outcome it tests.
- A worked solution for every exercise in a `<details>` block, followed by **Grading** notes: what earns full, partial and no credit.
- Any answer obtained by enumeration or computation must have been checked by running code.

## Project and exam

- Project: goal, deliverables, milestones with hours, acceptance criteria that can be checked (ideally by a provided script), the failure modes a reviewer will probe, and a rubric mapped to the learning outcomes.
- Exam: the duration the course syllabus states (it follows the model module, for example 90 minutes for B2-ADS as in TUM IN0007; 120 minutes when the syllabus names none); questions cover every learning outcome; each question has points, grading criteria and a model answer in `<details>`.

## Checks before handing back

```bash
cd tools/mermaid-check && node check.mjs ../../<course folder>     # 0 failed, 0 without an explanation
python tools/check_md_links.py <course folder>                       # relative links and #anchors resolve
python tools/lesson_gate.py <lecture page>                           # every part of the lesson standard is there
python3 labs/labN/check_labN.py labs/labN/labN_student.py            # the starter must FAIL
```

Plus: fences and `<details>` balanced in every file, word count of each lecture, and the three grader results.
