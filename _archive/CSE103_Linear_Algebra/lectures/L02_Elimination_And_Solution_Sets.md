> [B2-LA syllabus](../../../_Curriculum/S01/CSE103_Linear_Algebra/README.md) · [Lesson 1](L01_Vectors_Bases_And_Coordinates.md) · [Lab 2](../../../_Curriculum/S01/CSE103_Linear_Algebra/labs/LAB2_Classify_Linear_Systems.md)

# L02. What survived elimination?

| | |
| --- | --- |
| **Why this matters** | A solver must distinguish a duplicate constraint, a genuinely missing constraint and contradictory data. Counting rows alone does not do this. |
| **Learning outcomes** | Use legal row operations, read coefficient and augmented pivots and derive the solution set. |
| **Time and route** | Worked reduction 40 minutes · Classification 25 minutes · Lab two hours. |
| **Tested with** | The lab uses the Python standard library to preserve exact fractions. It checks systems with row swaps, dependent rows, free variables and contradictions. |

## Before you start

In an augmented matrix, every row is an equation. The last entry is its right-hand side. Swapping rows, multiplying a row by a nonzero scalar and adding a multiple of a different row are reversible. Each original solution satisfies the modified equations because the operation combines or rearranges equations it already satisfies. The inverse operation gives the converse. Apply each operation to the entire row, including the right-hand side.

A pivot is a row's leading nonzero entry. In row echelon form, pivots move strictly to the right as you go down, and zero rows sit at the bottom. To reduce the whole matrix, start with the first row unused and examine columns from left to right.

1. Scan the current column from the first unused row down. If all scanned entries are zero, move to the next column.
2. Swap a row with a nonzero entry into the first unused position. Divide that row by the entry to make the pivot one.
3. Use the pivot row to clear the other entries in that column. Mark the pivot row used and move to the next column.

Apply the same procedure to the right-hand-side column if unused rows remain. A pivot there creates a row whose coefficient entries are all zero and whose right-hand side is one.

## The big picture

```mermaid
flowchart LR
  A["augmented equations"] --> B["reduce using reversible row operations"]
  B --> C["check the augmented column for a contradiction"]
  C -->|consistent| D["read pivot and free variables"]
  C -->|contradiction| E["empty solution set"]
```

**How to read this diagram.** Follow the transformed equations. First decide whether any assignment can satisfy them. Then use the coefficient pivots to distinguish unique and parameterized solutions.

## Predict what the second equation adds

Take $x+y=2$ and $2x+2y=5$. Predict whether the second equation constrains a leftover degree of freedom or contradicts the first.

<details><summary>Worked reduction</summary>

| Operation | First row | Second row | Reading |
| --- | --- | --- | --- |
| Start | `1 1 / 2` | `2 2 / 5` | Same left side up to a factor of two. |
| Subtract twice row 1 from row 2 | `1 1 / 2` | `0 0 / 1` | The second row demands $0=1$. |
| Clear above the augmented pivot | `1 1 / 0` | `0 0 / 1` | Canonical reduced form still contains the contradiction. |

The slash separates coefficients and right-hand side. In the last step, row 1 is replaced by row 1 minus twice row 2. For classification the contradiction is already visible after the second step.

</details>

## Name what a pivot establishes

| Reduced system | Interpretation |
| --- | --- |
| A row has zero coefficients and a nonzero right-hand side | No solution. |
| No contradiction and every coefficient column has a pivot | One solution. |
| No contradiction and at least one coefficient column has no pivot | Infinitely many solutions over the rationals or reals. |

The rank equals the number of pivots in any row echelon form. Reversible row operations preserve the dimension of the column space, so that count is invariant. The augmented rank equals the coefficient rank for a consistent system. It is one higher exactly when the right-hand-side column supplies a pivot, which signals a contradiction. In a consistent system, choose the free variables first, then read each pivot variable from its reduced equation. For $x+2y=4$, the solution is $(x,y)=(4-2t,t)$ with free parameter $t$. Over a finite field a free variable can take only finitely many values. For example, $x=0$ with $y$ free over $\mathbb F_2$ has two solutions.

## Independent practice

The second equation becomes $2x+2y=4$. Predict the new row and explain why adding the third equation $y=1$ then gives a unique solution.

<details><summary>Worked answer</summary>

The second row reduces to zeros, so the first equation alone leaves $y$ free. The new equation supplies a pivot in the second coefficient column and fixes $y=1$. The first equation then gives $x=1$. The solution set is $\{(1,1)\}$.

</details>

## Common misconceptions

A row with zero coefficients is an identity only if its right-hand side is zero. A nonzero right-hand side gives a contradiction. When a pivot candidate is zero, look for a nonzero entry below it before declaring that column free.

## Key terms

| Term | Meaning |
| --- | --- |
| Augmented matrix | Coefficient matrix together with the right-hand side. |
| Pivot | Leading nonzero entry of a nonzero row in echelon form. |
| Free variable | Variable whose coefficient column has no pivot in a consistent system. |
| Reduced row echelon form | Echelon form with unit pivots and zeros elsewhere in each pivot column. |

## Self-test

1. Which row operations preserve the solution set?
2. What equation does `0 0 / 1` represent?
3. Can three equations in two variables be consistent?
4. Which variables can you assign first in a consistent system?
5. How do the ranks of the coefficient and augmented matrices differ when the system is inconsistent?

<details><summary>Worked answers</summary>

1. Swaps, multiplication by a nonzero scalar, and addition of a multiple of another row.
2. $0=1$.
3. Yes. For example, the first two equations can imply the third.
4. You can assign the free variables first.
5. The augmented column supplies one additional pivot, so the augmented rank is one higher.

</details>

## On one page

Apply each reversible operation to the entire equation. Check for contradiction before counting free variables. Return to the original equations to check a proposed solution or parameterization.

**Next:** [Implement exact elimination](../../../_Curriculum/S01/CSE103_Linear_Algebra/labs/LAB2_Classify_Linear_Systems.md).
