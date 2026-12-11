> [Programme](../../PROGRAMME.md) · Term B2 · [Programming prerequisite](../../S01/CSE102_Programming_Fundamentals/README.md)

# B2-SE. Introduction to software engineering

| | |
| --- | --- |
| **Programme ID** | B2-SE (course folder CSE205) |
| **Model** | TUM IN0006, [Introduction to Software Engineering](https://dse.in.tum.de/teaching/eist-26/), a six-credit module with lectures, tutorials and programming homework. This adaptation follows one lifecycle through a local Java application. For the service, deployment and monitoring extension, use TRK-BACKEND and TRK-PLATFORM in the programme. |
| **Prerequisites** | B1-PROG. You should be able to read a Java method, write a test fixture and run the booking CLI from the terminal. |
| **Environment** | JDK 21, Python 3.10 or later, and Git for the collaboration unit. |
| **Status** | Meets the repository course standard. Labs and project checked on Windows 11 with Java 21.0.7, Python 3.13 and Git. |

In B1-PROG you made a program work. Here you change a working program while protecting its callers. Follow one change from the requirement through implementation, review, and release evidence. The same habits apply when you own production code, test infrastructure, or a delivery pipeline.

## Outcomes

1. Turn a request into a behavioural contract with observable acceptance cases.
2. Model state and component boundaries. Explain what a caller must know and what the implementation keeps private.
3. Design tests at an appropriate boundary and diagnose a regression with evidence.
4. Use Git to produce and review a focused change that another engineer can reproduce.
5. Establish a repeatable build and release check. Explain how to recognise a failure and restore a known good version.
6. Evaluate a design trade-off against requirements, test results and maintenance cost.

## Course sequence

Use each unit in the same order. First predict the worked example, then trace the tutorial problem on paper, then do the lab before opening its reference. The hours are a self-study budget. Use extra time to implement and review a fresh variant.

| Weeks | Unit | Material and assessed work | Hours |
| --- | --- | --- | ---: |
| 1–2 | Requirements and compatibility | [L01](lectures/L01_Requirements_And_Compatibility.md) and [Lab 1](labs/LAB1_Change_A_CLI_Without_Breaking_Callers.md). Add a summary mode and verify the default invocation. | 18 |
| 3–5 | Model behaviour and design interfaces | [L02](lectures/L02_Model_And_Separate_Behaviour.md) and [Lab 2](labs/LAB2_Separate_Decisions_From_Report_Output.md). Trace valid and invalid transitions, then separate the report from its rendering. | 28 |
| 6–8 | Design tests around contract boundaries | [L03](lectures/L03_Test_Boundaries_And_Regression.md), [Lab 3](labs/LAB3_Choose_And_Check_Test_Boundaries.md) and [Sheet 1](exercises/SHEET1_Contracts_Models_And_Checks.md). Explain why an assertion catches a failure at a particular boundary. | 30 |
| 9–10 | Version control and review | [L04](lectures/L04_Git_And_Review_Evidence.md) and [Lab 4](labs/LAB4_Review_A_Staged_Change.md). Review the staged change and give the author an input that reproduces your finding. | 18 |
| 11–13 | Build, release and maintenance | [L05](lectures/L05_Build_Release_And_Recovery.md), [Lab 5](labs/LAB5_Verify_A_Release_Candidate.md) and [Sheet 2](exercises/SHEET2_Review_And_Release_Evidence.md). Run a release gate on the actual archive and recover a known working release. | 30 |
| 14–15 | Project and written assessment | [Change project](project/PROJECT_Release_A_Compatible_Change.md), [rubric](project/RUBRIC.md) and [90-minute final exam](exam/EXAM.md). Make a compatible addition and defend the design with evidence. | 56 |

## Assessment plan

Lab and homework evidence counts for 30%, a change project for 30%, and the written exam for 40%. A working SDET can use Lab 1 as a first skill check. To pass that check, implement a feature that satisfies both the new and existing contracts and explain which assertions would fail on the original version.

| Work | Outcomes | Evidence |
| --- | --- | --- |
| Labs and homework | 1–5 | Stated contract, decision trace, assertions and reviewed diff alongside observed output. |
| Project | 1–6 | Compatible Java change, accepted JAR, regression evidence and a release record. |
| Exam | 1–6 | Written contracts, state traces, test boundaries, review evidence and trade-offs, scored with model answers. |

## Readings

- Review [B1-PROG classes and invariants](../../S01/CSE102_Programming_Fundamentals/lectures/L04_Classes_Invariants_And_Interfaces.md) for L02. Use [Testing Fundamentals](../../../13_Developer_Essentials/06_Testing_Fundamentals.md) to compare unit and integration observations in L03.
- For L04 read chapter 2, *Git Basics*, especially *Recording Changes to the Repository*, in [Pro Git, second edition](https://git-scm.com/book/en/v2). Follow the index diagram in L04 with your own two-line change.
- For L05 read *Main Operation Modes* and *Operation Modifiers Valid Only in Create and Update Modes* in the [JDK 21 jar manual](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jar.html). Use [CI/CD Pipelines](../../../13_Developer_Essentials/04_CICD_Pipelines.md) when transferring the same gate to a shared pipeline.

## Verification

The Lab 1 checker passed the release baseline checks and summary mode, and rejected the unchanged and quiet-by-default versions. Lab 2 passed the old CLI contract and report checks. A mutable report passed the CLI check and failed the report check. The incorrect line-number version failed both in Lab 3. Lab 4 reproduced the committed, staged and working-tree snapshots in a temporary local repo. Lab 5 ran the packaged candidate, detected a missing manifest entry point, and reran the earlier archive. The [project checker](project/check_project.py) ran the reference patch and rejected both the version without the JSON feature and a version with an incorrect count.
