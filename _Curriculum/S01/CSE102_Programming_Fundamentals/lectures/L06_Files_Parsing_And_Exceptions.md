> [B1-PROG syllabus](../README.md) · [L05](L05_Collections_And_Generics.md) · [Lab 6](../labs/LAB6_Import_Request_Quantities.md)

# L06. Read a file and explain why a line failed

| | |
| --- | --- |
| **Why this matters** | A booking batch arrives as text. An unreadable file, an invalid quantity and an empty batch require different responses. |
| **What you can do afterwards** | Read a UTF-8 file with a resource scope, count physical lines, parse integers, and distinguish an input failure from an I/O failure. |
| **Time and route** | Core 75 minutes. Trace two files, then implement the importer in Lab 6. |
| **Verified on** | JDK 21.0.7 on Windows 11. The lab runs against temporary files. |

## Before you start

[L02](L02_Decisions_Loops_And_Methods.md) explains how a state variable changes during a loop. [L05](L05_Collections_And_Generics.md) uses a list to hold values in order. Here the list holds values after validation.

## The big picture

The file contains text. The importer must read a line, keep its number, and decide whether it can become a quantity. A blank line is allowed and creates no entry. A line with invalid quantity text ends the import and reports its line number. An I/O failure is a different event, because the program could not obtain the text. Closing the reader belongs to both the success and the failure paths.

```mermaid
flowchart LR
    A["UTF-8 file"] --> B["Read and number one line"]
    B --> C{"Blank, positive int, or invalid?"}
    C -->|blank| D["Continue without adding"]
    C -->|positive int| E["Append quantity"]
    C -->|invalid| F["Report the line number"]
```

**How to read this diagram.** For each line read by the file reader, follow one outgoing arrow. Empty text does not add a quantity. An invalid line stops the import and identifies the input to repair.

## 1. Count lines before filtering

Compare these two files. Both have a blank second line. The final line differs.

| Physical line | File A | File B | List so far before reading the line |
| --- | --- | --- | --- |
| 1 | `3` | `3` | `[]` |
| 2 | Empty | Empty | `[3]` |
| 3 | ` 2 ` | `0` | `[3]` |

For A, trim the surrounding white space, parse the positive integer and append it. The final result is `[3, 2]`. For B, the `0` is a legal Java integer but it violates the requirement that a request be positive. Report `line 3`. Count every physical line so the report agrees with what the caller sees in an editor.

<details><summary>Predict the line number after two blank lines</summary>

If the file starts with two blank lines and `two` comes next, report `line 3`. The first two lines do not append to the list, but both increment the line counter.

</details>

## 2. Keep the failures distinguishable

`reader.readLine()` returns a string for a line. An empty line gives an empty string. At end of file it returns `null`. Use that distinction to decide when to stop. `Integer.parseInt` throws `NumberFormatException` when a string does not represent a valid `int`, including a whole number beyond the type's range. The importer can attach the current physical line number and surface an `IllegalArgumentException` for invalid content. Keep `IOException` for cases such as a missing or unreadable file.

| Situation | What the caller learns | Appropriate next decision |
| --- | --- | --- |
| All lines are blank | The result is an empty list. | Finish with zero quantities. |
| Line 3 contains `2147483648` | The value is outside the supported `int` range. | Report line 3 as invalid. |
| The path does not exist | The path could not be opened. | Report the I/O failure. |

Wrap `Files.newBufferedReader(path)` in a try-with-resources statement. Java closes the reader when execution leaves that statement, including when the parser throws. The caller still handles any reported failure. Avoid catching all exceptions and returning an empty list, because that would make a missing file indistinguishable from an empty one.

<details><summary>Predict the observable result when parsing fails late</summary>

If the caller receives an exception from line four, it receives no result list. Earlier entries may have been accumulated locally, but this method hands the caller a list only after reading every line successfully.

</details>

## Common misconceptions

- `null` from `readLine()` marks the end of the file. `""` is one line with no characters.
- Successful parsing does not guarantee the resulting number is permitted by the business rule.
- An empty list is a successful result. It should not hide the fact that a file could not be opened.

## Key terms

- **Parsing** turns text into a value of a chosen type.
- **Validation** checks whether the value is allowed by the input contract.
- **Checked exception** must generally be caught or declared by Java code that can let it escape.
- **Try-with-resources** closes resources declared by the statement when control leaves it.

## The lesson on one page

Number physical lines before trimming and filtering. Parse the number and then validate the domain limit. Preserve the distinction between an empty file, an invalid line and an I/O failure. Use a resource scope for the reader and return the list only after success.

## Self-test

Predict the results before opening the answers.

1. Which value from `readLine` means end of file?
2. What does an empty line contribute to the list?
3. Two blank lines precede `cat`. What line does the importer report?
4. Is `0` invalid Java integer text or invalid booking input?
5. How does the caller distinguish a missing file from an empty file?
6. What happens to the reader after an invalid line throws inside try-with-resources?

<details><summary>Worked answers</summary>

1. `null`.
2. Nothing under this contract.
3. Line 3.
4. It is valid integer text that violates the positive-quantity rule.
5. Opening the missing file gives an I/O exception. A valid empty file returns an empty list.
6. Java closes it before propagating the failure.

</details>

**Next:** write the importer and run it against malformed and missing inputs in [Lab 6](../labs/LAB6_Import_Request_Quantities.md).

## Reading

- Java SE 21 API, [`BufferedReader`](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/io/BufferedReader.html), [`Files`](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/nio/file/Files.html), and [JLS §14.20.3 Try-with-resources](https://docs.oracle.com/javase/specs/jls/se21/html/jls-14.html#jls-14.20.3).
