> [Programme](../../PROGRAMME.md) · Term B1 · [Previous course page](reference/previous_CSE102_wrapper_2026-12.md)

# B1-PROG. Introduction to programming with Java

| | |
| --- | --- |
| **Programme ID** | B1-PROG (course folder CSE102) |
| **Prerequisites** | None. You need a terminal and a text editor. |
| **Environment** | JDK 21. Run `javac -version` and `java -version` in the same terminal before Lab 1. |
| **Status** | ✅ Meets the course standard. The [verification](#verification) records the checked lessons, labs and assessments. |

You will start by writing a program small enough to trace on paper. By the end, you will be able to take a short requirement, turn it into methods and data types, and show that your program behaves correctly for examples you did not write it around.

## Outcomes

1. Compile, run and inspect a Java program. Trace expressions, branches and loops. Tell a source error, a runtime error and a wrong result apart.
2. Break a requirement into methods with inputs, return values and preconditions. Explain what changes when you assign or pass a reference.
3. Use arrays, strings, lists, sets and maps to represent data. Explain why you chose a representation.
4. Model a small domain with classes, constructors and interfaces. Enforce object invariants and separate calculations from input and output.
5. Read and validate input, handle expected errors, and make output reproducible. Use the library to close files on both success and failure.
6. Design tests for normal, boundary and invalid inputs. Use a failing test to locate a defect, then make a small, verified repair.

## Course sequence

Use two kinds of practice each week. Work through the lecture with the example values in front of you, then close it and attempt a new programming task from the brief. Use the old chapters when the syllabus links to them for further reading.

| Weeks | Unit | What you build or prove | Material |
| --- | --- | --- | --- |
| 1 | Source, values and expressions | A program that reports the number of usable seats and complete groups. Explain an exact fit, a compiler error and an arithmetic error. | [L01](lectures/L01_Source_Values_And_Expressions.md), [Lab 1](labs/LAB1_Compile_Trace_And_Check.md), [Sheet 1](exercises/SHEET1_Values_And_Expressions.md) |
| 2–3 | Conditions, loops and methods | A booking policy that checks requests and calculates the remaining seats. Trace each state change. | [L02](lectures/L02_Decisions_Loops_And_Methods.md), [Lab 2 and exercises](labs/LAB2_Evaluate_Booking_Requests.md) |
| 4–5 | Arrays, strings and references | A search and copy routine for seat labels. Trace aliasing and mutation. | [L03](lectures/L03_Arrays_Strings_And_References.md), [Lab 3](labs/LAB3_Search_And_Copy_Seat_Labels.md) |
| 6–7 | Classes and interfaces | A booking object that keeps its state valid and a method that accepts interchangeable price policies. | [L04](lectures/L04_Classes_Invariants_And_Interfaces.md), [Lab 4](labs/LAB4_Keep_Inventory_Valid.md) |
| 8–9 | Collections and generics | A report that groups seat requests, detects duplicate codes and gives a predictable output order. | [L05](lectures/L05_Collections_And_Generics.md), [Lab 5](labs/LAB5_Count_And_Deduplicate.md) |
| 10–11 | Files and errors | An importer that reports the physical line number of invalid input and distinguishes parsing from I/O failures. | [L06](lectures/L06_Files_Parsing_And_Exceptions.md), [Lab 6](labs/LAB6_Import_Request_Quantities.md) |
| 12–13 | Testing and debugging | A suite that catches three different booking-policy defects. | [L07](lectures/L07_Tests_And_Diagnosis.md), [Lab 7](labs/LAB7_Write_A_Test_That_Catches_A_Bug.md), [Sheet 2](exercises/SHEET2_State_And_Boundaries.md) |
| 14–15 | Project and exam | An independent command-line program with a test report and a written assessment with worked answers. | [Project](project/PROJECT_Booking_Batch_CLI.md), [exam](exam/EXAM.md) |

## Assessment

| Part | Weight | Evidence |
| --- | --- | --- |
| Labs and homework | 35% | The solution passes the grader and you can justify the expected results for a new case. |
| Project | 35% | Code built from the [brief](project/PROJECT_Booking_Batch_CLI.md), reproducible tests, and a short design review using the [rubric](project/RUBRIC.md). |
| Exam | 30% | A [90-minute written assessment](exam/EXAM.md) with tracing, diagnosis, and design questions, worked answers, and grading guidance. |

## Reading references

- Java Language Specification, Java SE 21, [Chapter 4 Types, Values, and Variables](https://docs.oracle.com/javase/specs/jls/se21/html/jls-4.html), [Chapter 8 Classes](https://docs.oracle.com/javase/specs/jls/se21/html/jls-8.html), [Chapter 14 Blocks and Statements](https://docs.oracle.com/javase/specs/jls/se21/html/jls-14.html), and [Chapter 15 Expressions](https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html).
- [Modern Java](../../../07_Modern_Java/00_INDEX.md) is a library of deeper Java material. JavaScript and TypeScript are introduced in the industry route when you need to write automation clients or browser tests.

## Verification

Windows 11, JDK 21.0.7 and Python 3.13.14. All seven lesson structure checks and seven diagram renders passed. Every lab checker accepted its reference and rejected its starter and a wrong solution. The project checker passed on the reference CLI and rejected a version that refused exact fits. The exam checker reproduced the expression, reference and collection traces. Course links resolve.
