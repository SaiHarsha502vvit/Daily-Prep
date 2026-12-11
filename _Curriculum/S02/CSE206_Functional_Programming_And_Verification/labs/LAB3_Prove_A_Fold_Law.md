> [B2-FPV syllabus](../README.md) · [Lesson 3](../lectures/L03_Generic_Folds_And_Laws.md)

# Lab 3. Build a generic fold and check its order

Allow two hours. Work from `labs/`. A fold consumes a dense array in index order and updates an accumulator. Each invocation of its callback returns a value in the same accumulator type. Map calls `convert` exactly once per item, passes exactly one argument each time, visits items in order and leaves the source array untouched.

1. Trace `foldLeft([3, 1, 2], 10, (a, x) => a - x)`. Record the state before and after each call. Compare with a right fold that applies subtraction as item minus the rest.
2. Copy [folds.ts](lab3/folds.ts). Implement `foldLeft` and `mapWithFold`. Build `mapWithFold` with `foldLeft`. A fresh array can serve as the internal accumulator. Keep input and output type parameters distinct. Use neither type assertions nor `any`.
3. Run `python grade.py PATH_TO_YOUR_COPY lab3/check.ts`. The [checker](lab3/check.ts) type-checks invalid calls marked with `@ts-expect-error`, then runs valid calls. The compile-only function is intentionally never invoked. Inspect the source to verify that `mapWithFold` uses `foldLeft` and that neither implementation uses `any` or type assertions.
4. Show the fold-map law on a three-item fixture and explain why its proof needs pure callbacks. Find an accumulator operation that exposes a reversal or an element that was visited twice.

**Assessment, 10 points.** Three for the order trace, four for the implementation and checks, and three for the law and a distinguishing case.

<details><summary>Reference and expected result</summary>

Run `python grade.py lab3/reference/folds.ts lab3/check.ts` against the [reference](lab3/reference/folds.ts). Expect `PASS: fold order, polymorphic state, map law and compiler constraints`. A left fold computes `((10-3)-1)-2=4`. The right-fold expression in the question gives `3-(1-(2-10))=-6`. The local output array is created inside each map call, so the construction need not change any input array.

</details>
