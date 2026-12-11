> [B2-SE syllabus](../README.md) · [Sheet 1](../exercises/SHEET1_Contracts_Models_And_Checks.md) · [Sheet 2](../exercises/SHEET2_Review_And_Release_Evidence.md)

# B2-SE final exam

Allow 90 minutes, closed book. This paper has 90 points. Use small inputs and exact observations to justify a test. Apply the stated CLI contract for each question.

| Question | Syllabus outcomes | Points |
| --- | --- | --- |
| 1. Write a compatibility contract | 1 | 15 |
| 2. Model transitions and component boundaries | 2, 6 | 15 |
| 3. Design tests at two boundaries | 3 | 15 |
| 4. Inspect and review a change | 4, 6 | 15 |
| 5. Check a release and restore service | 5 | 15 |
| 6. Justify an engineering trade-off | 1, 3, 6 | 15 |

## 1. Contract for a new output mode (15 points)

A clinic's queue tool currently prints one row per event and a summary. Add a flag that prints just the summary. Specify the default and new invocation behaviour, what happens to an invalid but readable input row, and what happens when the input file cannot be opened. Give one case that detects silently changing the default.

<details><summary>Worked answer</summary>

The old invocation still prints every outcome row and the summary. The new `--summary-only` invocation uses the same decisions and prints only the summary. An invalid row contributes to the invalid count when the file is readable. An unreadable file produces the existing stderr message and nonzero exit status, with no report on stdout. For a file with one accepted request, run the old invocation and expect its acceptance line before the summary. That line disappears in the incorrect implementation that makes both modes quiet.

**Grading.** Four points for the two invocation contracts, three for invalid rows, four for stderr, stdout and exit status on a read failure, and four for the compatibility test with predicted output.

</details>

## 2. Explain state and boundaries (15 points)

With capacity four and requests `X,5`, blank, `X,1`, `Y,4`, give the physical line numbers, outcomes, and remaining counts. Then name the data your analyzer and renderer pass to each other. Explain one invariant and one trade-off of returning the complete report before writing it.

<details><summary>Worked answer</summary>

Line one refuses X and leaves four. Line two produces no outcome and leaves four. Line three is invalid because X has already appeared as a valid request. It leaves four. Line four accepts Y and leaves zero. The analyzer takes capacity and read lines and returns an immutable report of decisions and totals. The renderer consumes that report and decides its representation. The remaining count stays in `[0, capacity]`. A complete report makes the choice of output format and tests easier, while retaining all reported rows costs memory.

**Grading.** Six points for the trace, four for the analyzer and renderer boundary, two for an invariant, and three for explaining the trade-off.

</details>

## 3. Choose two distinguishing tests (15 points)

The implementation exposes a mutable report list and produces a JAR with a missing entry point. Give a test for each. Explain why calling the analyzer cannot detect both defects and why an empty successful request file is too weak for verifying the report's contents.

<details><summary>Worked answer</summary>

Call the analyzer with a nonempty valid fixture, then attempt to mutate the returned outcomes. The caller should be refused and the report should remain unchanged. Run `java -jar` with a small valid file and expect defined output and status zero. A missing main class prevents the archive from starting. The analyzer call bypasses packaging, while the packaged smoke test does not receive a mutable list. An empty file gives no meaningful decisions to check and could pass even if the analyzer ignored inputs.

**Grading.** Four points for each distinguishing test, four for boundary reasoning and three for explaining the weak fixture.

</details>

## 4. Read a staged change (15 points)

The committed file says `mode=detailed`. You add `summary=text` and stage the file. Without staging again you change that addition to `summary=json`. What does each of `git diff`, `git diff --cached`, and the next plain commit reveal? Give one concrete review comment if the staged implementation also breaks the default text invocation.

<details><summary>Worked answer</summary>

`git diff` displays the unstaged change from text to JSON. `git diff --cached` displays the addition `summary=text` relative to the commit. The next plain commit records the staged file with `summary=text`. Review comment: run `BatchCli 2 batch.txt` with `A,1` and assert `A ACCEPTED 1` followed by the summary. If the flag is absent, the caller still expects the acceptance line. Ask the author to restrict suppression to the new mode and keep the compatibility check.

**Grading.** Three points per correct snapshot, and six for a comment with the issue, fixture, expected observation and actionable request.

</details>

## 5. Qualify the actual artifact (15 points)

Describe a sequence that qualifies a candidate JAR for release. It must catch both a failed regression test and a broken archive entry point. Then describe what you would verify before restoring an older version after an incident.

<details><summary>Worked answer</summary>

Compile the named candidate in a clean directory, run compatibility and feature checks, package the checked classes, and run the actual JAR on a representative fixture with the expected output and status. Stop if any required stage fails. In an incident, identify the earlier verified artifact, confirm it still fits the environment and data representation, restore it, then run the smoke test and check the observed output.

**Grading.** Nine points for an ordered qualifying sequence with both failure cases, and six for recovery artifact identity, compatibility and verification.

</details>

## 6. Defend a trade-off with a test (15 points)

The current analyzer retains all rows in memory. A new requirement calls for a file much larger than memory while preserving decisions and summary counts. Compare a streamed design and the current design. Give one compatibility test and one resource measurement. State which requirement could still force you to retain data.

<details><summary>Worked answer</summary>

The current design makes a complete report value easy to test and render, but stores one outcome per relevant line. A streaming design can emit decisions as it reads, track running counts and emit a final summary. Compare exact old and new outputs on a small file that includes acceptance, refusal, duplicate and invalid lines. Measure peak memory while reading a larger fixture at the same settings. The original duplicate rule still needs memory for previously seen IDs, or a different storage design with its own limits. A requirement to publish nothing on read failure may also need a temporary output or a deliberate contract change.

**Grading.** Five points for comparing the designs, four for the behavioural test, three for a representative resource measurement, and three for a remaining storage or atomic-output constraint.

</details>
