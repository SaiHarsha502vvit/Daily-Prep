> [B2-SE syllabus](../README.md) · [Requirements](../lectures/L01_Requirements_And_Compatibility.md) · [Model](../lectures/L02_Model_And_Separate_Behaviour.md)

# Sheet 1. Trace a change before implementing it

Write the requirement and predicted observations before opening the solutions. The exercises progress from defining visible behaviour to choosing a test boundary.

## 1. Resolve a vague request

An operator asks to “make errors clearer.” Give a specific acceptance case for a missing input file. Name the command outcome, stream and exit status.

<details><summary>Worked answer and grading</summary>

Invoke `BatchCli 5 absent.txt` where `absent.txt` does not exist. Expect empty stdout, `cannot read file` on stderr, and status 2. Award one point for each of the input case, output stream, exact text, and status.

</details>

## 2. Preserve an old caller

One caller invokes the detailed CLI and uses each refusal line. Another invokes the new summary mode. Describe a fixture that would detect breaking the old caller even if summary mode passes.

<details><summary>Worked answer and grading</summary>

Use capacity two and file `A,3`. Under the old invocation expect `A REFUSED 2` before the summary and status zero. A globally quiet renderer still gives the summary but fails the first-line expectation. Award one point per invocation, predicted line, and reason.

</details>

## 3. Draw the first four state transitions

Capacity three, with lines `A,4`, blank, `A,1`, `B,3`. Name the outcomes, their physical line numbers and the remaining count.

<details><summary>Worked answer and grading</summary>

Line 1 refuses A and leaves three. Line 2 creates no outcome. Line 3 is invalid because A is already seen and leaves three. Line 4 accepts B and leaves zero. Award one point per line when its state and decision agree.

</details>

## 4. Define a component boundary

Someone proposes `analyze(Path path, PrintStream out)` for the analysis function. Give an interface for the calculation that lets a unit test run without temporary files. Tell which component should know about stdout.

<details><summary>Worked answer and grading</summary>

`analyze(int capacity, List<String> lines)` returns a report value. A file reader supplies lines and a renderer owns stdout. A unit test can pass an in-memory list and inspect decisions and counts. Award two points for interface inputs and return, one for the output responsibility and one for testability.

</details>

## 5. Test an immutable snapshot

What test catches leaking the analyzer's mutable outcome list? Name one check a CLI-level fixture cannot make for that defect.

<details><summary>Worked answer and grading</summary>

Call the analyzer with an accepted and a refused request, then attempt to clear its returned outcomes. Under the immutable-report contract the change is rejected and the counts and outcomes remain consistent. A CLI caller receives strings, so it cannot attempt the collection mutation. Award two points for the test and two for the boundary distinction.

</details>

## 6. Make a weak assertion stronger

The new mode gets this test: `assert stdout.contains("remaining=")`. Give two wrong outputs it would accept and one stronger check.

<details><summary>Worked answer and grading</summary>

It would accept the proper summary preceded by unwanted detail. It would also accept a summary with the wrong remaining count. Compare all stdout with the single correct line for a hand-calculated fixture. Also check stderr and the exit status if they are required by the contract. Award one point for each wrong output and two for a distinguishing check.

</details>

## 7. Review a proposed early return

A change returns from the analyzer after the first invalid row. Construct a case where the error tally alone could look plausible but the booking result is wrong. State what you would write in review.

<details><summary>Worked answer and grading</summary>

Use capacity two and lines `A,0`, `B,2`. Expect one invalid row and one accepted row, with zero remaining. The early return can still show one invalid but misses B and leaves two remaining. Ask the author to continue after recording the invalid row and add an assertion on B's acceptance and the final count. Award two points for the fixture and expected output, one for the wrong outcome, and one for a reproducible review request.

</details>
