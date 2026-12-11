> [B2-FPV syllabus](../README.md) · [Lesson 4](../lectures/L04_Prove_A_Search_Loop.md)

# Lab 4. Find the first eligible index

Allow two hours. Use Python, TypeScript and Node.js as described in the syllabus. Work from `labs/`. The input is a dense, immutable, nondecreasing list of finite numbers and a finite search key.

1. Find the first index with a value greater than or equal to four in `[1,4,4,4,9]`. Write `low`, `high` and `mid` after each narrowing step. Compare the result with the contract of a search that may return any equal value.
2. Copy [lower_bound.ts](lab4/lower_bound.ts). Implement `lowerBound` with a half-open unresolved interval. Return the array length if no index qualifies. Avoid slicing or scanning the list. An empty list returns zero.
3. Run `python grade.py PATH_TO_YOUR_COPY lab4/check.cjs`. The [checker](lab4/check.cjs) compares against a linear specification for 3,234 small list/key pairs and checks fractional comparisons. On 2,048-element lists it allows up to 24 indexed reads per search, including a search through repeated equal values.
4. For each branch, justify why its discarded region cannot contain the boundary. Then show how the variant changes on a one-element interval. Give the one-element example on which assigning `low = mid` makes no progress.

**Assessment, 10 points.** Three for the trace, four for the checks and three for preservation and termination.

<details><summary>Reference and expected result</summary>

Run `python grade.py lab4/reference/lower_bound.ts lab4/check.cjs` against the [reference](lab4/reference/lower_bound.ts). Expect `PASS: 3234 exhaustive list/key pairs and logarithmic read budget`. When the list is `[4]` and the key is five, `low = mid` would keep `low` at zero. Moving it to `mid + 1` leaves an empty interval and returns one.

</details>
