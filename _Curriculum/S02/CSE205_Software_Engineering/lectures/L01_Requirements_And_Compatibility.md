> [B2-SE syllabus](../README.md) · [Lab 1](../labs/LAB1_Change_A_CLI_Without_Breaking_Callers.md)

# L01. Make a small change with a testable contract

| | |
| --- | --- |
| **Why this matters** | A caller needs summary-only output from a working program. Existing callers still read the detailed output and depend on stable errors and exit statuses. |
| **What you can do afterwards** | Identify the public behaviour of a CLI. Turn an ambiguous request into acceptance cases. Separate a feature check from a compatibility check. |
| **Time and route** | 75 minutes for the requirement and trace, then Lab 1. |
| **Verified on** | JDK 21.0.7 and Python 3.13.14 on Windows 11. The lab checks the two invocation modes. |

## Before you start

Run the [B1-PROG booking project checker](../../../S01/CSE102_Programming_Fundamentals/project/PROJECT_Booking_Batch_CLI.md). Recall why [B1-PROG L07](../../../S01/CSE102_Programming_Fundamentals/lectures/L07_Tests_And_Diagnosis.md) expects a useful test to distinguish correct code from a plausible wrong version.

## The big picture

Start with what the caller observes. The booking CLI reads a file and prints a detailed report plus one summary. The new caller wants only the summary. Decide how the caller asks for the new mode. Trace one file through both modes and agree on the lines and exit status each must yield. Run the existing checker as evidence that the prior workflow still works.

```mermaid
flowchart LR
    A["Caller request"] --> B["Public contract"]
    B --> C["Old and new invocation fixtures"]
    C --> D["Small implementation change"]
    D --> E["Feature and compatibility results"]
```

**How to read this diagram.** Each arrow supplies evidence for the next decision. The old invocation fixtures preserve an existing contract. The new fixtures explain what the change has to accomplish.

## 1. Ask what the caller really needs

The request says “make the report shorter.” There are at least two meanings. An operator may want fewer lines on every run. An automated caller may want a new invocable mode to parse one line without changing other callers. Here the detailed report is already used by other tools. Add `--summary-only` as a separate invocation, with the existing invocation unchanged.

| Decision | Existing mode | New mode |
| --- | --- | --- |
| Command | `BatchCli CAPACITY FILE` | `BatchCli --summary-only CAPACITY FILE` |
| Result calculation | Apply the booking and validation rules. | Apply the same rules to the same input. |
| Output | One line per nonblank input, then the summary. | Exactly one summary line. |
| Command or file error | Message on stderr, exit 2 and no report. | Same error behaviour. |

<details><summary>Predict what happens to invalid lines in summary mode</summary>

They still count as invalid. The tool omits the per-line `ERROR` text but includes the tally on its summary line.

</details>

## 2. Walk one input through both modes

Start with four seats and a file containing `A,3`, `B,2`, and `A,1`. Work through the counts before changing your program.

| Input | Decision | Remaining | Accepted | Refused | Invalid |
| --- | --- | --- | --- | --- | --- | --- |
| `A,3` | Accept | 1 | 1 | 0 | 0 |
| `B,2` | Refuse | 1 | 1 | 1 | 0 |
| `A,1` | Invalid because A was seen | 1 | 1 | 1 | 1 |

The final line in both modes is `remaining=1 accepted=1 refused=1 invalid=1`. The detailed mode has three more output lines. This distinction lets you keep one calculation and change which lines you emit. If the calculation were copied into a second mode, a later fix to duplicate handling could easily reach only one path.

<details><summary>Predict how an unreadable file differs from an invalid row</summary>

The tool cannot produce a reliable report from an unreadable file. It exits 2, writes the error to stderr and leaves stdout empty. An invalid row in a readable file is part of a successful run and contributes to the invalid tally.

</details>

## 3. Design the two checks

Feature tests verify the new path. Run the summary invocation with invalid and refused rows and compare the exact output. A compatibility check runs the existing B1-PROG contract unchanged. A beginner-friendly repair parses the option next to the other arguments and passes a Boolean controlling per-row output. A later design unit can consider returning an independent report object before rendering it.

Think through two wrong solutions. One prints the summary and the old details, so a test that checks only for text containing `remaining=` would pass it. Another suppresses the old details as well, so the new mode passes but old callers break. The checker compares exact output for both modes to tell these implementations apart.

## Common misconceptions

- A flag that switches output format does not change the booking rules.
- A passing feature check alone leaves the default contract untested.
- A requirement that says “shorter” needs a definition of what remains, what disappears, and when that change applies.

## Key terms

- **Contract** is the observable behaviour a caller can depend on.
- **Acceptance case** pairs an input and expected result to check one requirement.
- **Compatibility** preserves behaviour for supported existing callers.
- **Regression** is a behaviour that used to work and fails after the change.

## The lesson on one page

Name the existing and new callers. Give each an invocation, observable results, and error cases. Trace both with identical data. Run the old and new checks independently and keep one source for the booking rules.

## Self-test

Predict what each caller observes before opening the answers.

1. Which output stream must be empty when the file is unreadable?
2. Does an invalid row disappear from the summary tally?
3. Can a new feature test detect the default mode accidentally changing?
4. Why is searching for `remaining=` too weak for the summary-only check?
5. What should happen if the flag is present but the file argument is missing?
6. Which rule should you avoid implementing separately in both modes?

<details><summary>Worked answers</summary>

1. Standard output. The error belongs on standard error.
2. No. An invalid row still contributes to `invalid`.
3. Only if the suite also exercises the existing default invocation.
4. The required line could appear alongside unwanted detail. Compare the complete output.
5. Report a usage error and exit 2.
6. The booking decisions and tally rules. Both modes should use the same calculation.

</details>

**Next:** add the flag and run both contracts in [Lab 1](../labs/LAB1_Change_A_CLI_Without_Breaking_Callers.md).
