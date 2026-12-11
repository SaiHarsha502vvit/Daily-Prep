> [B1-PROG syllabus](../README.md) · [L02](../lectures/L02_Decisions_Loops_And_Methods.md)

# Lab 2. Evaluate a booking queue

| | |
| --- | --- |
| **Goal** | Implement and test the rule for accepting each request in a batch. |
| **Time** | 90 minutes, including the independent exercises. |
| **Environment** | JDK 21. Verified with 21.0.7 on Windows 11. |
| **Files** | [Starter](lab2/BookingPolicy.java), [grader](lab2/Lab2Checks.java), [lecture demo](lab2/BookingQueueDemo.java). |
| **Graded by** | Compile the starter with the grader and run `java -cp build Lab2Checks`. A successful run ends in `RESULT: ALL PASS`. |

## 1. Verify the starting state

From `labs/lab2/`, create `build` if needed, then run:

```bash
javac -d build BookingPolicy.java Lab2Checks.java
java -cp build Lab2Checks
```

The starter compiles and the checker ends in `RESULT: SOME FAILED`. The exact-fit test expects `true` and receives `false`. The empty-queue test already passes because returning the initial capacity is correct when there are no requests.

## 2. Predict, implement, and check

Capacity is nonnegative and the array of requests is supplied. Refuse zero, negative or oversized quantities. `seatsLeftAfter` returns the count left after processing requests in order. A refusal leaves seats unchanged and processing continues.

1. Predict the count after each request when capacity is five and the queue is `[6, 2, -1, 3]`.
2. Implement `canAccept`. Re-run the checker after compilation. Confirm that the exact fit passes and invalid quantities fail.
3. Implement `seatsLeftAfter`. Store the count outside the loop and pass its current value to `canAccept` for each request.
4. Recompile and run the checker. Confirm that `continue after refusal` passes and that the run ends in `RESULT: ALL PASS`.

## 3. Work three new cases

| Task | Points | Deliverable |
| --- | --- | --- |
| Boundary | 3 | A fixture that catches replacing `<=` with `<`, with its expected and wrong results. |
| Trace | 4 | The trace from step 2, a second trace when the first request becomes `1`, and an invariant. |
| Scope | 3 | A two-request fixture that catches resetting `remaining` at the top of the loop. |

<details><summary>Worked checks</summary>

- **Boundary.** `canAccept(2, 2)` should be true. A strict upper bound makes it false. Award one point for each result and one for the input.
- **Trace.** The first queue leaves `5, 3, 3, 0`. The second leaves `4, 2, 2, 2`. The count stays in `[0, capacity]`. Award two points for the first trace, one for the second, and one for the invariant.
- **Scope.** With four seats and `[3, 2]`, the first request leaves one. The second request must be refused. Resetting to four accepts the second and leaves two. Award one point for the distinguishing inputs, one for both results, and one for explaining the reset.

</details>

<details><summary>Reference implementation</summary>

```java
public class BookingPolicy {
    public static boolean canAccept(int remaining, int requested) {
        return requested > 0 && requested <= remaining;
    }

    public static int seatsLeftAfter(int capacity, int[] requests) {
        int remaining = capacity;
        for (int requested : requests) {
            if (canAccept(remaining, requested)) {
                remaining -= requested;
            }
        }
        return remaining;
    }
}
```

</details>

The grader accepts the reference and rejects the starter and a version that refuses exact fits.
