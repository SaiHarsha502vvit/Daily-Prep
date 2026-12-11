> [B1-PROG syllabus](../README.md) · [L07](../lectures/L07_Tests_And_Diagnosis.md)

# Lab 7. Write tests for an existing booking policy

Allow 75 minutes. Use JDK 21 and Python 3.10 or later. Open [BatchCases.java](lab7/BatchCases.java) and the [checker](lab7/check_tests.py). The [policy](lab7/BookingPolicy.java) is supplied. Submit your edited `BatchCases.java` and a brief explanation of each fixture.

1. From `labs/lab7/`, run `python check_tests.py`. The starter suite passes the correct code but fails to catch the three wrong versions.
2. For each requirement in L07, write one input and a hand-calculated result. Include an exact fit, a negative request and a later request that fits after an earlier refusal.
3. Use `expect` in `BatchCases.main` to check these outcomes. Preserve the empty-queue coverage.
4. Run `python check_tests.py` again. It must print four `[PASS]` lines and `RESULT: ALL PASS`. A `[PASS]` for a wrong version means your test raised an assertion on that implementation.
5. Pick one other defect the checker does not plant. Write an input and its expected result. Explain how you would change the correct policy to make that one test fail.

<details><summary>Reference test suite</summary>

```java
public class BatchCases {
    public static void main(String[] args) {
        expect("empty queue", 5, BookingPolicy.seatsLeftAfter(5, new int[]{}));
        expect("exact fit", 0, BookingPolicy.seatsLeftAfter(4, new int[]{4}));
        expect("negative leaves the count unchanged", 4, BookingPolicy.seatsLeftAfter(4, new int[]{-2}));
        expect("continue after refusal", 0, BookingPolicy.seatsLeftAfter(3, new int[]{4, 3}));
    }

    private static void expect(String label, int expected, int actual) {
        if (expected != actual) {
            throw new AssertionError(label + " expected " + expected + " but got " + actual);
        }
    }
}
```

</details>

Award one point for each checker result and up to four more for the four fixtures' explanations. Award two points for the additional defect and a distinguishing input. The tests must pass the correct implementation before they earn credit for rejecting the wrong versions.
