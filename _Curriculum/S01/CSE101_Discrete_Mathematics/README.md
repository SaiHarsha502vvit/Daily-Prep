# CSE101: Discrete Mathematics

> [Semester 1](../README.md) | [Chapter 01](01_Propositional_Logic.md) | [Lab 1](labs/LAB1_Truth_Tables_And_Quantifiers.md) | [Homework 1](exercises/SHEET1_Logic_And_Quantifiers.md) | [Portfolio](portfolio/README.md) | [Final exam](exam/final_exam.md)

| | |
| --- | --- |
| **What you can do afterwards** | (1) Translate a claim into logic, and negate it. (2) Choose a proof method, write the proof, and find the hole in a wrong one. (3) Work with sets, relations and functions. (4) Count without missing or repeating a case. (5) Prove facts about graphs and Boolean functions. (6) Say whether a program run proves a claim or only supports it. |
| **Time** | 16 weeks, about 8 hours a week |
| **Before you start** | School algebra: solving for x, powers, logarithms. The labs need basic Python from week 1 on: functions, loops, lists and sets. [Programming Fundamentals](../CSE102_Programming_Fundamentals/README.md) runs in the same semester. |
| **Status** | Complete. 12 chapters, 5 graded labs, 5 graded homework sheets, a proof portfolio with a rubric, and a final exam with model answers. |
| **Check everything** | `python verify_course.py` in this folder. The last line must be `RESULT: ALL PASS`. |

## Why you need this course

You write code, and you say things about it: "this loop always ends", "two users can never get the same id", "this query finds every late order". This course gives you the tools to prove such a sentence or to find the case that breaks it.

Later courses use it all the time. [Data Structures](../../S02/CSE201_Data_Structures/README.md) proves that a *balanced* search tree has height O(log n), and that needs induction. [Databases](../../S03/CSE302_Databases_And_SQL/README.md) treats tables as relations. Probability starts with counting.

The first four weeks are abstract. If you feel lost in week 2, that is normal. Work with small examples on paper, and do not skip ahead.

## How to work through one week

1. Read the chapter with pen and paper. At each "Predict first", write your answer down before you read on.
2. Do the practice problems of the chapter. Open a solution only after a real attempt.
3. Do the self-test on the next day, without the page.
4. When a unit is finished, do its lab and then its homework sheet. Grade the sheet with the notes in the solutions.
5. Keep a list of your own errors. Before the exam, this list is worth more than the chapters.

## Plan

| Week | Read | Do |
| --- | --- | --- |
| 1 | [01 Propositional logic](01_Propositional_Logic.md) | [Lab 1](labs/LAB1_Truth_Tables_And_Quantifiers.md), steps 1 and 2 |
| 2 | [02 Predicate logic and quantifiers](02_Predicate_Logic_Quantifiers.md) | Lab 1, steps 3 and 4. [Homework 1](exercises/SHEET1_Logic_And_Quantifiers.md) |
| 3 | [03 Proof techniques](03_Proof_Techniques.md) | [Lab 2](labs/LAB2_Proof_Or_Finite_Check.md), steps 1 and 2 |
| 4 | [04 Induction](04_Induction_Variants.md) | Lab 2, steps 3 and 4. [Homework 2](exercises/SHEET2_Proof_And_Induction.md) |
| 5 | [05 Sets](05_Sets_Operations.md) | [Portfolio](portfolio/README.md), slots 1 and 2 |
| 6 | [06 Relations](06_Relations_Properties.md) | [Lab 3](labs/LAB3_Relations_And_Functions.md), steps 1 to 3 |
| 7 | [07 Functions](07_Functions_Properties.md) | Lab 3, step 4. [Homework 3](exercises/SHEET3_Sets_Relations_Functions.md) |
| 8 | [08 Counting](08_Counting_Combinatorics.md) | [Lab 4](labs/LAB4_Counting_Pigeonhole_Recurrences.md), step 1. Portfolio, slots 3 and 4 |
| 9 | [09 Pigeonhole principle](09_Pigeonhole_Principle.md) | Lab 4, steps 2 and 3 |
| 10 | [10 Recurrences](10_Recurrence_Relations.md) | Lab 4, step 4. [Homework 4](exercises/SHEET4_Counting_Pigeonhole_Recurrences.md) |
| 11 | [11 Graphs](11_Graph_Theory_Foundations.md): definitions and degree | Portfolio, slots 5 and 6 |
| 12 | Chapter 11: connectivity and trees | Portfolio, slots 7 and 8 |
| 13 | Chapter 11: bipartite graphs, Euler, Hamilton, topological order | [Lab 5](labs/LAB5_Graphs_And_Boolean_Functions.md), steps 1 to 3 |
| 14 | Chapter 11: planar graphs and colouring | Portfolio, slots 9 and 10 |
| 15 | [12 Boolean algebra and circuits](12_Boolean_Algebra_Circuits.md) | Lab 5, step 4. [Homework 5](exercises/SHEET5_Graphs_And_Boolean_Algebra.md) |
| 16 | Your list of errors | Finish the portfolio. [Final exam](exam/final_exam.md) |

## Reading

The chapters here are enough to pass. A second explanation by another author often helps, and both of these books are free.

**Main book:** Oscar Levin, *Discrete Mathematics: An Open Introduction*, 4th edition ([contents](https://discrete.openmathbooks.org/dmoi4/dmoi4.html), licence CC BY-NC-SA 4.0).

| Week | Section |
| --- | --- |
| 1 | [1.1 Mathematical Statements](https://discrete.openmathbooks.org/dmoi4/sec_logic-statements.html), [1.2 Implications](https://discrete.openmathbooks.org/dmoi4/sec_logic-implications.html) |
| 2 | [1.3 Rules of Logic](https://discrete.openmathbooks.org/dmoi4/sec_logic-rules.html), and the part "Quantifiers and Predicates" of 1.1 |
| 3 | [1.4 Proofs](https://discrete.openmathbooks.org/dmoi4/sec_logic-proofs.html) |
| 4 | [4.5 Proof by Induction](https://discrete.openmathbooks.org/dmoi4/sec_seq-induction.html), [4.6 Strong Induction](https://discrete.openmathbooks.org/dmoi4/sec_seq-strong-induction.html) |
| 5 | [5.1 Sets](https://discrete.openmathbooks.org/dmoi4/sec_structures-sets.html) |
| 6 | [2.6 Relations and Graphs](https://discrete.openmathbooks.org/dmoi4/sec_gt-relations.html) |
| 7 | [5.2 Functions](https://discrete.openmathbooks.org/dmoi4/sec_structures-functions.html) |
| 8 | [3.4 Combinations and Permutations](https://discrete.openmathbooks.org/dmoi4/sec_counting-combperm.html), [3.5 Counting Multisets](https://discrete.openmathbooks.org/dmoi4/sec_counting-multisets.html), [3.6 Combinatorial Proofs](https://discrete.openmathbooks.org/dmoi4/sec_comb-proofs.html) |
| 9 | No section of its own in this book. Use Chapter 09 here. |
| 10 | [4.4 Exponential Sequences](https://discrete.openmathbooks.org/dmoi4/sec_seq-exponential.html), with the part "The Characteristic Root Technique" |
| 11, 12 | [2.1 Problems and Definitions](https://discrete.openmathbooks.org/dmoi4/sec_gt-intro.html), [2.2 Trees](https://discrete.openmathbooks.org/dmoi4/sec_trees.html) |
| 13 | [2.4 Euler Trails and Circuits](https://discrete.openmathbooks.org/dmoi4/sec_gt-paths.html) |
| 14 | [2.3 Planar Graphs](https://discrete.openmathbooks.org/dmoi4/sec_gt-planar.html), [2.5 Coloring](https://discrete.openmathbooks.org/dmoi4/sec_coloring.html) |
| 15 | Not in this book. Use Chapter 12 here. |

**If you want more depth:** Lehman, Leighton and Meyer, *Mathematics for Computer Science*, the book of the MIT course 6.042J ([reading list, Spring 2015](https://ocw.mit.edu/courses/6-042j-mathematics-for-computer-science-spring-2015/pages/readings/)). Its first unit, Proofs, uses chapters 1 to 7. Unit 2, Structures, uses chapters 8, 9 and 11. Unit 3, Counting, uses chapters 13 and 14.

Both pages were opened on 2026-12-11. The section titles of the main book come from its contents page. The MIT page shows chapter numbers without titles, so this list gives only units for that book.

## What counts for your result

| Part | Weight | You pass it with |
| --- | --- | --- |
| Labs 1 to 5 | 15 % | all five graders print `RESULT: ALL PASS` |
| Homework 1 to 5 | 20 % | 20 of 40 points on at least four sheets |
| Proof portfolio | 25 % | 60 of 100 points, no proof below 4 points, at least three claims from computer science |
| Final exam | 40 % | 50 of 100 points |

You pass the course if you pass all four parts.

## Three questions to warm up

These three questions were answered wrongly or incompletely in an earlier version of this page. Try them before you open the answers.

### 1. What is left of this condition?

Simplify (P → Q) ∧ (¬P → Q).

<details>
<summary>Answer</summary>

| P | Q | P → Q | ¬P → Q | both |
| --- | --- | --- | --- | --- |
| F | F | T | F | F |
| F | T | T | T | T |
| T | F | F | T | F |
| T | T | T | T | T |

The last column is the same as Q in all four rows. So the formula is equivalent to **Q**. In words: if Q follows from P and also from not P, then Q holds anyway. The table has every case, so it is a proof.

</details>

### 2. What does "access denied" tell you?

```java
if (user.isAdmin()) { allowAccess(); }
```

Access was denied. Is it certain that this user is not an admin? Which fact about the program do you need: "this is the only way to get access", or "every admin who comes here gets access"?

<details>
<summary>Answer</summary>

You need the second fact, the rule *admin → access*. Its contrapositive is *no access → not admin*. The rule holds if the code reached this line, `allowAccess()` finished without an error, and nothing took the access away later.

"This is the only way to get access" is a different fact: *access → admin*. It does not help here. Counterexample: an admin was refused because the program crashed before this line. Then it is still true that only admins get access. But access was denied, and the user *is* an admin.

| Fact that holds | Access denied: "not an admin"? | Access given: "an admin"? |
| --- | --- | --- |
| only the rule: admin → access | **certain** (contrapositive) | not certain |
| only "the only way": access → admin | not certain | **certain** |
| both | certain | certain |

</details>

### 3. 300 devices, 256 addresses. How many collide at least?

<details>
<summary>Answer</summary>

The question has three meanings, and each has its own answer.

| Precise question | At least | Why not fewer | A distribution that reaches it |
| --- | --- | --- | --- |
| How many devices has the fullest address? | **2** | with at most 1 per address there is room for only 256 | 44 addresses with 2 devices, 212 with 1 |
| How many devices arrive at an address that is already used? | **44** | at most 256 devices can be the first on their address | the same one |
| How many devices share their address with another device? | **45** | at most 255 addresses can have exactly one device, because 256 of them would be only 256 devices | 1 address with 45 devices, 255 with 1 |

Check the sums: 44 · 2 + 212 = 300 and 45 + 255 = 300. The proof for all numbers is in [Chapter 09](09_Pigeonhole_Principle.md#one-english-question-three-mathematical-questions). In a real network with 256 addresses, two are normally reserved. With 254 the answers are 2, 46 and 47.

"At least 2" does not mean that 2 devices collide in practice. The principle gives the smallest possible number. It does not give the expected one.

</details>

## Two facts that the labs and later courses use

**Database example.** Take any finite table of users and define the predicate “this user's age is known and greater than 18.” The query `SELECT * FROM users WHERE age > 18` returns the rows that satisfy it. Wrap that query in `SELECT EXISTS (...)` to ask whether at least one matching row exists. To ask whether every user satisfies the predicate, use `SELECT NOT EXISTS (SELECT 1 FROM users WHERE (age > 18) IS NOT TRUE)`. A row with a missing age is a counterexample under this definition. On an empty table the existential query is false and the universal query is true.

**A birthday question.** "What's the chance at least two people in a class of 30 share a birthday?" Under independent, uniform birthdays over 365 days, subtract the probability of all distinct birthdays from one. It is about 70.63%. The pigeonhole principle alone gives no guarantee for 30 people.

## Finite check or proof?

Every page of this course keeps these apart:

| What was done | What it shows |
| --- | --- |
| All cases of a finite question were examined, such as all 8 rows of a table | A proof, if the program is right |
| One case breaks a claim about all cases | The claim is refuted |
| Many cases of an infinite question were examined | Evidence. The proof has to come from the text. |

The scripts in this folder belong to the first two rows or say "evidence only". They cannot check whether a written proof is right. Somebody has to read it.

## Files

| Part | Where | What checks it |
| --- | --- | --- |
| Chapters | `01_…md` to `12_…md` | [`check_claims.py`](labs/audit/check_claims.py): 29 statements of the old text. [`check_chapters.py`](labs/audit/check_chapters.py): theorems on all small cases, numbers of the practice problems |
| Labs | [`labs/`](labs/LAB1_Truth_Tables_And_Quantifiers.md), one folder `labN/` each | a grader per lab, 66 wrong solutions in `labN/mutants/` that it must reject |
| Homework | [`exercises/`](exercises/SHEET1_Logic_And_Quantifiers.md) | [`check_sheets.py`](exercises/check_sheets.py): the answers on the sheets |
| Portfolio, the project of this course | [`portfolio/`](portfolio/README.md) | [`test_claims.py`](portfolio/test_claims.py) searches for counterexamples. The rubric judges the proofs. |
| Exam | [`exam/`](exam/final_exam.md) | [`check_exam.py`](exam/check_exam.py): the numbers in the model answers |
| All checks | [`verify_course.py`](verify_course.py) | `python verify_course.py` |
| How the course was built | [`decisions.tsv`](decisions.tsv) | the main decisions, with evidence and result |

## Where you meet this again

| Topic | In this repository |
| --- | --- |
| Induction and loop invariants | `03_Algorithms/A1_Correctness_Proofs.md`, `02_Data_Structures/A1_DS_Correctness_Invariants.md` |
| Recurrences and the Master Theorem | `03_Algorithms/A2_Complexity_FirstPrinciples.md`, `03_Algorithms/04a_DP_Internals.md` |
| Lower bounds | `03_Algorithms/A3_Lower_Bounds_And_NP.md` |
| Relations, functions and normal forms | `08_SQL/03_DDL_Creating_Structure.md`, `08_SQL/10_Normalization.md` |
| Sets and joins | `08_SQL/07_JOINs_Complete.md` |
| Graph algorithms | `03_Algorithms/05c_Graphs_Fundamentals.md` |
| A project that uses your proofs | [DSA Toolkit](../../../00_CURRICULUM/PROJECTS/CAP01_DSA_Toolkit.md) |

Not covered here: generating functions, and probability beyond equally likely cases.

## Record of this revision (2026-12-11)

**What changed**

- All 12 chapters were checked in order. Wrong statements were corrected, and proofs were added where the text only claimed something. Examples: "no divisor below √n means prime" (9 is a counterexample), "50 % collisions at √m keys" (it is about 39 %), and the running time of a recursive function mixed up with the value it returns.
- Each chapter got practice problems with a changed assumption, key terms, a self-test and a one-page summary.
- The three questions above were decided with a table, a counterexample and a construction.
- New: five labs with graders, five homework sheets, the portfolio, the final exam and the check scripts.

**What was verified** (Python 3.13, Java 1.8.0, Windows 11)

| Check | Result |
| --- | --- |
| `python verify_course.py` | `RESULT: ALL PASS` |
| Labs | 5 empty starters fail, 5 reference solutions pass, 66 of 66 wrong solutions fail. A reviewer's own five solutions, written without the reference, pass as well. |
| Homework and exam | 35 exercises and 8 questions recomputed. In each of the 36 bold answers that contain a number, the last digit was changed in a copy. The scripts noticed all 36 changes. |
| `python tools/check_md_links.py` on this folder | `0 broken link(s)` |
| Mermaid diagrams | 12 of 12 render |
| `tools/lesson_gate.py` on the 12 chapters | all `ok` |
| Reading | The written proofs were read by the author (Claude Code, Opus model) and then by two separate reviewers (Claude Sonnet). A third one solved the labs and the exam. They reported 36 points. All were checked and corrected. |

**What is still open**

- No person has worked through the course yet. The times in the plan are estimates.
- No program checks the written proofs. If you find a gap in one, that is a real find.
- Portfolio claims 2a, 5a and 6a replaced older ones after the last review. Only the author has read their checklists.
- The scripts ran on Windows only, and `NearIntDemo.java` on Java 8 only.
- Some older sections of the chapters are longer and less direct than the new ones.
- Generating functions are not covered.
