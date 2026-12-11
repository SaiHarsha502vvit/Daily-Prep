> [B2-SE syllabus](../README.md) · [Lab 5](../labs/LAB5_Verify_A_Release_Candidate.md)

# L05. Verify an artifact before promoting it

| | |
| --- | --- |
| **Why this matters** | Passing tests against source is insufficient if the program packaged for release behaves differently. |
| **What you can do afterwards** | Describe a repeatable qualifying build, check a packaged application with a smoke test, and explain version-based recovery. |
| **Time and route** | 75 minutes for the sequence, then Lab 5 and the change project. |
| **Verified on** | JDK 21.0.7, Python 3.13.14 and Git on Windows 11 as used by the linked exercise. |

## Before you start

[L03](L03_Test_Boundaries_And_Regression.md) distinguishes unit and process checks. [L04](L04_Git_And_Review_Evidence.md) explains which source changes belong to a snapshot.

## The big picture

A release candidate starts from a named source snapshot. Compile it in a clean output directory and run the checks. Package the resulting classes, then run the exact artifact the next operator would use. A failure in any required step prevents promotion. Keeping the previous verified artifact gives the operator a concrete version to restore if a new release fails.

```mermaid
flowchart LR
    A["Identified source"] --> B
    B["Build and test"] --> C
    C["Package one artifact"] --> D
    D["Smoke check that artifact"]
```

**How to read this diagram.** Each step uses the result of the previous successful step. A failed step stops promotion. The final test starts the packaged artifact instead of running classes from the source working directory.

## 1. Bind the evidence to a candidate

You build a Java archive for the booking utility. The same terminal session also contains compiled classes from last week's version. If you test those classes and package today's classes, the test result says nothing about today's archive. Build in a fresh directory and give the package a unique version name.

| Stage | Input | Evidence |
| --- | --- | --- |
| Compile | Candidate source and a named JDK | Compilation exit code and clean output directory |
| Verify | Candidate code | Compatibility and feature results |
| Package | Candidate class files | Named runnable JAR |
| Smoke-test | The runnable JAR | Its output, stderr and status on one representative input |

<details><summary>Predict what happens if the archive has no main class in its manifest</summary>

It can still contain valid compiled Java classes. Starting it with `java -jar` fails because the launcher does not know the entry point. A smoke test of the actual archive exposes the problem.

</details>

## 2. Decide what to do when the candidate fails

The compatibility checker passes against the source class, but the archive fails to start. Do not treat the source check as evidence that packaging succeeded. Inspect the package's entry point and rebuilt files. Release the same artifact that passes the new smoke test, and retain the earlier verified artifact for recovery.

| Observation | Decision |
| --- | --- |
| A required check fails before packaging | Stop. Fix the candidate and start again from the new source. |
| The verified source has a broken archive | Rebuild the package and repeat the artifact check. |
| A deployed version regresses and state is compatible with the previous version | Restore the earlier verified artifact and repeat the smoke test. |

Rolling back a program will not reverse an incompatible data change. For persistent data, plan and test compatibility separately. This lab uses files as inputs and produces no persisted booking state.

<details><summary>Predict whether you should rebuild a previous release during an incident</summary>

Prefer the retained previously verified artifact when its environment and state still fit. A rebuild can pick up different tools or dependencies. Re-run the smoke check after restoration.

</details>

See the [JDK 21 jar command](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jar.html) for archive creation and entry-point options.

## Common misconceptions

A green compile does not prove the archive can start. A passing candidate is tied to the artifact and environment that were actually checked.

## Key terms

- Release candidate is a build being considered for distribution.
- Smoke test checks that a packaged artifact starts and performs a representative operation.
- Rollback restores a previously working version or state.

## The lesson on one page

Use a clean destination, check the candidate, package it, and test the package by its intended entry point. Block promotion after a failure and record which known-good build is available for recovery.

## Self-test

Predict each answer before opening the solution.

1. Which build would you package after compiling in a clean folder?
2. What does a smoke test run?
3. What must happen when a compatibility check fails?
4. Why name the artifact version?
5. Does restoring older code always restore older data?
6. What distinguishes an archive-entry-point failure from a Java compilation failure?

<details><summary>Worked answers</summary>

1. The candidate class files just produced in that folder.
2. The runnable artifact using the entry point operators will use.
3. Stop the candidate from being promoted.
4. It identifies which build the test evidence and recovery procedure apply to.
5. No. Database changes require their own compatibility or recovery plan.
6. The classes compiled, but launching the package through its specified entry point fails.

</details>

**Next:** verify your prediction in [Lab 5](../labs/LAB5_Verify_A_Release_Candidate.md).
