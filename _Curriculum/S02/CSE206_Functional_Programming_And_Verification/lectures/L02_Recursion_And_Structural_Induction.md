> [B2-FPV syllabus](../README.md) · [Lesson 1](L01_Pure_Transitions.md) · [Lab 2](../labs/LAB2_Check_A_Recursive_Transformation.md)

# L02. Use the shape of the input to organize the proof

| | |
| --- | --- |
| **Why this matters** | Recursive functions describe operations on every possible expression. Their branches tell you where a proof needs an assumption about a smaller expression. |
| **Learning outcomes** | Define a recursive type, trace an evaluator and prove that a tree transformation preserves a stated relation. |
| **Time and route** | Worked tree 30 minutes · Induction and termination 40 minutes · Lab two hours. |
| **Tested with** | The lab uses TypeScript and Node.js with exact `bigint` arithmetic, named expected results and a bounded enumeration of trees. |

## Before you start

A tagged union can describe a leaf or a node. A literal stores a number. A negation stores one child. An addition stores two children. A finite acyclic tree has a positive node count, and every child has fewer nodes than its parent.

## The big picture

```mermaid
flowchart TD
  A["add"] --> B["literal 3"]
  A --> C["negate"]
  C --> D["add"]
  D --> E["literal 2"]
  D --> F["literal 5"]
```

**How to read this diagram.** The root describes the last operation evaluated. Read each leaf, combine the child results at each parent, and finish at the root. A transformation that changes only literal values follows the same tree shape.

## Predict evaluation and scaling

Define $E(t)$ as the numeric result of tree $t$. Define $S_k(t)$ as the tree whose literals have been multiplied by $k$. Before reading the result, predict $E(t)$ and $E(S_{-2}(t))$ for the diagram.

<details><summary>Worked trace</summary>

| Subtree | Evaluation | Evaluation after scaling each literal by −2 |
| --- | ---: | ---: |
| Literal 3 | 3 | −6 |
| Inner addition | $2+5=7$ | $-4-10=-14$ |
| Negation | $-7$ | $-(-14)=14$ |
| Root addition | $3-7=-4$ | $-6+14=8$ |

The transformed evaluation is $(-2)\times(-4)=8$. We still need a derivation that applies to other trees and factors.

</details>

## Prove the law by constructor

Claim $E(S_k(t))=kE(t)$ for every finite expression tree $t$ and integer $k$. Fix an arbitrary $k$. Prove the claim for each way to construct $t$.

| Constructor | Hypothesis available | Reasoning |
| --- | --- | --- |
| Literal $x$ | None | The transformed literal stores $kx$, which evaluates to $kx$. |
| Negate $u$ | $E(S_k(u))=kE(u)$ | Negating the transformed evaluation gives $-kE(u)=k(-E(u))$. |
| Add $u,v$ | One scaling equality for each child | Combining gives $kE(u)+kE(v)=k(E(u)+E(v))$. |

Each recursive call receives a child. The node count strictly decreases along a call chain and is bounded below, so evaluation and transformation terminate in the mathematical model. The JavaScript engine has a finite call stack. Deep enough inputs can exceed it even for a terminating definition, which is a separate condition of using the implementation.

## Independent practice

Extend the expression type with multiplication. Predict what happens if the same transformation scales every literal by two. Give a counterexample and explain which proof step stops working.

<details><summary>Worked answer</summary>

The expression $3\times4$ evaluates to 12. Scaling both literals by two yields $6\times8=48$, while twice the original value is 24. The child hypotheses give one factor of two from each transformed child. The product therefore has two factors of two. The distributivity step used for addition has no corresponding scaling identity for two scaled factors.

</details>

## Common misconceptions

An induction hypothesis is a claim about the children when proving the parent case. Termination needs a measure that decreases on those child calls. Tests can catch an error in one constructor, and the induction argument explains why handling all constructors establishes the law.

## Key terms

| Term | Meaning |
| --- | --- |
| Recursive type | A type with a constructor that contains another value of the same type. |
| Structural recursion | Recursive calls follow smaller pieces of the input structure. |
| Structural induction | Prove each constructor case using the claim for its children. |
| Measure | A value used to justify progress toward a base case. |

## Self-test

1. Which constructor needs two induction hypotheses? 2. What is the measure here? 3. What happens when the scaling factor is zero? 4. Why does arithmetic precision matter to the code's relation to the proof? 5. Can a compiler prove the scaling law from the shared type of both implementations?

<details><summary>Worked answers</summary>

1. Addition. 2. The number of nodes. 3. Each literal becomes zero, so the whole expression evaluates to zero. 4. The proof uses exact addition and multiplication. Floating-point rounding can change the equality. 5. The types describe shape and input/output compatibility. The arithmetic relation requires further reasoning.

</details>

## On one page

Follow the constructors to define the function. State a measure that gets smaller on every recursive call. For each constructor, prove the relation using precisely the hypotheses available for its children.

**Next:** [Check the recursive transformation](../labs/LAB2_Check_A_Recursive_Transformation.md).
