> [B2-SE syllabus](../README.md) · [Lab 3](../labs/LAB3_Choose_And_Check_Test_Boundaries.md)

# L03. Place a test where it can see the failure

| | |
| --- | --- |
| **Why this matters** | A process test can pass while callers of a newly extracted Java method can still mutate its result. |
| **What you can do afterwards** | Choose between unit and process tests, identify each test's evidence, and explain which bug a fixture can distinguish. |
| **Time and route** | 75 minutes for the examples, then Lab 3. |
| **Verified on** | JDK 21.0.7, Python 3.13.14 and Git on Windows 11 as used by the linked exercise. |

## Before you start

[L02](L02_Model_And_Separate_Behaviour.md) separates the CLI and report analyzer. Each boundary gives a different set of observations.

## The big picture

A unit test checks a component through the interface its caller uses. A process test runs the command and observes its output and exit status. Start with the behaviour you want to protect and ask where a failure becomes visible. Put the test there. Then use a smaller number of higher-level cases to verify that components agree at their boundaries.

```mermaid
flowchart LR
    A["Expected behaviour"] --> B
    B["Test at a callable boundary"] --> C
    C["Observed evidence"] --> D
    D["Targeted diagnosis"]
```

**How to read this diagram.** Begin with a rule. The boundary determines what the test can observe, and the observation tells you where to investigate.

## 1. Run the same input at two boundaries

The input is capacity three and physical lines `A,4`, blank, and `B,3`. At the analysis boundary, the report has two outcomes and the second is an acceptance on line three. At the process boundary, the caller receives lines of text. Both checks start with the same rule and look for different evidence.

| Check | What it observes | Example that can fail |
| --- | --- | --- |
| Call `BatchCli.analyze` | Status, count and physical line in a Java object | The accepted record says line two because the blank was omitted from numbering |
| Run the default CLI | Row messages and final summary | The renderer suppresses detail |
| Run the summary CLI | One output line and exit status | The renderer retains per-row output by mistake |

If the format does not print the line number of an accepted request, the CLI may still pass when the accepted outcome carries a wrong line number. An analyzer unit test can exercise that property directly.

<details><summary>Predict which test sees a mutable outcome list</summary>

The unit test sees it by trying to mutate the returned list. The process tests never receive a list. They only see the rendered strings.

</details>

## 2. Prove a proposed test can distinguish a defect

In Lab 2, replace the immutable list snapshot with the working list. The input values and original rendering stay the same.

| Run | Predicted outcome | Reason |
| --- | --- | --- |
| CLI check on correct code | Pass | All externally printed output agrees. |
| CLI check on mutable report | Pass | The command itself never edits the returned list. |
| Unit check on correct code | Pass | The attempted list change is rejected. |
| Unit check on mutable report | Fail | The attempted change succeeds and the assertion exposes it. |

Test doubles can stand in for a dependency when the real component is slow or hard to control. Here the analyzer has no file dependency. Pass a list directly. Use real temporary files in the CLI test to keep the boundary check honest.

<details><summary>Predict which test should observe a missing file</summary>

The CLI check should assert the exact stderr message and status 2. A test that calls the analyzer directly has bypassed file opening.

</details>

## Common misconceptions

A test at a wider boundary observes more components at once, but may hide details that the public output does not print. Use observed behaviour to choose the boundary.

## Key terms

- Unit test exercises one component through its interface.
- Process test invokes the executable and observes output and exit status.
- Test double supplies a controlled implementation of a dependency.

## The lesson on one page

Name the invariant, locate the boundary that exposes violations, and choose a distinguishing fixture. Preserve the process checks for the behaviour that only callers of the executable can observe.

## Self-test

Predict each answer before opening the solution.

1. What does a unit check receive from the analyzer?
2. Where should you test a missing input file?
3. How do you detect hidden mutable state?
4. Why test a correct implementation before a wrong one?
5. Does one useful unit test make CLI tests redundant?
6. What fixture catches counting outcomes instead of physical lines?

<details><summary>Worked answers</summary>

1. A report object with outcomes and counts.
2. At the CLI or file-reading boundary.
3. Make a controlled change to the value exposed to a caller or run independent cases, then check that previous results remain unchanged.
4. A failing test on correct code cannot distinguish the intended defect.
5. No. They exercise different interfaces.
6. A blank line before a later outcome and an assertion for that later physical line.

</details>

**Next:** verify your prediction in [Lab 3](../labs/LAB3_Choose_And_Check_Test_Boundaries.md).
