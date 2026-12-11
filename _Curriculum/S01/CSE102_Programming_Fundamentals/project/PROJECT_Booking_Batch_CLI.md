> [B1-PROG syllabus](../README.md) · [Rubric](RUBRIC.md) · [Final exam](../exam/EXAM.md)

# Project. Build a booking batch command-line program

Write a Java program from the brief. An operator sends a venue capacity and a file of requests. The program decides which requests fit, reports invalid lines, and prints a summary that another program could check.

Use JDK 21 and Python 3.10 or later. The checker compiles your Java code and calls the program several times with local fixtures. Use [`check_project.py`](check_project.py) from `project/`. It creates its own temporary files.

## Contract

- The executable class is `BatchCli`. Run it as `java -cp build BatchCli CAPACITY FILE`. The capacity is a nonnegative Java `int`.
- The file is UTF-8. Blank lines are ignored. Each other line must have two comma-separated fields, an ID and a quantity. Trim each field. The ID starts with an ASCII letter and can then contain ASCII letters, digits, `_` or `-`. IDs are case-sensitive. The quantity must parse as a positive `int`.
- A syntactically valid ID and quantity form a request. A malformed line consumes no ID and changes no seat count. A repeated ID is invalid even if the earlier valid request was refused. Report `ERROR line N` for either kind of invalid line. `N` counts physical lines from one.
- Process valid first occurrences in file order. A quantity at most equal to the remaining seats is accepted and reduces the count. Otherwise it is refused and the count stays the same. Print `ID ACCEPTED REMAINING` or `ID REFUSED REMAINING` after the decision. Continue after either decision and after invalid lines.
- On a successful file read, print `remaining=N accepted=A refused=R invalid=I` as the last line. Exit 0. Invalid input rows belong in that run's report.
- With the wrong number of arguments, write `usage: BatchCli CAPACITY FILE` to standard error and exit 2. With an invalid capacity, write `invalid capacity` and exit 2. For an unreadable path, write `cannot read file` and exit 2. Print no report to standard output for any of these three failure cases.

## Work out one complete example

With capacity seven and the following file:

```text
A,3
B,8
C,4
A,1
Z,0
D,1
```

Predict the count after each line. The first acceptance leaves four. The large request for eight is refused. The exact fit on line three leaves zero. Line four repeats A and line five has an invalid quantity. The last request is valid and too large for the remaining count.

```text
A ACCEPTED 4
B REFUSED 4
C ACCEPTED 0
ERROR line 4
ERROR line 5
D REFUSED 0
remaining=0 accepted=2 refused=2 invalid=2
```

## Milestones and submission

| Work | Time | Evidence |
| --- | --- | --- |
| Model the input and state | 2 hours | A worked trace and an invariant for the capacity and seen IDs. |
| Write parsing and processing | 4 hours | Methods that you can exercise independently. Predicted and observed output for the sample. |
| Connect file and CLI behaviour | 3 hours | Different exit status and output for a missing file and an invalid row. |
| Test and review | 3 hours | The checker output, two independent fixtures, and a short explanation of a defect one fixture would catch. |

Place `BatchCli.java` and any supporting Java sources in `submission/`. Run `python check_project.py submission`. The expected final line is `RESULT: ALL PASS`. The checker tests total capacity, invalid lines, duplicate IDs, a file path with spaces, continued processing after a refused line, and command failures. Run a second fixture of your own with a duplicate of a refused request. Explain what makes it different from a duplicate of an accepted request.

Submit your source, the two extra fixtures with their predicted outputs, the checker result, and a brief explanation of the choices that keep parsing separate from booking. After your own attempt, compare the [reference implementation](reference_solution/BatchCli.java). It uses a small `record` to hold the validated ID and quantity. You can use a class with the same information.
