> [B1-PROG syllabus](../README.md) · [L06](../lectures/L06_Files_Parsing_And_Exceptions.md)

# Lab 6. Import request quantities

Allow 2 hours. Work in `labs/lab6/` with the JDK 21 compiler, [BookingFile.java](lab6/BookingFile.java) and [Lab6Checks.java](lab6/Lab6Checks.java).

The file is UTF-8. Each nonblank physical line must contain one positive integer in Java's `int` range after trimming. Blank lines do not add anything. On the first invalid line throw `IllegalArgumentException` with message `line N`, using its one-based physical line number. Let an `IOException` from opening or reading the file reach the caller. On success return the quantities in input order.

1. Predict the result for a line containing `3`, a blank line, a line containing `0` and a final line containing `8`. Explain why `8` cannot be part of a successful result.
2. Create `build` if needed, then run the grader. The starter compiles and reports `RESULT: SOME FAILED`.
3. Implement the reader using try-with-resources. First collect valid lines. Then make a failed parse and a nonpositive result both report the correct line. Check that the unreadable-path case still raises an I/O error.
4. Run the grader again. It should end with `RESULT: ALL PASS`. Add a case containing the largest valid `int` followed by a number one greater. Explain which line the grader should report.

```bash
javac -d build BookingFile.java Lab6Checks.java
java -cp build Lab6Checks
```

The prediction in step 1 is `line 3`. The method aborts before it reaches the final line. For the boundary case, `2147483647` is allowed and `2147483648` exceeds the range, so a file containing those values on consecutive lines reports `line 2`.

<details><summary>Reference implementation</summary>

```java
import java.io.BufferedReader;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

public class BookingFile {
    public static List<Integer> readQuantities(Path path) throws IOException {
        List<Integer> quantities = new ArrayList<>();
        try (BufferedReader reader = Files.newBufferedReader(path)) {
            int number = 0;
            String line;
            while ((line = reader.readLine()) != null) {
                number++;
                String text = line.strip();
                if (text.isEmpty()) {
                    continue;
                }
                int quantity;
                try {
                    quantity = Integer.parseInt(text);
                } catch (NumberFormatException invalid) {
                    throw new IllegalArgumentException("line " + number, invalid);
                }
                if (quantity <= 0) {
                    throw new IllegalArgumentException("line " + number);
                }
                quantities.add(quantity);
            }
        }
        return quantities;
    }
}
```

</details>

Use the exact error message to distinguish a physical line index from the index in the list of accepted values.
