> [B1-PROG syllabus](../README.md) · [Lab 1](../labs/LAB1_Compile_Trace_And_Check.md) · [Sheet 1](../exercises/SHEET1_Values_And_Expressions.md)

# L01. Take a small Java program from source to result

| | |
| --- | --- |
| **Why this matters** | A ticket counter needs a result you can predict, change, and verify without relying on your editor or an answer copied from someone else. |
| **What you can do afterwards** | Compile and run a source file. Trace the value of each variable. Use integer division and remainder to solve a grouping problem. Locate a compiler error, a runtime error, and a wrong result. |
| **Time and route** | Core work 60 minutes. Run the program, trace it by hand, and change one input. Lab 1 takes about 75 minutes. Use Sheet 1 for independent practice. |
| **Verified on** | Windows 11 and JDK 21.0.7. The demo and the lab checker run with plain `javac` and `java`. |

## Before you start

You need a text editor and a terminal. Check that `javac -version` and `java -version` both report JDK 21. If you have more than one JDK, use the tools from the same `bin` directory or adjust the terminal's `PATH`. You do not need Maven, Gradle, or an IDE project for this unit.

## The big picture

Java source names the values and operations you want to use. The compiler checks the source and creates a class file. The Java launcher starts the class on a JVM, which runs the program and produces the output you can observe. Trace the same program on paper to work out the value each line should have. Then compare that prediction with the result the terminal prints.

```mermaid
flowchart LR
    A["CapacityDemo.java"] -->|javac checks and compiles| B["CapacityDemo.class"]
    B -->|java runs the class on a JVM| C["Printed seat counts"]
```

**How to read this diagram.** Follow the two commands left to right. The first needs the source file and produces a class file. The second needs the class and produces output.

## 1. Work out what the program should do

A venue has 19 seats, four already reserved. The counter offers groups of four seats. How many full groups can it offer? How many loose seats are left?

Predict both numbers before reading the trace. First subtract reserved seats from capacity. Then fit groups of four into the available seats. The group count and leftover count answer different questions. You need both if the counter also sells individual tickets.

Open [CapacityDemo.java](../labs/lab1/CapacityDemo.java). In a terminal in `labs/lab1/`, create an output directory. `mkdir build` works in PowerShell and in a typical Linux or macOS shell when `build` does not already exist. Then run:

```bash
javac -d build CapacityDemo.java
java -cp build CapacityDemo
```

The first command returns without printing output when compilation succeeds. It writes `build/CapacityDemo.class`. The second command uses `-cp build` to search that directory for classes. Give `java` the class name `CapacityDemo`, with no filename suffix. It prints:

```text
available=15
groups=3
loose=3
```

## 2. Trace values

In `int capacity = 19`, `int` is the type, `capacity` is the variable's name, and `19` is the starting value. Later statements use that name. In `int available = capacity - reserved`, Java reads `capacity` and `reserved`, evaluates the subtraction, and stores its result in `available`.

| Line | Values read | New value stored | What it represents |
| --- | --- | --- | --- |
| `int capacity = 19` | `19` | `capacity = 19` | All seats |
| `int reserved = 4` | `4` | `reserved = 4` | Seats already taken |
| `int groupSize = 4` | `4` | `groupSize = 4` | Seats in one group |
| `int available = capacity - reserved` | `19`, `4` | `available = 15` | Seats still available |
| `int groups = available / groupSize` | `15`, `4` | `groups = 3` | Complete groups |
| `int looseSeats = available % groupSize` | `15`, `4` | `looseSeats = 3` | Seats outside those groups |

Both operands of `/` have type `int`, so the division gives an integer quotient. In Java, integer division rounds toward zero. For the nonnegative values in this problem that gives the number of complete groups. `%` gives the remainder. Check the relationship `15 = 3 × 4 + 3`. The remainder must be smaller than the positive group size.

**Try a change.** Set capacity to 20 and predict the output. Recompile before running. With the same reserved count and group size, available becomes 16, so there are four full groups and zero loose seats. If you edit the source and run the old class before recompiling, you get the old output.

**Predict a boundary.** If `capacity` equals `reserved`, what should the program report?

<details><summary>Worked answer</summary>

All three values are zero. Zero seats give zero complete groups and a remainder of zero for any positive group size.

</details>

## 3. Find where a failure happened

| Change to make in a copy | What happens | What you inspect first |
| --- | --- | --- |
| Replace `19` with `"19"` in the `int` declaration | `javac` rejects assigning a string to an `int`. | The source line and the types of the values on each side. |
| Set `groupSize = 0` | The source still compiles. Running the integer division throws `ArithmeticException`. | The divisor at the line named in the runtime stack trace. |
| Replace `capacity - reserved` with `capacity + reserved` | The program compiles and runs. The output is wrong. | The intended seat rule and the first variable that disagrees with your trace. |

If the file failed to compile, fix the source and recompile before diagnosing the program's output. If it ran but produced the wrong number, start with a case small enough to calculate independently. The three failures above can look similar to someone watching the screen. Their fixes belong at different steps.

**Check your prediction.** You edited capacity, the compiler reported an error, and the program still runs and gives the old output. Where did the output come from?

<details><summary>Worked answer</summary>

The previous class file can still exist in `build`. Its output describes the previous program. Fix the compile error and run the newly compiled class before comparing results.

</details>

## Common misconceptions

- `java` can run the previously compiled class even if you have since edited the source. Run `javac` again after changing the example.
- Assigning `double result = 15 / 4` stores `3.0`. The integer division already happened before assignment. A floating-point operand such as `15.0 / 4` gives `3.75`.
- `%` gives the remainder after division. Use it here to count leftover seats.

## Key terms

- **Source file** holds the Java text you edit.
- **Class file** holds the compiled representation the JVM uses.
- **Variable** names a value you can read or update within its scope.
- **Expression** evaluates to a value, such as `capacity - reserved`.
- **Quotient and remainder** describe how a whole number is divided into complete groups and leftovers.

## The lesson on one page

Write the smallest example that proves one calculation. Compile the source, run the class and compare the terminal output with a trace. Keep the quotient and remainder together so you can reconstruct the original count. Use the compiler, runtime stack trace, or a hand calculation according to where the failure occurs.

## Self-test

Predict each answer before revealing it.

1. Which command reads `CapacityDemo.java`?
2. Which class file appears under `build`?
3. There are 17 free seats and groups of four. What are the quotient and remainder?
4. What is stored by `double x = 17 / 4`?
5. What changes after setting the divisor to zero?
6. The compiler succeeds and a result is wrong. Which intermediate value would you check first for this example?

<details><summary>Worked answers</summary>

1. `javac -d build CapacityDemo.java` compiles the file.
2. `CapacityDemo.class`.
3. Quotient four, remainder one. `17 = 4 × 4 + 1`.
4. `4.0`. Both operands are integers, so Java calculates the integer quotient and converts it to `double` for the assignment.
5. It still compiles. Integer division by the variable whose value is zero throws `ArithmeticException` when the program reaches it.
6. Check `available` before either division. If `available` is wrong, both later calculations are using the wrong input.

</details>

**Next:** implement the three calculations in [Lab 1](../labs/LAB1_Compile_Trace_And_Check.md), then solve [Sheet 1](../exercises/SHEET1_Values_And_Expressions.md). [L02](L02_Decisions_Loops_And_Methods.md) uses those values to make decisions.

## Reading

- Java SE 21, [`javac` command](https://docs.oracle.com/en/java/javase/21/docs/specs/man/javac.html).
- Java Language Specification, [§4.2.2 Integer Operations](https://docs.oracle.com/javase/specs/jls/se21/html/jls-4.html#jls-4.2.2) and [§15.17 Multiplicative Operators](https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html#jls-15.17).
