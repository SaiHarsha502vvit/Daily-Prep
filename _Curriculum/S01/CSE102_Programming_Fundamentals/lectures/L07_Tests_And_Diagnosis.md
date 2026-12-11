> [B1-PROG syllabus](../README.md) · [L06](L06_Files_Parsing_And_Exceptions.md) · [Lab 7](../labs/LAB7_Write_A_Test_That_Catches_A_Bug.md)

# L07. Design a test that distinguishes correct and wrong code

| | |
| --- | --- |
| **Why this matters** | A buggy booking method can pass an empty-queue test. Choose fixtures that exercise the business rule and reject a plausible wrong result. |
| **What you can do afterwards** | Derive an expected result before running a test. Choose boundary and state cases. Locate the first failing assertion and verify that a change fixes the defect. |
| **Time and route** | 60 minutes to trace the fixtures, then Lab 7 and the project. |
| **Verified on** | JDK 21.0.7 and Python 3.13.14 on Windows 11. |

## Before you start

[L02](L02_Decisions_Loops_And_Methods.md) shows a booking loop. Its rule only accepts a positive quantity at most equal to the remaining seats. The method returns the count left after the full batch.

## The big picture

A test is a calculation and comparison made repeatable. Its inputs come from the behaviour you want to check. Its expected result comes from the requirement, or a simpler calculation you trust. Run the implementation and compare its result with that expectation. When the two differ, use a trace to find the first state that disagrees. Keep a test for the input after the repair so the same defect can be caught again.

```mermaid
flowchart LR
    R["Business rule"] --> E["Expected result"]
    I["Same test input"] --> E
    I --> A["Actual program result"]
    E --> C["Compare and diagnose"]
    A --> C
```

**How to read this diagram.** The test input goes to two paths. One path uses the specification to find the expected result. The other runs the code. The comparison is useful because those paths can disagree.

## 1. Choose a test where a mistake changes the output

The venue has four seats. Start by checking an empty queue. Expected result four. A correct booking policy returns four. A broken policy that ignores every request also returns four. This test checks one outcome and says nothing about whether a booking ever succeeds.

| Capacity and requests | Expected result | Plausible wrong rule | Wrong result |
| --- | --- | --- | --- |
| `4`, `[4]` | `0` | Uses `<` at the exact-fit boundary | `4` |
| `4`, `[-2]` | `4` | Accepts nonpositive quantities | `6` |
| `3`, `[4, 3]` | `0` | Stops after the first refused request | `3` |

Keep the original empty-queue test, but add all three kinds of cases. Each new case answers a distinct question. Checking only the exact fit would fail to expose a policy that stops after a refusal.

<details><summary>Predict whether an oversized request is sufficient to detect early stopping</summary>

Capacity three and requests `[4]` should leave three. The broken method that stops on a refusal also leaves three. Add a later valid request so that continuing has an observable effect.

</details>

## 2. Read the assertion before changing the program

A test reports `refusal then purchase expected 0 but got 3` for capacity three and requests `[4, 3]`.

| Step | Expected count | Count if the loop ends on refusal |
| --- | --- | --- |
| Before processing | 3 | 3 |
| Refuse 4 | 3 | 3 |
| Accept 3 | 0 | Iteration does not run |

The refusal is correct in both traces. The difference is whether the next iteration runs. Inspect the control flow on refusal. Fix that branch, then re-run the tests for empty, exact and negative inputs. The changed behaviour must keep the other requirements intact.

<details><summary>Predict why checking the actual result twice gives weak evidence</summary>

If you calculate `expected` by calling the same implementation again, both calls can return the same wrong answer. Use a value derived on paper or a separately implemented, trustworthy calculation.

</details>

## Common misconceptions

- A test run that passes once gives evidence for the specific fixtures it executed.
- Executing every line does not show that assertions would catch incorrect results. Change the code on purpose to see whether each test notices.
- A test that always fails catches a wrong implementation for the wrong reason. Run it against a known correct implementation as well.

## Key terms

- **Fixture** is the input and setup for a test.
- **Assertion** compares an observation with an expected property.
- **Regression test** would fail if a previously repaired defect returned.
- **Mutation** is one intentional change used to see whether a test detects a plausible defect.

## The lesson on one page

Derive expected output independently. Pick one case for the normal path, one for equality at a boundary, and one for invalid input or a meaningful sequence. Run the tests against code known to satisfy the specification and against a plausible wrong implementation. Use the first differing step to investigate a failure.

## Self-test

Predict each answer before reading the solution.

1. Why does the empty queue not detect a loop that never runs?
2. What catches a strict comparison at a capacity boundary?
3. Why should `[4, 3]` with capacity three leave zero?
4. What changed if a negative request increases availability?
5. When do you keep a test after fixing a defect?
6. What happens if a test fails against a correct implementation?

<details><summary>Worked answers</summary>

1. The declared result for empty input is the initial count, so ignoring requests happens to be right for that input.
2. A request whose quantity equals the seats remaining.
3. The first request is refused and processing continues. The second exactly fits.
4. The code accepted a negative quantity and subtracted it, which increased the count.
5. Keep it when it catches the specific defect and describes a valid requirement.
6. Check the fixture, expectation and test logic before using that test to grade a wrong implementation.

</details>

**Next:** write assertions in [Lab 7](../labs/LAB7_Write_A_Test_That_Catches_A_Bug.md). Apply the same approach to your own program in the [booking batch project](../project/PROJECT_Booking_Batch_CLI.md).
