> [B1-PROG syllabus](../README.md) · [L03](../lectures/L03_Arrays_Strings_And_References.md)

# Lab 3. Search and copy seat labels

| | |
| --- | --- |
| **Goal** | Find labels by their text and return a changed copy without mutating the caller's array. |
| **Time** | 75 minutes. |
| **Environment** | JDK 21.0.7 on Windows 11. |
| **Files** | [Starter](lab3/SeatLabels.java), [grader](lab3/Lab3Checks.java), [lecture demo](lab3/SeatLabelsDemo.java). |
| **Graded by** | Compile `SeatLabels.java` and `Lab3Checks.java`. Run `java -cp build Lab3Checks`. |

## 1. Write the method contract

`labels` is a present array whose slots may contain `null`. `target` and `replacement` are non-null strings. `firstIndex` returns the lowest index whose text equals `target`, or `-1` if the target is absent. `withFirstReplaced` always returns a new array. It replaces only the first matching label in that new array. It preserves the original array.

Predict the output of both methods for `[A1, null, A1]` with target `A1` and replacement `B1`. Also predict the returned array when the target is absent. For both calls, record the original array after the operation.

## 2. Run the grader, then implement

From `labs/lab3/`, create `build` if needed, then run the checker:

```bash
javac -d build SeatLabels.java Lab3Checks.java
java -cp build Lab3Checks
```

The starter ends in `RESULT: SOME FAILED`. Implement `firstIndex` before changing the copy method. Scan indices from zero up to but excluding `labels.length`. After the search checks pass, reuse the method's answer to update a copy where the index is valid. Recompile and check for `RESULT: ALL PASS`.

## 3. Diagnose two likely errors

1. **3 points.** Find an input where comparing references with `==` misses a label equal by text. Explain why the lab creates some labels with `new String`.
2. **3 points.** Sketch reference arrows before and after a wrong solution sets `copy = labels` and changes `copy[0]`. Explain which checker assertion catches the side effect.
3. **4 points.** Predict both results for the sample in step 1. Explain why an absent target should still return a separate array.

<details><summary>Worked reasoning</summary>

1. Search `new String("A1")` in `new String[]{"A1"}`. They refer to different objects with the same text. Award two points for the counterexample and one for the reason.
2. Both names refer to the same array object and the same position changes when either name is used. The `original is unchanged` assertion fails. Award two for the trace and one for finding the relevant assertion.
3. The first index is zero. The returned copy is `[B1, null, A1]` and the input stays `[A1, null, A1]`. When the target is absent, the copied contents match the input. Returning a new array every time lets callers modify the result without needing to inspect whether a match occurred. Award two points for the results, one for the unchanged input and one for the caller guarantee.

</details>

<details><summary>Reference implementation</summary>

```java
import java.util.Arrays;

public class SeatLabels {
    public static int firstIndex(String[] labels, String target) {
        for (int i = 0; i < labels.length; i++) {
            if (target.equals(labels[i])) {
                return i;
            }
        }
        return -1;
    }

    public static String[] withFirstReplaced(String[] labels, String target, String replacement) {
        String[] copy = Arrays.copyOf(labels, labels.length);
        int index = firstIndex(labels, target);
        if (index >= 0) {
            copy[index] = replacement;
        }
        return copy;
    }
}
```

</details>

The checker accepts the reference and rejects the starter, a version using `==`, and a version that modifies the caller's array.
