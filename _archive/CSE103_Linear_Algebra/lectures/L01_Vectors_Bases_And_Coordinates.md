> [B2-LA syllabus](../../../_Curriculum/S01/CSE103_Linear_Algebra/README.md) · [Lab 1](../../../_Curriculum/S01/CSE103_Linear_Algebra/labs/LAB1_Coordinates_In_An_Ordered_Basis.md)

# L01. One vector, two descriptions

| | |
| --- | --- |
| **Why this matters** | To reconstruct a vector from its coordinates, you need the ordered basis. A sensor can report different numbers for the same displacement if you change its coordinate convention. |
| **Learning outcomes** | Reconstruct a vector from coordinates, solve for coordinates in an ordered basis and distinguish unique representation from mere membership in a span. |
| **Time and route** | Coordinate trace 35 minutes · Independence proof 25 minutes · Lab 90 minutes. |
| **Tested with** | The Python lab checks exact fractions, changes of basis order and dependent inputs. The written argument covers all real two-dimensional vectors for a basis. |

## Before you start

A linear combination of vectors $u$ and $v$ is $\alpha u+\beta v$. Its possible outputs form their span. The pair is linearly independent if $\alpha u+\beta v=0$ forces $\alpha=\beta=0$. A basis is an independent list that spans the whole space under consideration. In this lesson the space is $\mathbb R^2$. We write its vectors in familiar Cartesian coordinates while solving for their coefficients in another basis.

## The big picture

```mermaid
flowchart LR
  X["coefficients alpha and beta"] --> P["scale each basis vector"]
  B["ordered basis u and v"] --> P
  P --> Y["add to reconstruct the target vector"]
  Y -->|solve the two equations| X
```

**How to read this diagram.** Going forward means reconstructing the vector. Going back means finding its coordinates. The ordered basis is part of both calculations.

## Predict a coordinate pair

Let $u=(2,1)$, $v=(1,2)$ and $w=(5,4)$. Predict whether $(5,4)$ itself gives the coefficients of $w$ in the ordered basis $(u,v)$.

<details><summary>Worked trace</summary>

| Step | Equation or result | Why |
| --- | --- | --- |
| Name the unknowns | $w=\alpha u+\beta v$ | Coefficients multiply the ordered columns. |
| Compare components | $2\alpha+\beta=5$, $\alpha+2\beta=4$ | Sum the x and y components separately. |
| Eliminate $\beta$ | $3\alpha=6$ | Twice the first equation minus the second. |
| Recover both | $\alpha=2$, $\beta=1$ | Substitute into the first equation. |
| Reconstruct | $2(2,1)+(1,2)=(5,4)$ | Compare against the target, not the coefficient pair. |

The numbers $(5,4)$ are the target's coordinates in the standard basis. In $(u,v)$, the coordinate pair $(2,1)$ is tied to the order $(u,v)$. Swapping the basis vectors gives coordinates $(1,2)$ for the same $w$.

</details>

## Explain uniqueness

Spanning ensures that every target vector has coordinates. To prove uniqueness, suppose $\alpha u+\beta v=\alpha' u+\beta' v$. Subtract to obtain $(\alpha-\alpha')u+(\beta-\beta')v=0$. Independence forces both differences to be zero, so the pairs are equal.

| Ordered pair | Target | Possible coefficient pairs |
| --- | --- | --- |
| $(2,1),(1,2)$ | $(1,0)$ | Exactly one, $(2/3,-1/3)$. |
| $(1,0),(2,0)$ | $(3,0)$ | Infinitely many, since $\alpha+2\beta=3$. |
| $(1,0),(2,0)$ | $(0,1)$ | None. The second component is zero for every combination. |

For the pair $((2,1),(1,2))$ and any target $(a,b)$, solve $2\alpha+\beta=a$ and $\alpha+2\beta=b$. Twice the first equation minus the second gives $3\alpha=2a-b$. Twice the second minus the first gives $3\beta=2b-a$. Both coefficients are defined for every real $(a,b)$, and the zero target forces both to vanish. This establishes spanning and independence. For $(a,b)=(1,0)$, the coefficients are $(2/3,-1/3)$.

## Independent practice

Take $u=(0,1)$ and $v=(1,0)$. Compute the coordinates of $(2,3)$. Explain what is wrong with treating a zero first component as evidence of dependence.

<details><summary>Worked answer</summary>

Solve $\alpha(0,1)+\beta(1,0)=(2,3)$. Reading components gives $\beta=2$ and $\alpha=3$, so the ordered coordinates are $(3,2)$. The pair spans the plane and a zero linear combination forces both coefficients to zero. A particular elimination strategy may need to switch equations.

</details>

## Common misconceptions

A zero component in a basis vector is allowed. For example, $(0,1)$ and $(1,0)$ are independent. A list containing the zero vector is dependent because you can give the zero vector coefficient one and all other vectors coefficient zero.

## Key terms

| Term | Meaning |
| --- | --- |
| Span | Set of all linear combinations. |
| Independence | Only all-zero coefficients combine to zero. |
| Ordered basis | Independent spanning list whose order fixes coefficient positions. |
| Coordinates | Coefficients used to reconstruct a vector in a basis. |

## Self-test

1. Which basis property guarantees a representation for every target?
2. Which property guarantees uniqueness?
3. What happens to the coefficients when you swap the basis vectors?
4. Why does a target in the span of a dependent pair have multiple representations?
5. How can you check a claimed coefficient pair?

<details><summary>Worked answers</summary>

1. Spanning.
2. Independence.
3. The two coefficients exchange positions.
4. Add any nonzero coefficient pair that reconstructs the zero vector to an existing solution. The new pair reconstructs the same target.
5. Reconstruct the vector and compare its components with the target.

</details>

## On one page

Write down the ordered basis. Solve for the weights of its columns. Reconstruct the target to check the result. State why a solution exists and why the same weights are forced.

**Next:** [Check exact change-of-basis calculations](../../../_Curriculum/S01/CSE103_Linear_Algebra/labs/LAB1_Coordinates_In_An_Ordered_Basis.md).
