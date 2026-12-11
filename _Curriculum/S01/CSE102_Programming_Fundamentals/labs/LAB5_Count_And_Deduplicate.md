> [B1-PROG syllabus](../README.md) · [L05](../lectures/L05_Collections_And_Generics.md)

# Lab 5. Count sections and detect repeated IDs

Allow 90 minutes. Use JDK 21 and work in `labs/lab5/` with the [starter](lab5/BatchCounter.java) and [grader](lab5/Lab5Checks.java).

`countBySection` takes a list of non-null section names and returns each count in first-occurrence order. `repeatedIds` takes a list of non-null IDs and returns each repeated ID once, in the order of their **second occurrences**. Neither method modifies the input list.

1. Predict the counts and key order for `box, floor, box, balcony`.
2. Predict the repeated-ID order for `C, A, B, A, C, A`. Explain why this is a better ordering test than `A, A`.
3. Create `build` if needed. Compile and run the grader. The starter ends in `RESULT: SOME FAILED`.
4. Implement both methods. Run the grader again. It should end in `RESULT: ALL PASS`.

```bash
javac -d build BatchCounter.java Lab5Checks.java
java -cp build Lab5Checks
```

The counts are box 2, floor 1, balcony 1 in that order. The repeated IDs are A, then C. The multi-ID example catches sorting or first-occurrence order where those differ from the required repeat order.

<details><summary>Reference implementation</summary>

```java
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

public class BatchCounter {
    public static Map<String, Integer> countBySection(List<String> sections) {
        Map<String, Integer> counts = new LinkedHashMap<>();
        for (String section : sections) {
            counts.put(section, counts.getOrDefault(section, 0) + 1);
        }
        return counts;
    }

    public static Set<String> repeatedIds(List<String> requestIds) {
        Set<String> seen = new HashSet<>();
        Set<String> repeated = new LinkedHashSet<>();
        for (String id : requestIds) {
            if (!seen.add(id)) {
                repeated.add(id);
            }
        }
        return repeated;
    }
}
```

</details>

Test one empty input and one list with three occurrences of the same ID. Explain why the result needs a set in the second case.
