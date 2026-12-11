> [B1-PROG syllabus](../README.md) · [Questions by outcome](#coverage) · [Answer checker](exam_check.py)

# B1-PROG final exam

Allow 90 minutes and work closed book. The paper has 90 points. Write intermediate values for a trace. When you propose a test, give both input and expected output. Open the worked answers when you finish.

## Coverage

| Question | Outcomes | Points |
| --- | --- | --- |
| 1. Expressions and control flow | 1 | 15 |
| 2. Methods and references | 2, 3 | 15 |
| 3. Classes and interfaces | 2, 4 | 15 |
| 4. Collections and order | 3 | 15 |
| 5. Input and failures | 1, 5 | 15 |
| 6. Verification and diagnosis | 6 | 15 |

## 1. Trace the seat counter (15 points)

Assume this code runs inside `main`.

```java
int free = 11 - 3;
for (int request : new int[]{9, 4, 4, 0}) {
    if (request > 0 && request <= free) {
        free -= request;
    }
}
double ratio = 9 / 4;
System.out.println(free + " " + ratio);
```

Give the initial count, the count after each iteration, and the exact output. Explain what changes in the final count if the condition uses `<` instead of `<=`. Explain how `9.0 / 4` would change the output.

<details><summary>Worked answer</summary>

Initial free count eight. After the iterations it is eight, four, zero and zero. Output `0 2.0`. With a strict upper bound, the third request exactly equals the four seats remaining and is refused. Free count ends at four. With `9.0 / 4` the division is floating point, so the ratio shown is `2.25`.

**Grading.** Five points for the trace, three for exact output, four for the strict comparison and trace, and three for the floating-point explanation.

</details>

## 2. Follow two references (15 points)

`a` starts as `new String[]{"A", "B"}`. A method `rename(a)` first runs `labels[1] = "C"` and then `labels = new String[]{"D"}` on its parameter. A caller made `b = Arrays.copyOf(a, a.length)` before the call. Give the contents of both arrays after the call and explain both assignments. Then write the loop condition and comparison for a search that finds the first value equal by text to a non-null `target` in an array that may contain `null` slots.

<details><summary>Worked answer</summary>

`a` reads `[A, C]`, `b` reads `[A, B]`. On entry the caller's reference is copied into the parameter. The slot write changes the same object `a` refers to. Later `labels` points to a different object and the caller's reference is unchanged. The prior copy has its own slots.

Begin at index 0 and keep going while `i < labels.length`. Test `target.equals(labels[i])`. Stop at the first matching index or report `-1` after the loop.

**Grading.** Four points for final arrays, six for the reference and copy explanation, and five for valid bounds, text equality, and first-match behaviour.

</details>

## 3. Design the object boundary (15 points)

Design an inventory class for one show. Capacity is fixed after construction. A positive reservation can be accepted only if there is room. A quote multiplies a quantity by a price given by one of two pricing policies. Give the fields, the invariant, the reservation condition, and an interface method that permits both pricing policies. Explain how you keep a quote from altering reservations.

<details><summary>Worked answer</summary>

Store private final `capacity` and private `reserved`. The invariant is `0 <= reserved <= capacity`. Set reserved to zero in a constructor that rejects negative capacity. Derive availability from `capacity - reserved`. Reserve only when `quantity > 0 && quantity <= capacity - reserved`, then add the quantity to reserved. A refusal makes no update. Define `int centsPerSeat()` on a `PricePolicy` interface. A quote can return `(long) quantity * policy.centsPerSeat()` without assigning to either field. A separate policy implementation may return a different price for the same inventory.

**Grading.** Four points for fields and constructor, four for the invariant and update rule, three for the interface and dispatch, and four for keeping price computation and state changes separate.

</details>

## 4. Choose and trace collections (15 points)

Requests arrive with IDs `R2, R1, R1, R2, R2, R3`. Show the map of counts in first-arrival order and the repeated-ID set in order of first detected repeat. Name implementations that preserve those orders. Explain why the incoming sequence should remain a list.

<details><summary>Worked answer</summary>

The map is `R2 → 3, R1 → 2, R3 → 1`. Repeated IDs are `R1, R2`. Use a `LinkedHashMap` for the counts and a `LinkedHashSet` for the results, with a membership set to detect a repeated arrival. A list keeps all arrivals and their positions, so you can derive repeat order and counts without throwing away events.

**Grading.** Five points for counts and their order, four for the repeated-ID order, four for implementation choices and reasoning, and two for retaining the original list.

</details>

## 5. Handle file and input errors (15 points)

A quantity importer reads three physical lines: `3`, a blank line, and `-1`. Blank lines are ignored and positive integers only are allowed. Say what the method returns or throws. Describe how you would distinguish an unreadable file from invalid content and where resource closing happens. Explain what a successful read of an empty file returns.

<details><summary>Worked answer</summary>

Line 1 adds three to a local list. Line 2 increments the line count without adding a quantity. Line 3 parses as an integer, then violates the domain rule. The importer throws an `IllegalArgumentException` that identifies line 3 and offers no successful list. An `IOException` identifies failure to open or read the file. A try-with-resources scope closes the reader while leaving the block, whether it exits normally or throws. A successfully read empty file returns an empty list.

**Grading.** Five points for the physical trace and reported line, three for describing the two types of failure, four for resource handling and three for the empty-file result.

</details>

## 6. Prove a test distinguishes two versions (15 points)

A batch policy that stops after a refusal and one that continues both pass a test that sends only a too-large request. Design a two-request test that distinguishes them. Name a second bug involving equality and give its distinguishing test. Explain how you would use the first different state in a trace to decide which code to inspect.

<details><summary>Worked answer</summary>

Give three free seats and requests `[4, 3]`. The correct version refuses four, then accepts three and leaves zero. Early stopping leaves three. For equality, use three seats and a single request for three. The correct result is zero, but a strict comparison leaves three. Compare the state immediately after each request. A difference in whether the next iteration runs points to the refusal control flow, while a difference in accepting equality points to the comparison.

**Grading.** Six points for a distinguishing first test with both results, four for an equality test and result, and five for identifying the first differing state and matching it to a code path.

</details>
