> [B2-SE syllabus](../README.md) · [L01](L01_Requirements_And_Compatibility.md) · [Lab 2](../labs/LAB2_Separate_Decisions_From_Report_Output.md)

# L02. Separate booking decisions from the report format

| | |
| --- | --- |
| **Why this matters** | The same batch must produce detailed or summary output while making identical decisions. A pure calculation lets you check both without reading the terminal. |
| **What you can do afterwards** | Model state transitions, identify component inputs and outputs, and refactor formatting out of a calculation while preserving callers. |
| **Time and route** | 90 minutes for the model and examples, then Lab 2. |
| **Verified on** | JDK 21.0.7 and Python 3.13.14 on Windows 11. The linked lab checks the model and the CLI. |

## Before you start

[L01](L01_Requirements_And_Compatibility.md) defines detailed and summary-only invocations. They share the rules for capacity, repeated IDs, and invalid input. [B1-PROG classes](../../../S01/CSE102_Programming_Fundamentals/lectures/L04_Classes_Invariants_And_Interfaces.md) explains protecting state with a small interface.

## The big picture

Read the file and flags at the edge of the program. Give the calculation a capacity and a list of physical lines. Each physical line either changes the booking state or leaves it intact. The calculation returns a report containing facts such as a decision and a remaining count. The renderer decides which of those facts to show. A test can inspect the report directly, then use a smaller set of CLI checks to verify the rendered output.

```mermaid
flowchart LR
    A["CLI and file input"] -->|capacity and lines| B["Analyze booking batch"]
    B -->|report values| C["Render detailed or summary output"]
    B -->|report values| D["Check decisions and counts directly"]
```

**How to read this diagram.** Only the first box opens a file. The analysis produces values that either a renderer or a test can consume. Keep the choice of display format outside the analysis.

## 1. State the transitions

Fill in the decisions for capacity two and input `A,3`, a blank line, `A,1`, and `B,2`. The first ID is syntactically valid even though its quantity will not fit. Its second occurrence should therefore be invalid.

| Physical line | Decision | Remaining afterward | IDs seen afterward |
| --- | --- | --- | --- |
| `A,3` | Refused | 2 | A |
| Blank | No decision row | 2 | A |
| `A,1` | Invalid duplicate | 2 | A |
| `B,2` | Accepted | 0 | A, B |

The report can store a row with `lineNumber`, `id`, `status` and `remaining`. A blank line produces no row and still advances the physical line number. You can then describe the rules without relying on punctuation from a terminal printout.

<details><summary>Predict the state after a malformed ID and a valid retry</summary>

Use `B,0` followed by `B,2` when two seats remain. The first is invalid and does not consume the ID. The second is accepted. A refused but valid request is different because it already consumed its ID.

</details>

## 2. Test the boundary you add

Take `analyze(2, lines)` as a named seam. It returns a report without opening files or writing to stdout. Test three distinct properties instead of parsing its display text.

| Property | Test idea |
| --- | --- |
| Decisions carry physical line numbers | In the earlier fixture the accepted decision belongs to line four. |
| Caller receives a stable snapshot | A second call creates its own report and does not mutate the first report's rows. |
| Rendering does not change booking rules | The original CLI still passes the checker from B1-PROG, and both modes still agree on the summary. |

This is a refactor when the public output stays the same. It also makes a future JSON report cheaper to add. The trade-off is that the analysis now keeps its rows until rendering. That is reasonable for these small input files. For workloads too large to retain, revisit the boundary and test a streamed output design.

<details><summary>Predict what happens if the report returns a mutable shared list</summary>

A caller could add or delete rows after the summary was calculated. Counts and decisions can then disagree. Copy the row list for the returned report and do not expose mutable row fields.

</details>

## Common misconceptions

- Extracting `analyze` does not make the CLI tests obsolete. File opening, argument parsing and output still need coverage at the process boundary.
- A domain state change can happen during a refusal. In this example a valid refused request enters the seen-ID set even though it leaves the remaining count unchanged.

## Key terms

- **Transition** is the new state reached after an input and its decision.
- **Pure calculation** returns a result from its inputs without an external effect such as a file write or a change to shared state.
- **Snapshot** is a returned value that preserves the state captured at a specific point.
- **Refactor** changes structure while preserving externally observable behaviour.

## The lesson on one page

Name the state, inputs and permitted transitions. Expose the computed facts at one testable boundary. Let the renderer decide how to display them. Re-run the CLI tests after extraction to prove the original callers still work.

## Self-test

Predict the answers before revealing them.

1. Does a blank line create a report row?
2. Does a syntactically valid but refused request consume its ID?
3. What would a pure analyzer take as input instead of a `Path`?
4. Where should `"ERROR line "` be formed?
5. Why is a test on the report alone insufficient?
6. Why might retaining all report rows become a poor design on much larger files?

<details><summary>Worked answers</summary>

1. No. It advances the physical line number and otherwise does nothing.
2. Yes. Another valid occurrence with that ID is invalid.
3. The already read lines and the initial capacity.
4. In the renderer that turns facts into text.
5. It never exercises CLI inputs, reading files, output streams or process exit codes.
6. Memory grows with the number of decisions retained. Measure that cost before switching to streaming.

</details>

**Next:** extract a report while preserving both CLI modes in [Lab 2](../labs/LAB2_Separate_Decisions_From_Report_Output.md).
