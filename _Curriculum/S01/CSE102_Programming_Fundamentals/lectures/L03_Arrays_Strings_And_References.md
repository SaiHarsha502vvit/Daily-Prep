> [B1-PROG syllabus](../README.md) · [L02](L02_Decisions_Loops_And_Methods.md) · [Lab 3](../labs/LAB3_Search_And_Copy_Seat_Labels.md)

# L03. Know which array a Java variable refers to

| | |
| --- | --- |
| **Why this matters** | A caller wants a snapshot of the old seat labels. An assignment that gives a second variable the same array won't preserve the old labels. |
| **What you can do afterwards** | Use indices safely, trace array references through method calls, distinguish text equality from reference identity, and copy an array before changing it. |
| **Time and route** | Core 75 minutes. Trace the two arrays first, then run the demo and implement Lab 3. |
| **Verified on** | JDK 21.0.7 on Windows 11. |

## Before you start

[L02](L02_Decisions_Loops_And_Methods.md) introduces argument values and tracing each iteration. An array brings a fixed number of positions into one object. Its first position has index zero. An array of length two has positions `0` and `1`.

## The big picture

An array variable holds a reference to an array object. Two variables can hold references to the same array. If you write into one of its positions through either variable, both variables still refer to that changed array. Copying the array creates a second set of positions. Passing an array to a method copies the reference value into the parameter. Changing the parameter later does not change the caller's variable.

```mermaid
flowchart LR
    A["original"] -->|refers to| C["Array with A1 and A2"]
    B["labels parameter on entry"] -->|copied reference| C
    D["snapshot"] -->|refers to| E["Separate copy with A1 and A2"]
```

**How to read this diagram.** Boxes on the left name variables. Arrows show which object each variable can reach. The snapshot has a different array object, so changing a position in the original cannot change the snapshot's positions.

## 1. Read the position before reading the text

You need to find the first occurrence of a label in an array. Each iteration reads `labels[i]` only after testing `i < labels.length`. Length counts positions, so length itself is one past the last valid index.

| Array `labels` | Index tested | What happens |
| --- | --- | --- |
| `[A1, A2]` | `0` | Reads `A1` |
| `[A1, A2]` | `1` | Reads `A2` |
| `[A1, A2]` | `2` | The loop must stop before this read. An access here would throw. |
| `[]` | `0` | The loop stops without reading a position. |

When the target is non-null, use `target.equals(labels[i])`. That tests the text, and it returns `false` when the candidate is `null`. `==` tests whether the operands refer to the same object. Two strings with the same characters can be different objects. The demo constructs a separate object on purpose so you can see the difference in a run.

<details><summary>Predict what happens with a missing label</summary>

For the array `[null, A2]` and a non-null search target of `A2`, `target.equals(labels[0])` gives false. Calling `labels[0].equals(target)` would throw a `NullPointerException` instead.

</details>

## 2. Change the object, then change the reference

Open [SeatLabelsDemo.java](../labs/lab3/SeatLabelsDemo.java). Name the original array O and the copied array S. The letters identify objects in the trace, not Java variables.

| Step | Caller `original` | Parameter `labels` | Contents of O | Contents of S |
| --- | --- | --- | --- | --- |
| Before calling the method | O | Out of scope | `[A1, A2]` | `[A1, A2]` |
| Method entry | O | O | `[A1, A2]` | `[A1, A2]` |
| `labels[0] = "B1"` | O | O | `[B1, A2]` | `[A1, A2]` |
| `labels = new String[]{"C1", "C2"}` | O | New array | `[B1, A2]` | `[A1, A2]` |

The first assignment changes a position in O. The second changes what `labels` refers to. Only the first operation affects what the caller sees by reading O. Java passed the reference by value, so reassigning the parameter changes its local copy of that reference.

<details><summary>Predict what changes with an assignment instead of a copy</summary>

If `snapshot = original`, both names refer to O. Updating O's first position then makes both reads show `[B1, A2]`. With `Arrays.copyOf`, the outer array and its positions are separate. The element references are copied as values. For mutable elements, changing a shared element itself could still be visible in both arrays.

</details>

## 3. Run and compare

From `labs/lab3/`, create `build` if needed, then run:

```bash
javac -d build SeatLabelsDemo.java
java -cp build SeatLabelsDemo
```

```text
inside=[C1, C2]
original=[B1, A2]
snapshot=[A1, A2]
same reference=false
same text=true
```

The labels inside the method come from the new array. The original still points to O and reveals the earlier write. Separate string objects can still match by text.

## Common misconceptions

- Passing an array into a method gives the method another reference to the array. The reference variable in the caller cannot be reassigned by changing the parameter.
- A copy of an array of references gives you new positions. It copies the element references, so it does not clone the element objects.
- Checking a string against another string with `==` answers an identity question. Use `.equals` for their text.

## Key terms

- **Index** names one position in an array.
- **Reference** is a value that refers to an object, or `null` when it refers to none.
- **Aliasing** happens when more than one variable or position refers to the same object.
- **Shallow copy** creates a new container and copies its stored values without copying the objects those values refer to.

## The lesson on one page

Track variable names separately from the objects they refer to. Reassignment redirects one variable. Mutating an array changes the shared object. Check bounds before indexing. Define text equality before writing a search and create a distinct array when the caller needs to preserve the original positions.

## Self-test

Predict each answer before opening the solution.

1. What are the valid indices for length three?
2. Which test compares two non-null strings by text?
3. What happens to `a` after `b = a` and then `b[0] = "X"`?
4. What changes if a method assigns a new array to its parameter?
5. What does a shallow copy preserve when the elements are mutable objects?
6. How should a method find a non-null label when some slots are `null`?

<details><summary>Worked answers</summary>

1. `0`, `1` and `2`.
2. `a.equals(b)`.
3. `a[0]` reads `"X"` because both names still refer to the same array.
4. Only the method's parameter is redirected. The caller's reference remains the same.
5. It creates separate positions, but both arrays can still point at the same mutable elements.
6. Use the non-null target as the receiver of `.equals` while scanning valid indices.

</details>

**Next:** implement a text search and replacement that preserves the input in [Lab 3](../labs/LAB3_Search_And_Copy_Seat_Labels.md).

## Reading

- Java Language Specification, [Chapter 10 Arrays](https://docs.oracle.com/javase/specs/jls/se21/html/jls-10.html), [§15.21.3 Reference Equality Operators](https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html#jls-15.21.3), and the Java SE 21 [`String.equals` API](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/String.html#equals(java.lang.Object)).
