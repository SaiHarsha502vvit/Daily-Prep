> [B2-FPV syllabus](../README.md) · [Lesson 2](../lectures/L02_Recursion_And_Structural_Induction.md)

# Lab 2. Scale an expression tree

Allow two hours. Work from `labs/` with the tools named in the syllabus. The domain consists of finite, acyclic expression trees of a size and depth the runtime can process.

1. Draw the tree for `3 + (-(2 + 5))`. Evaluate it from its leaves. Then multiply every literal by −2, draw the transformed tree, and predict its evaluation.
2. Copy [expressions.ts](lab2/expressions.ts). Implement `evaluate` and `scaleLiterals`. Use `bigint` throughout. Preserve all constructors and child order when transforming the tree. Leave the input tree unchanged.
3. Run `python grade.py PATH_TO_YOUR_COPY lab2/check.cjs`. Make sure both the direct expected result and the tree property pass.
4. Write a structural induction argument for the scaling law. Include both hypotheses in the addition case and state why the calls terminate on finite trees. Identify one expression constructor that would require a different scaling rule.

**Assessment, 10 points.** Three for the two traces, four for the checked implementation, and three for the proof and counterexample.

<details><summary>Reference and expected result</summary>

Run `python grade.py lab2/reference/expressions.ts lab2/check.cjs` against the [reference](lab2/reference/expressions.ts). Expect `PASS: exact evaluation and 2,400 structural cases`. The first tree evaluates to −4. The transformed tree evaluates to −6 + −(−4 + −10) = 8. If the language adds multiplication, scaling both factors by two scales their product by four.

</details>
