> [B2-SE syllabus](../README.md) · [L02](../lectures/L02_Model_And_Separate_Behaviour.md)

# Lab 2. Separate booking decisions from report output

Allow 2 hours. Use JDK 21 and Python 3.10 or later. Continue with your passing Lab 1 CLI. Use [ReportChecks.java](lab2/ReportChecks.java) to check the new analysis boundary. Keep the [Lab 1 checker](check_lab1.py) for compatibility.

1. Trace the expected decisions for capacity two and `A,3`, blank, `A,1`, `B,2`. Write down which IDs have been seen after each transition.
2. Declare the following nested types in `BatchCli`. These records use standard Java 21 accessor names. Add the package-visible static method `analyze(int capacity, List<String> lines)`. It returns the report without opening files or printing.
3. Move the old classification and counting work into `analyze`. Capture one outcome for each nonblank line. Use `null` for an invalid line with no parsed ID, and retain the parsed ID when it is a duplicate. Keep each outcome immutable and use an unmodifiable copy of the outcome list.
4. Have the CLI render the returned report using the existing output modes. Run the new unit checks and then the compatibility checker.

```java
enum Status { ACCEPTED, REFUSED, INVALID }
record Outcome(int lineNumber, String id, Status status, int remaining) {}
record Report(List<Outcome> outcomes, int remaining, int accepted, int refused, int invalid) {}
```

From your working directory, create `build` and compile `BatchCli.java` and the provided grader together. Replace `PATH_TO_CHECKS` with the actual path to `ReportChecks.java`.

```bash
javac -d build BatchCli.java PATH_TO_CHECKS
java -cp build ReportChecks
```

From the course's `labs/` directory run `python check_lab1.py PATH_TO_WORK`. Both commands should end with `RESULT: ALL PASS` after the change. The Lab 1 code alone does not have an `analyze` method. In the finished exercise, replacing the report's immutable copy with its mutable working list is a wrong solution the unit checker detects.

<details><summary>Reference refactor and reasoning</summary>

The [reference diff](lab2/analyze_report.patch) applies to the Lab 1 reference. It returns a `Report` from `analyze` and performs printing separately. The first A is refused but remembered. The second A produces the invalid outcome on line three. B is accepted on line four. A second call has its own counts. The unit check observes those transitions without parsing printed text, and Lab 1 protects both visible CLI formats.

</details>
