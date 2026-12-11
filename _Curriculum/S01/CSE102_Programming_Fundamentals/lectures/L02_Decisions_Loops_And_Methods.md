> [B1-PROG syllabus](../README.md) · [L01](L01_Source_Values_And_Expressions.md) · [Lab 2](../labs/LAB2_Evaluate_Booking_Requests.md)

# L02. Trace decisions and loops through a booking queue

| | |
| --- | --- |
| **Why this matters** | Each request sees the seating availability left by the previous request. Trace when that value changes so you can predict an entire batch. |
| **What you can do afterwards** | Evaluate a Boolean condition, trace both branches of an `if`, follow an accumulator across iterations, and extract a decision into a method. |
| **Time and route** | 75 minutes for the trace and its variations, then Lab 2. |
| **Verified on** | JDK 21.0.7 on Windows 11. |

## Before you start

[L01](L01_Source_Values_And_Expressions.md) covers reading variables, evaluating expressions and storing results. A comparison also produces a value. Its type is `boolean` and its value is `true` or `false`.

## The big picture

Start with nine free seats. A request for four fits, leaving five. The next request is for six, so it is refused and the five seats remain available. A loop applies this decision to every request. A method names the decision so you can check it without running the whole batch.

```mermaid
flowchart LR
    A["Requested quantity"] --> B{"Positive and fits?"}
    B -->|yes| C["Subtract quantity"]
    B -->|no| D["Keep remaining seats"]
    C --> E["Advance to next request"]
    D --> E
```

**How to read this diagram.** Follow one branch for each request. Both branches continue to the next iteration. Only acceptance changes the seats remaining.

## 1. Give the decision a name

The quantity must be positive and no greater than the seats remaining. Write a method that answers just that question.

```java
static boolean canAccept(int remaining, int requested) {
    return requested > 0 && requested <= remaining;
}
```

The **parameters** `remaining` and `requested` name the inputs inside the method. The caller supplies **arguments**, such as `9` and `4` in `canAccept(9, 4)`. Java assigns those values to the parameters. The return expression computes a `boolean` to give back to the caller. This method neither adjusts the seats nor prints a message.

The first comparison must pass before Java evaluates the right side of `&&`. A zero request fails the first comparison, so the whole condition is false. If four seats remain and the request is four, `4 <= 4` is true. The equality boundary matters because a booking can use the last available seat.

<details><summary>Predict what a strict inequality changes</summary>

`canAccept(4, 4)` should return true. Replacing `<=` with `<` makes it false and refuses the exact fit.

</details>

## 2. Trace the count across the batch

Read `int[] requests = {4, 6, 0, 5, 1};` as five integer values in order. An enhanced `for` loop, `for (int requested : requests)`, supplies one of those values to its body each iteration. Define `remaining` once before the loop so each iteration sees the count left by the previous one.

| Request | Before | Decision | After | Reason |
| --- | --- | --- | --- | --- |
| 4 | 9 | Accept | 5 | Positive and at most nine |
| 6 | 5 | Refuse | 5 | Larger than five |
| 0 | 5 | Refuse | 5 | Zero is not positive |
| 5 | 5 | Accept | 0 | Exact fit |
| 1 | 0 | Refuse | 0 | Larger than zero |

Every accepted request subtracts a positive value no greater than the existing count. Every refused request leaves the count alone. The count stays between zero and the initial capacity after each step. A statement that remains true at those points is an **invariant**.

<details><summary>Trace a refusal followed by a smaller request</summary>

Start with three and requests `[4, 3]`. The first request leaves three seats available. The second uses all three. Leaving the loop after the first refusal would give the wrong result.

</details>

## 3. Compile and compare the trace

Open [BookingQueueDemo.java](../labs/lab2/BookingQueueDemo.java). From `labs/lab2/`, create `build` if needed and run:

```bash
javac -d build BookingQueueDemo.java
java -cp build BookingQueueDemo
```

```text
requested=4 before=9 accepted=true after=5
requested=6 before=5 accepted=false after=5
requested=0 before=5 accepted=false after=5
requested=5 before=5 accepted=true after=0
requested=1 before=0 accepted=false after=0
remaining=0
```

If `<` replaces `<=`, the first three lines agree with the original. Compare the last two requests.

| Request | Seats after the correct rule | Seats after the strict rule |
| --- | --- | --- |
| 5 | 0 | 5 |
| 1 | 0 | 4 |

The fourth line diverges because the exact fit becomes a refusal. The final count tells you something failed. The first different state shows you where to look.

## Common misconceptions

- A refused request ends one iteration. Returning from the batch method would end the entire batch.
- `<=` includes equality. Use a test where the request and remaining seats are equal to detect an accidental `<`.
- Assigning the initial capacity inside the loop resets the count every iteration. Define the accumulator before the loop.

## Key terms

- **Parameter** names a method input. An **argument** supplies a value.
- **Branch** is a path that depends on the result of a condition.
- **Accumulator** carries a result across iterations.
- **Invariant** is a rule that holds at every named step in the trace.

## The lesson on one page

Name the decision and test it separately. For every request, read the current count, decide, and subtract only if it fits. Keep the accumulator outside the loop. Use an exact fit and a refused request followed by a valid one to check the boundaries.

## Self-test

Predict the result before you open the answers.

1. What two facts make `canAccept` true?
2. What does `canAccept(0, 0)` return?
3. Starting with three and requests `[4, 3]`, what does each iteration leave?
4. Give an example where `<` and `<=` differ.
5. Where does the declaration of `remaining` go?
6. Explain why the count cannot become negative with a valid starting capacity.

<details><summary>Worked answers</summary>

1. The request is positive and at most the available seats.
2. False. The request is zero.
3. Three, then zero.
4. Two requested and two remaining. Only `<=` accepts it.
5. Before the loop. Update the variable in the accepted branch.
6. Each accepted request subtracts no more than the available count. Refusals subtract nothing.

</details>

**Next:** implement the rule and write your own fixtures in [Lab 2](../labs/LAB2_Evaluate_Booking_Requests.md).

## Reading

- Java Language Specification, [§14.9 The `if` Statement](https://docs.oracle.com/javase/specs/jls/se21/html/jls-14.html#jls-14.9), [§14.14.2 Enhanced `for`](https://docs.oracle.com/javase/specs/jls/se21/html/jls-14.html#jls-14.14.2), and [§15.23 Conditional-And](https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html#jls-15.23).
