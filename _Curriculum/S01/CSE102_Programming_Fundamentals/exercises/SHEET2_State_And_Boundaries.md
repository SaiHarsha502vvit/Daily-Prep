> [B1-PROG syllabus](../README.md) · [Classes](../lectures/L04_Classes_Invariants_And_Interfaces.md) · [Testing](../lectures/L07_Tests_And_Diagnosis.md)

# Sheet 2. State, input boundaries and test design

Work without the solutions first. For every trace, distinguish the value a method returns from the state it leaves behind.

## 1. A name changes its referent (warm-up, 3 points)

Trace `String[] a = {"A1"}; String[] b = a; b[0] = "B1"; b = new String[]{"C1"};`. What does each variable show at the end?

<details><summary>Worked answer</summary>

`b[0]` first changes the original array. Reassigning `b` then points it at a new array. `a` still reads `[B1]` and `b` reads `[C1]`.

**Grading.** One point for each final value and one for distinguishing the write from the reassignment.

</details>

## 2. Separate two shows (core, 4 points)

Trace a morning inventory of three and an evening inventory of five. On morning, reserve two, attempt to release three, then reserve one. Give both final availabilities and the Boolean results.

<details><summary>Worked answer</summary>

The calls return true, false and true. Morning availability moves from three to one, stays one, and falls to zero. Evening availability remains five.

**Grading.** Two points for the morning trace, one for evening and one for return values.

</details>

## 3. Compare two policies without changing inventory (core, 3 points)

Quote five seats at 400 cents each and then at 250 cents each. There are eight seats available when you start. What changes in the caller if the second policy becomes 300 cents?

<details><summary>Worked answer</summary>

The totals are 2,000 and 1,250. The second becomes 1,500. The inventory remains at eight available seats throughout. The caller changes the policy it supplies and keeps the same quote method.

**Grading.** One point for the original totals, one for the new total and one for state and interface reasoning.

</details>

## 4. Report two orders of discovery (core, 4 points)

Process IDs `K, J, J, K, K, M`. Give the map of counts in first-seen order and the repeated-ID set in the order you noticed a repeat.

<details><summary>Worked answer</summary>

The count map is `K → 3, J → 2, M → 1`. The repeat set is `J, K`: J repeats on the third input and K on the fourth. K's third occurrence does not add a second K to the set.

**Grading.** Two points for correct counts and their specified order, two for the repeat order and reasoning.

</details>

## 5. Diagnose file failures (core, 4 points)

The importer reads `7`, an empty second line, `2147483648`, and `2`. Identify the failure, the line number and what the caller receives. How does that differ from opening a missing file?

<details><summary>Worked answer</summary>

The third physical line exceeds `int` range. Report `line 3` as invalid content. The caller receives an exception instead of the partial list. A missing file is an I/O failure that occurs when trying to open the path.

**Grading.** One point for each of failure cause, line number, no partial result, and I/O distinction.

</details>

## 6. Catch a second-request error (exam-level, 4 points)

A defective system checks every request against the original capacity. It reduces the count after each acceptance. Provide a capacity and two positive requests that cause a wrong result. Trace correct and defective behaviour.

<details><summary>Worked answer</summary>

With capacity three and requests `[2, 2]`, the first request leaves one in both versions. The next should be refused and leave one. The defective version compares against three, accepts and leaves minus one.

**Grading.** One point for inputs, one for the first step, one for expected final state, and one for the incorrect comparison and result.

</details>

## 7. Connect parsing and booking (exam-level, 5 points)

The capstone receives `X,8`, `Y,3`, `X,1`, and `Z,0`, with capacity four. Predict every line and the summary. State when a refused request's ID becomes seen.

<details><summary>Worked answer</summary>

Print `X REFUSED 4`, `Y ACCEPTED 1`, `ERROR line 3`, and `ERROR line 4`. Print `remaining=1 accepted=1 refused=1 invalid=2`. The first line is syntactically valid, so X is marked seen before its capacity decision.

**Grading.** Two points for the decisions and balances, one for both invalid lines, one for the summary and one for the timing of the set insertion.

</details>
