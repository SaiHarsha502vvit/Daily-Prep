> [B2-FPV syllabus](../README.md) · [Lesson 2](L02_Recursion_And_Structural_Induction.md) · [Lab 3](../labs/LAB3_Prove_A_Fold_Law.md)

# L03. A fold abstracts the loop. Its contract fixes the order.

| | |
| --- | --- |
| **Why this matters** | A generic traversal can compute sums, format results or build new states. Two traversals with the same types can still call their callbacks in different orders. |
| **Learning outcomes** | Read a generic signature, trace a fold, and prove a relation between a mapped list and a folded list under explicit assumptions. |
| **Time and route** | Trace and type parameters 30 minutes · Fusion proof 35 minutes · Lab two hours. |
| **Tested with** | The lab's TypeScript checker exercises compile-time constraints and Node.js runs the order and law examples. |

## Before you start

A function can receive another function as an argument. A type parameter names a type that the caller's use determines. A fold has one type for the items and another for the accumulator, so folding words can build a number or a report.

## The big picture

```mermaid
flowchart LR
  A["initial state"] --> B["step with first item"]
  B --> C["step with second item"]
  C --> D["step with third item"]
  D --> E["final state"]
```

**How to read this diagram.** Follow the state through the callback at each index. Even if the items have the same type as the accumulator, their roles differ. Each callback uses the state produced by its immediate predecessor.

## Predict the state sequence

Take subtraction as the callback and start at ten. Predict the fold over the dense sequence `[3, 1, 2]` and the result for an empty sequence.

<details><summary>Worked trace</summary>

| Index | Item | Old state | New state |
| ---: | ---: | ---: | ---: |
| 0 | 3 | 10 | 7 |
| 1 | 1 | 7 | 6 |
| 2 | 2 | 6 | 4 |

An empty fold performs zero callbacks and returns ten. A fold with the opposite association could evaluate `3-(1-(2-10))` and obtain −6. The type of subtraction is the same in both cases. The traversal contract determines the result.

</details>

## Derive the fusion law

Let $F(xs,z,s)$ be a left fold over sequence $xs$, starting at $z$ with callback $s$. Let $M(xs,g)$ map each item with $g$. For finite dense sequences and total pure callbacks, the following results agree.

| Execution | Callback on item $x$ with current state $a$ |
| --- | --- |
| Map all items first, then fold the mapped values | The map computes $g(x)$ and the fold applies $s(a,g(x))$. |
| Fold once with a composed callback | The fold applies $(a,x)\mapsto s(a,g(x))$. |

Both executions start from $z$. Induct on the number of processed items. If their states agree after the first $i$ items, the next compositional step applies the same $g$ to item $i$ and the same $s$ to the equal state and mapped item. Therefore the states still agree. After all items they return the same result.

A compiler can verify that $s$ consumes the output type of $g$. Additional reasoning establishes purity and order. A fused evaluator can avoid constructing an intermediate array. The proof concerns the returned result under the stated assumptions.

## Independent practice

Suppose `g` appends `"map"` to a log and `s` appends `"step"` to the same log. Predict both logs for two items.

<details><summary>Worked answer</summary>

Mapping the whole sequence first gives `map, map, step, step`. The fused traversal gives `map, step, map, step`. The ordering is observable because the callbacks write outside the return values. That violates the purity assumption of the law.

</details>

## Common misconceptions

Giving a function type parameters does not specify loop order. Declaring an array `readonly` describes the caller-facing interface. A function may use an internal fresh accumulator when it leaves the supplied values untouched and its behavior is determined by its inputs.

## Key terms

| Term | Meaning |
| --- | --- |
| Higher-order function | A function that receives or returns a function. |
| Parametric polymorphism | A definition works for a type parameter chosen by its use. |
| Left fold | An accumulation that processes items in left-to-right order. |
| Fusion | Compose stages into one traversal, preserving the intended result under stated conditions. |

## Self-test

1. What does an empty fold return? 2. Must item and state types match? 3. What constrains the callback's return type? 4. Which hypothesis makes the log example invalid as a proof of the fusion law? 5. Why test with subtraction or formatting as well as addition?

<details><summary>Worked answers</summary>

1. The initial state. 2. No, each has its own type parameter. 3. The function signature requires the same state type. 4. Purity. 5. A noncommutative operation makes order observable, while addition can conceal a reversal on many test inputs.

</details>

## On one page

State the input and accumulator types independently. Trace state after each item. Prove a law over the sequence prefixes. Use a noncommutative case to check order and record the conditions under which a transformation preserves behavior.

**Next:** [Compile and test a generic fold](../labs/LAB3_Prove_A_Fold_Law.md).
