> [Programme](../../PROGRAMME.md) · Term B2 · Course folder CSE206

# B2-FPV. Functional Programming and Verification

A programme can pass a set of fixtures and still violate its contract. Derive the contract first, then use the function's structure to argue that it holds. Use lab checks to connect the argument to a running implementation.

The module reference covers functional programming, polymorphic types and correctness of imperative and functional programs. This adaptation uses TypeScript tagged unions, immutable values, generic functions and written proofs. The 120-minute written assessment follows the format stated for IN0003. [TUM module catalogue, IN0003](https://www.tum.de/fileadmin/user_upload_87/gi32rab/17_274_V20231_Module_Catalog_B.Sc._Management_and_Technology_20250729.pdf#page=103)

## Prerequisites and tools

Complete B1-PROG and study the proof and induction material in B1-DISC. If JavaScript is new, read the language primer before the first lab. Compile labs with TypeScript 6 and run them with Node.js 22 or later. Python 3.10 or later runs the grader. [JavaScript foundations](../../../16_JavaScript/01_JS_Foundations.md) · [TypeScript foundations](../../../17_TypeScript/01_TS_Foundations.md)

**Status.** The assessed path is complete.

## Intended outcomes

1. Express success and failure with explicit types and define a pure transition.
2. Use structural recursion and induction to justify a function on a recursive data type.
3. Use parameterized types and higher-order functions without imposing costs or properties the type alone cannot guarantee.
4. Derive a loop invariant, preservation argument and decreasing variant for an imperative implementation.
5. Separate the verified domain from untyped inputs and compose checked modules while preserving each module's contract.

## Study sequence

| Weeks | Unit | Evidence |
| --- | --- | --- |
| 1–3 | Values, explicit alternatives and purity | Trace a booking transition and distinguish cases with the compiler and runtime checks. Use [Lesson 1](lectures/L01_Pure_Transitions.md) and [Lab 1](labs/LAB1_Check_A_Pure_Transition.md). |
| 4–6 | Recursive types and structural induction | Derive and test a scaling law. [Lesson 2](lectures/L02_Recursion_And_Structural_Induction.md) · [Lab 2](labs/LAB2_Check_A_Recursive_Transformation.md) |
| 7–9 | Higher-order functions and polymorphism | Check ordering and prove a fusion law. [Lesson 3](lectures/L03_Generic_Folds_And_Laws.md) · [Lab 3](labs/LAB3_Prove_A_Fold_Law.md) · [Sheet 1](exercises/SHEET1_Functions_Trees_And_Folds.md) |
| 10–12 | Imperative correctness | Show initiation, preservation, exit and termination. [Lesson 4](lectures/L04_Prove_A_Search_Loop.md) · [Lab 4](labs/LAB4_Check_A_Loop_Invariant.md) |
| 13–15 | Modules and verified boundaries | Compose a decoder and transition and prove the batch law. [Lesson 5](lectures/L05_Verify_A_Module_Boundary.md) · [Lab 5](labs/LAB5_Check_An_Untyped_Boundary.md) · [Sheet 2](exercises/SHEET2_Invariants_And_Composition.md) |

Labs count for 20% (4% per lab), the two homework sheets for 15% (7.5% each), the [booking batch project](project/PROJECT_Verify_A_Booking_Batch.md) for 25%, and the [120-minute exam](exam/EXAM.md) for 40%. Each assessment gives expected evidence and marking criteria. Before Lab 1, read the examples on discriminated unions and exhaustiveness. [TypeScript Handbook on narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions)

## Verification

On Windows, TypeScript 6.0.3, Node.js 22.13.0 and Python 3.13 ran all five lab references and the project. Each checker rejected the starter and one deliberately incorrect implementation. The checks include 900 booking transitions, 2,400 expression-tree and factor combinations, 3,234 list and key pairs, and all seven splits of the project fixture. The generic fold also has compiler checks. Independent reviewers solved the tasks and tried intentionally wrong submissions. The updated graders check invalid release quantities, exact large literals and tree positions, callback arity, bounded searches over duplicates, and untyped record edge cases. The worked proofs state the assumptions that extend the arguments beyond those fixtures.
