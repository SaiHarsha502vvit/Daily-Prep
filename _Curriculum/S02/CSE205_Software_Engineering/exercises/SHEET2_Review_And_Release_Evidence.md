> [B2-SE syllabus](../README.md) · [Git and review](../lectures/L04_Git_And_Review_Evidence.md) · [Release](../lectures/L05_Build_Release_And_Recovery.md)

# Sheet 2. Review, release and recovery evidence

Write a command or a checkable outcome whenever it can replace a general instruction.

## 1. Identify staged and working content

HEAD has `mode=detailed`. You stage an addition `json=experimental`, then edit that line in the working file to `json=stable`. What does each diff show and what would the next plain commit record?

<details><summary>Worked answer and grading</summary>

The cached diff adds `json=experimental`. The worktree diff replaces experimental with stable. A plain commit records the staged experimental value. Award one point per correct comparison and one for the commit.

</details>

## 2. Give a useful review comment

Suggested comment: “This code is bad.” Rewrite it to explain a regression when the new JSON flag also changes the default output.

<details><summary>Worked answer and grading</summary>

“This branch changes the default report to JSON. The existing shell caller expects the detailed text. Run `BatchCli 4 batch.txt` with `A,3`; it should print `A ACCEPTED 1` followed by the text summary. Please apply JSON rendering only when the new flag is set.” Award one point each for the line or behaviour, affected caller, reproducible input, expected output and requested change.

</details>

## 3. Decide what to package

Tests just passed against an old output directory. A developer has edited the source and compiled some classes into a new directory. Can you promote the new archive based on the old run? Describe the smallest verified sequence.

<details><summary>Worked answer and grading</summary>

The evidence belongs to the old build. Compile the chosen source in a clean directory, run the candidate's checks, package those classes, and smoke-test that exact archive. Award one point for each named dependency between steps.

</details>

## 4. Locate a failure at the entry point

All source tests pass, but `java -jar` cannot start the package. Name one likely difference between the two tests and one check you would add.

<details><summary>Worked answer and grading</summary>

The archive may lack its main-class manifest entry, while source tests used a class directly. Add `java -jar` with a real local fixture and check exit status and output. Award two points for the difference, and two for the precise command and observation.

</details>

## 5. Compare release and recovery evidence

One note identifies the previous JAR by version and shows a verified smoke command. Another says “build yesterday's code again.” Which is stronger recovery evidence and what assumption must still hold?

<details><summary>Worked answer and grading</summary>

The named verified JAR is stronger because you can run the specific artifact that passed. The current environment and data must still be compatible. Re-run the smoke command after restoration. Award two points for artifact identity, one for the compatibility assumption and one for the recovery check.

</details>

## 6. Choose a fixture for JSON types

A Java implementation emits `"accepted":"1"`. A client expects an integer. Give an assertion stronger than checking that the text contains `accepted`.

<details><summary>Worked answer and grading</summary>

Parse the single stdout line as JSON. Verify the exact required key set, then assert that `accepted` is an integer and equals the hand-calculated count. Also check exit status and stderr for that run. Award one point for parsing, two for checking value and type, and one for checking the contract's other observations.

</details>

## 7. Predict the impact of an incompatible change

The new JAR writes a persistent format that the previous JAR cannot read. Explain why retaining the old artifact alone is insufficient. Name one way to lower the recovery risk before release.

<details><summary>Worked answer and grading</summary>

Restoring the code would leave new-format data that the old code cannot read. Use a staged format change where both versions understand the shared representation, or prepare and verify a data migration and recovery procedure against a copy. Award two points for the code/data distinction and two for a plausible verified recovery design.

</details>
