> [B1-PROG syllabus](../README.md) · [L01](../lectures/L01_Source_Values_And_Expressions.md) · [Sheet 1](../exercises/SHEET1_Values_And_Expressions.md)

# Lab 1. Calculate remaining seats

| | |
| --- | --- |
| **Goal** | Implement three calculations from a specification and use tests to locate wrong results. |
| **Outcomes** | Compile and run Java, trace integer values, implement methods, and explain a boundary case. |
| **Time** | 75 minutes. |
| **Environment** | JDK 21. Verified with 21.0.7 on Windows 11. |
| **Files** | [CapacityDemo.java](lab1/CapacityDemo.java), [SeatCounts.java](lab1/SeatCounts.java), [Lab1Checks.java](lab1/Lab1Checks.java). |
| **Graded by** | Compile both files and run `java -cp build Lab1Checks`. The successful run ends in `RESULT: ALL PASS` and exits 0. |

## 1. Check that the starter fails

From `labs/lab1/`, create `build` with `mkdir build` if it does not already exist. Run these two commands in order. If compilation fails, stop and read the compiler message before running the next command.

```bash
javac -d build SeatCounts.java Lab1Checks.java
java -cp build Lab1Checks
```

The starter compiles. The checker compares several outputs with their expected values. One of the first lines is:

```text
[FAIL] example available expected 15 but got 0
```

Read the failure from left to right. `example` names the fixture, `available` names the calculation and the last two numbers show the disagreement. The starter's zero is correct for some inputs such as a sold-out venue. You need different inputs to test the general rule.

## 2. Write the contract before the code

Inputs are integers. Assume `0 <= reserved <= capacity` and `groupSize > 0`. Those assumptions are the caller's responsibility in this lab. A later unit covers deciding how to reject invalid values.

| Method | Inputs | Return value |
| --- | --- | --- |
| `available` | Capacity and reserved seats | Seats available to sell. |
| `fullGroups` | Capacity, reserved seats and group size | Number of complete groups that fit into the available seats. |
| `looseSeats` | Capacity, reserved seats and group size | Available seats outside those complete groups. |

Before editing the starter, predict the three results for capacity 14, reserved 9 and group size 3. Then change only the capacity so the remainder becomes zero. Write both expectations in your notes.

## 3. Implement one calculation at a time

1. Edit `available`. Use `capacity` and `reserved`, which are the variables supplied by the caller. Replace the starter's returned value with the expression that satisfies the contract.
2. Compile and run the checker again. The `available` checks should pass. The other methods still report failures for nonzero results.
3. Implement `fullGroups`. Call `available(capacity, reserved)` inside the method. Use the group size to compute the whole groups. Keep the return type `int`.
4. Implement `looseSeats`. Use the same available count and group size. This time the result is what remains after extracting the full groups.
5. Compile and run the checker again. Keep the output that shows the final `RESULT: ALL PASS` line.

## 4. Explain the boundary before looking at the answer

Why does a capacity of 13, with 10 reserved and group size four, yield zero complete groups and three loose seats? Explain why all three seats are still available. Then invent two inputs with the same availability but different group sizes. Write down what the two grouping methods should return before trying them.

<details><summary>Reference solution</summary>

```java
public class SeatCounts {
    public static int available(int capacity, int reserved) {
        return capacity - reserved;
    }

    public static int fullGroups(int capacity, int reserved, int groupSize) {
        return available(capacity, reserved) / groupSize;
    }

    public static int looseSeats(int capacity, int reserved, int groupSize) {
        return available(capacity, reserved) % groupSize;
    }
}
```

The first method holds the definition of availability. Both grouping methods reuse it. With three seats and group size four, integer division yields zero and remainder yields three. For the prediction in step 2, there are five available seats, one group and two loose seats. Increasing capacity from 14 to 15 leaves six available seats, two groups and no loose seats.

</details>

The checker rejects the starter and a wrong version that uses integer division for the remainder. It accepts the reference implementation.
