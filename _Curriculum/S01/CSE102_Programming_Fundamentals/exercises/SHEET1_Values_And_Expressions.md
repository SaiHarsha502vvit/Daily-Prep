> [B1-PROG syllabus](../README.md) · [L01](../lectures/L01_Source_Values_And_Expressions.md) · [Lab 1](../labs/LAB1_Compile_Trace_And_Check.md)

# Sheet 1. Values, expressions and first diagnostics

Write your answer before opening each solution. Give intermediate values and explain what each represents.

## 1. Name the artifacts (warm-up, 2 points)

You have edited `CapacityDemo.java`. Write the compile and run commands that use `build/` for compiled files. The directory already exists.

<details><summary>Worked answer</summary>

Run `javac -d build CapacityDemo.java`. Then run `java -cp build CapacityDemo`. The first command reads Java source and creates the class file. The second loads the class by name.

**Grading.** One point per correct command with its input named.

</details>

## 2. Trace a counter (warm-up, 3 points)

A venue has 43 seats, and 18 are reserved. The counter groups available seats in fours. Give the three values the counter should report.

<details><summary>Worked answer</summary>

Subtract to get 25 available. `25 / 4 = 6` complete groups and `25 % 4 = 1` loose seat. Check that `6 × 4 + 1 = 25`.

**Grading.** One point per correct value with its calculation.

</details>

## 3. Explain a missing fraction (core, 3 points)

Predict the value assigned by `double a = 9 / 4` and by `double b = 9.0 / 4`. What is the first operation that differs?

<details><summary>Worked answer</summary>

`a` is `2.0`. Java divides two integers, then converts the integer quotient `2` for assignment. `b` is `2.25`. The literal `9.0` is floating point, so the division is floating point.

**Grading.** One point per value and one for explaining the operands of division.

</details>

## 4. Trace reassignment (core, 3 points)

An example stores `int reserved = 8`, then executes `reserved = reserved + 3`, then `reserved = reserved - 2`. Give the value after each line. Why is the variable allowed on both sides of the second line?

<details><summary>Worked answer</summary>

The values are 8, 11 and 9. The assignment evaluates the right side using the current value and writes the result into the variable on the left.

**Grading.** Two points for the complete trace and one for the order of evaluation and update.

</details>

## 5. Locate each failure (core, 3 points)

Classify these symptoms. Name one piece of evidence you would inspect in each case.

1. The compiler says `incompatible types` after a change to a numeric input.
2. The program stops on the first line that divides by a variable.
3. The program says there are 24 free seats in a venue with 20 seats and some reservations.

<details><summary>Worked answer</summary>

1. A compilation error. Compare the declared type with the type of the expression on the right.
2. A runtime error. Read the exact exception and the value of the divisor on the named line.
3. A wrong result. Compare the first intermediate value against the hand calculation. Here `available` should be at most `capacity`, so start with the subtraction.

**Grading.** One point per correct classification with a matching inspection step.

</details>

## 6. Design a test for a plausible error (exam-level, 4 points)

Someone implements loose seats as `available / groupSize`. Find one test input that distinguishes it from the correct calculation. Explain why the lecture fixture alone would miss the defect.

<details><summary>Worked answer</summary>

Use 16 available seats and groups of four. The quotient is four and the remainder zero. The wrong implementation returns four. The lecture fixture has 15 available seats and groups of four, where the quotient and remainder happen to be equal at three.

**Grading.** One point for valid inputs, one for each result, and one for explaining the weakness in the original fixture.

</details>

## 7. Transfer the idea to a different job (exam-level, 4 points)

You have 38 test cases and can fit six into each complete batch. A run requires one additional batch when cases remain after filling the complete batches. Give the number of complete batches, leftover cases and total batches. Now consider 36 cases. What test should catch accidentally adding an unnecessary empty batch?

<details><summary>Worked answer</summary>

For 38 cases, six complete batches take 36 cases. Two cases remain, so there are seven batches in all. For 36 cases, six complete batches leave zero. The expected total is six. That exact-fit fixture catches an implementation that always adds one.

**Grading.** Two points for the 38-case trace and two for the 36-case test and rationale.

</details>
