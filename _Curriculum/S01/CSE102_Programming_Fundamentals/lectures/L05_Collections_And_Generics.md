> [B1-PROG syllabus](../README.md) · [L04](L04_Classes_Invariants_And_Interfaces.md) · [Lab 5](../labs/LAB5_Count_And_Deduplicate.md)

# L05. Choose a collection that matches the question

| | |
| --- | --- |
| **Why this matters** | A batch has ordered requests, repeated IDs, and counts by section. Each question needs a different rule for keeping values. |
| **What you can do afterwards** | Choose a `List`, `Set`, or `Map`. Trace how counts and detected repeats change. Explain fixed element types and reproducible iteration order. |
| **Time and route** | 75 minutes and Lab 5. Trace both collections before implementing the report. |
| **Verified on** | JDK 21.0.7 on Windows 11. The lab reproduces the counts and the repeat order. |

## Before you start

[L03](L03_Arrays_Strings_And_References.md) uses positions and text equality. [L04](L04_Classes_Invariants_And_Interfaces.md) introduces interfaces and choosing implementations that supply their operations.

## The big picture

Keep a list when positions and duplicates matter. Keep a set when you need to know whether you have seen a value. Use a map when a key should lead to a value, like a name leading to a count. These interface names describe the operations you need. The concrete implementation can add an iteration-order guarantee. A type argument describes what can go in each position or each side of a mapping.

```mermaid
flowchart LR
    B["Batch of requests"] -->|preserve order| L["List of inputs"]
    L -->|track membership| S["Set of seen IDs"]
    L -->|associate key with count| M["Map of section counts"]
```

**How to read this diagram.** Begin with a list in input order. Use it to derive one set for the membership question and one map for the counting question.

## 1. Count by key

You have sections `floor`, `balcony`, `floor`, and `box`. You want one total per section. A `Map<String, Integer>` associates a section name with an integer count. `String` names the key type and `Integer` names the value type. Java boxes an `int` into `Integer` when it needs a reference value for the map.

| Next section | Count read with default zero | Count written | Keys in insertion order |
| --- | --- | --- | --- |
| `floor` | 0 | 1 | `floor` |
| `balcony` | 0 | 1 | `floor`, `balcony` |
| `floor` | 1 | 2 | `floor`, `balcony` |
| `box` | 0 | 1 | `floor`, `balcony`, `box` |

Use `counts.put(section, counts.getOrDefault(section, 0) + 1)` for one update. For the report, choose `LinkedHashMap` to preserve key insertion order. Replacing a value for an existing key does not move that key. A plain `HashMap` does not guarantee that order.

<details><summary>Predict two occurrences of a previously missing section</summary>

If `gallery` is absent, the first occurrence reads zero and writes one. The second reads one and writes two. The section appears once in the result with count two.

</details>

## 2. Track repeat order independently from first arrival

For IDs `B, A, A, B, A`, use one set for IDs already seen and a second for IDs you have detected as repeated. `seen.add(id)` returns true when the set changes. Return value false means the key was already there. When that happens, add it to the repeat set. Use `LinkedHashSet` for the repeat set because the report wants the order in which repeats were first detected.

| ID | Was it new? | Repeated IDs so far |
| --- | --- | --- |
| B | Yes | Empty |
| A | Yes | Empty |
| A | No | A |
| B | No | A, B |
| A | No | A, B |

A list can contain `A` more than once. The seen set keeps one `A`. The repeat set keeps one `A` once the algorithm observes its second occurrence. The first-seen order is `B, A`. The order of detected repeats is `A, B`.

<details><summary>Predict the report if the final A becomes C</summary>

The repeated set is still A, B. The new C has one occurrence and does not enter the repeat set.

</details>

## Common misconceptions

- Iterating a map is not the same as iterating the incoming rows. A map has one value for each key it contains.
- A set reports membership. It does not, by itself, show how many times each original value occurred.
- The name `Map` does not promise ordering. Pick an implementation or an explicit sort based on the order the caller needs.

## Key terms

- **List** gives ordered positions and can keep duplicates.
- **Set** distinguishes members from nonmembers and has no repeated elements.
- **Map** associates one value with each key.
- **Generic type argument** describes the element, key or value type in a use of a generic class or interface.

## The lesson on one page

Choose a collection from the operation and the expected output. Use the original list to preserve positions. Use sets to test membership. Use a map for named totals. Document any output-order guarantee and verify it with a fixture where two possible orders differ.

## Self-test

Predict the results before opening the answers.

1. Which collection would you use to keep every request in input order?
2. What should `counts.getOrDefault("box", 0)` return when the key is absent?
3. Given `floor, floor, box`, what map is returned?
4. Given `B, A, A, B`, in what order are repeats discovered?
5. What does `Integer` describe in `Map<String, Integer>`?
6. Would you rely on the order produced by a plain `HashMap` in a test report?

<details><summary>Worked answers</summary>

1. A list.
2. Zero. Reading the default does not insert a key.
3. `floor → 2`, `box → 1`.
4. A, then B.
5. The map's value type. `String` is the key type.
6. No. Use a collection with the specified iteration order or explicitly sort the output.

</details>

**Next:** implement the two reports in [Lab 5](../labs/LAB5_Count_And_Deduplicate.md).

## Reading

- Java SE 21 API, [`List`](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/List.html), [`Set`](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Set.html), [`Map`](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Map.html), and [`LinkedHashMap`](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/LinkedHashMap.html).
