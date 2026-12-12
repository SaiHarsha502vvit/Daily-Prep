> [B2-LA syllabus](../../../_Curriculum/S01/CSE103_Linear_Algebra/README.md) · [Lesson 2](L02_Elimination_And_Solution_Sets.md) · [Lab 3](../../../_Curriculum/S01/CSE103_Linear_Algebra/labs/LAB3_Check_Rank_And_Determinant.md)

# L03. What a linear map preserves and loses

| | |
| --- | --- |
| **Why this matters** | A calibration can report two numbers while measuring only one independent direction. Rank tells you how many directions survive. For a square map, the determinant also tells you how the map changes signed area or volume. |
| **Learning outcomes** | Build a matrix from basis images, find bases for its image and kernel, classify injectivity and surjectivity, and recover a determinant after elimination. |
| **Time and route** | Basis images 25 minutes · Rank and kernel 35 minutes · Determinants 35 minutes · Lab two hours. |
| **Tested with** | The Python lab uses exact fractions. Its checker compares elimination with independent calculations on small square and rectangular matrices. |

## Before you start

Review [ordered bases](L01_Vectors_Bases_And_Coordinates.md) and [row elimination](L02_Elimination_And_Solution_Sets.md). In the standard basis of $F^n$, the vector $e_j$ has one in position $j$ and zeros elsewhere. Here $F$ denotes a field, so every nonzero scalar has a multiplicative inverse. The worked calculations use the real numbers. The lab restricts all input entries to the rationals so that the arithmetic is exact.

## The big picture

A linear map sends input vectors to output vectors. The images of a basis determine every output. The **kernel** collects input directions that disappear. The **image** collects outputs the map can reach. Elimination tells you the dimensions of both spaces. When the input and output dimensions agree, the determinant also records signed volume scaling.

```mermaid
flowchart LR
  B["images of input basis vectors"] -->|place in columns| A["matrix A"]
  A -->|solve Ax = 0| K["kernel: directions sent to zero"]
  A -->|find independent original columns| I["image: reachable outputs"]
  A -->|for a square matrix| D["determinant: signed volume scale"]
```

**How to read this diagram.** Start with a rule and build its matrix in the chosen bases. Then use that same matrix to answer different questions. The kernel describes the input space. The image describes the output space.

## Predict which inputs become indistinguishable

A calibration reports $T(x,y,z)=(x+2z,y-z,2x+4z)$. Compare its output at $(0,0,0)$ and $(-2,1,1)$. If the outputs agree, can a decoder recover the original input from the reading?

<details><summary>Worked trace</summary>

Both outputs are $(0,0,0)$. The second input differs from the first along the nonzero vector $(-2,1,1)$. Adding any multiple of this vector to an input preserves its output. The calibration loses one independent direction.

The first and third readings always satisfy $b_3=2b_1$. The target $(0,0,1)$ violates that relation, so no input produces it.

</details>

## Build the matrix from the rule

A map $T:V\to W$ is linear over $F$ if
$T(\alpha u+\beta v)=\alpha T(u)+\beta T(v)$ for scalars $\alpha,\beta\in F$ and input vectors $u,v\in V$. Write the input as $x=\sum_j x_j e_j$. Linearity gives $T(x)=\sum_j x_j T(e_j)$. Its coefficients $x_j$ multiply the images of the input basis vectors. This is why those images become the **columns** of the matrix. With other bases, each column stores the coordinates of that image in the chosen output basis.

For the calibration, applying $T$ to the standard basis gives the columns $(1,0,2)$, $(0,1,0)$, and $(2,-1,4)$. Put them together and reduce the rows.

$$
A=\begin{pmatrix}1&0&2\\0&1&-1\\2&0&4\end{pmatrix}
\xrightarrow{R_3\gets R_3-2R_1}
\begin{pmatrix}1&0&2\\0&1&-1\\0&0&0\end{pmatrix}.
$$

## Read the kernel, image, and rank

The rank is the number of pivot columns, here two. For $Ax=0$, the reduced equations are $x+2z=0$ and $y-z=0$. Taking $z=t$ gives $(x,y,z)=t(-2,1,1)$. The kernel has basis $\{(-2,1,1)\}$.

To find a basis for the image, take columns 1 and 2 from **the original matrix**. These are $(1,0,2)$ and $(0,1,0)$. The third original column is twice the first minus the second. Each reversible row operation acts on all columns by the same invertible map, so it preserves their dependence relations. In echelon form, pivot columns are independent because their pivot entries lie in different rows and give a triangular system with nonzero diagonal. Each nonpivot column is a combination of the preceding pivot columns. Inverting the row operations carries these same relations back to the original columns. Use those original columns for the image basis. For example, $(1,0,0)$ is a reduced column that violates the original image condition $b_3=2b_1$.

For an $m$-by-$n$ matrix, let $r$ be the number of pivots. There are $n-r$ free variables in the homogeneous system. Set one free variable to one and the others to zero, once per free variable. The resulting solution vectors are independent because their free coordinates are the standard basis. They span the kernel because any homogeneous solution is their combination with weights equal to its free coordinates. The kernel has dimension $n-r$ and the image basis above has $r$ vectors, giving rank–nullity.
$\dim(\ker A)+\dim(\operatorname{im}A)=(n-r)+r=n$.

A map is **injective** if equal outputs imply equal inputs. If $T(u)=T(v)$, then $T(u-v)=0$, so injectivity is equivalent to a zero kernel. A map is **surjective** if every vector in the target space lies in the image. Use the [full rank and inverse summary](../../../_Curriculum/S01/CSE103_Linear_Algebra/07_Inverse_Rank_Full_Picture.md) for the related matrix conditions.

| Question about $T:F^n\to F^m$ | Test |
| --- | --- |
| Can two different inputs have the same output? | Yes if the kernel has a nonzero vector. The map is injective exactly when $r=n$. |
| Can every output be reached? | The map is surjective exactly when $r=m$. |
| Can the map be inverted on the entire output space? | Both conditions must hold. Then $m=n=r$. |

## Track the determinant through elimination

For a real square matrix, the determinant is the factor by which the map changes **signed** area in two dimensions or signed volume in higher dimensions. A negative determinant reverses orientation. Its absolute value gives the scale factor. A zero determinant means the image has lower dimension than the domain. Rectangular matrices still have rank. The ordinary determinant is defined for square matrices.

The determinant is the unique scalar-valued function of the rows of a square matrix that is linear in each row separately, alternating (equal rows give zero), and equal to one on the identity matrix. See [the determinant properties and elimination examples](../../../_Curriculum/S01/CSE103_Linear_Algebra/06_Determinants.md#properties-of-determinants).

| Row operation | Effect on the determinant |
| --- | --- |
| Swap two rows | Flip its sign. |
| Multiply a row by $c\ne0$ | Multiply it by $c$. |
| Add a multiple of another row | Preserve it. |

The last rule follows from linearity in the changed row. The added term contains the same row twice, so it vanishes. After reducing to an upper-triangular square matrix, multiply its diagonal entries. Account for every swap or rescaling before reporting the original determinant.

<details><summary>Worked example with a swap and a scaling</summary>

Take $B=\begin{pmatrix}0&2\\3&1\end{pmatrix}$. One swap gives $\begin{pmatrix}3&1\\0&2\end{pmatrix}$, whose determinant is $3\cdot2=6$. So $\det(B)=-6$.

If you also divide the first row by 3, the resulting determinant is 2. Undo that factor by multiplying by 3, then undo the sign flip. You again get $-6$. For the calibration matrix $A$, the last reduced row is zero, so $\det(A)=0$.

</details>

For a square $n$-by-$n$ matrix, an echelon form with $n$ pivots has a nonzero diagonal. Fewer pivots leave a zero row, which forces the determinant to zero. Reversible row operations change determinants only by nonzero factors. Thus $\det(A)\ne0$ exactly when $\operatorname{rank}(A)=n$. Rank $n$ makes the square map injective and surjective, so it has an inverse.

## Which scalars are allowed?

Complex scalars can use the same elimination rules. For example, with $i^2=-1$, the complex matrix $\begin{pmatrix}1&i\\i&1\end{pmatrix}$ has determinant $1-i^2=2$ and rank two over $\mathbb C$. The signed-area interpretation above concerns real square maps.

The field also affects the linearity test itself. Conjugation $T(z)=\overline z$ is linear over $\mathbb R$ when $\mathbb C$ is viewed as a real vector space. Over $\mathbb C$, $T(i\cdot1)=-i$ while $iT(1)=i$, so it fails scalar linearity.

## Independent practice

Let $S:\mathbb R^3\to\mathbb R^2$ be $S(x,y,z)=(y,x+z)$. Write its matrix and find a basis for its kernel. Decide which output vectors are reachable.

<details><summary>Worked answer</summary>

The matrix has rows $(0,1,0)$ and $(1,0,1)$. To get zero output, use $y=0$ and $x=-z$. The kernel has basis $\{(-1,0,1)\}$. Columns one and two are the two output basis vectors in reverse order. Every output is reachable. Thus $S$ is surjective and has a one-dimensional kernel.

</details>

## Common misconceptions

A square matrix of size $n$ with determinant zero has rank less than $n$. Rank can still be positive. For example, the calibration matrix has rank two. The condition $T(0)=0$ alone cannot establish linearity. For $T(x)=x^2$, $T(0)=0$ and $T(2)=4$, while $2T(1)=2$.

## Key terms

| Term | Meaning |
| --- | --- |
| Linear map | Preserves linear combinations over the specified field. |
| Kernel | All inputs sent to zero. |
| Image | All reachable outputs. |
| Rank | Dimension of the image, equal to the number of pivots. |
| Determinant | A scalar for a square matrix that detects invertibility. |

## Self-test

1. What does column $j$ of a matrix in standard bases describe?
2. Which columns should you keep for an image basis?
3. What is the kernel dimension of a map from $F^5$ of rank three?
4. What is the determinant of an upper-triangular matrix with diagonal $2,-1,4$?
5. Can a map from $F^2$ to $F^3$ be injective and surjective?

<details><summary>Worked answers</summary>

1. The image of the $j$-th input basis vector.
2. The original columns at the pivot positions found by elimination.
3. Two.
4. $-8$.
5. No. A rank of two gives injectivity, and surjectivity would require rank three.

</details>

## On one page

Write the basis images as columns. Solve the homogeneous system for the kernel. Use original pivot columns for the image. For a square matrix, recover the determinant from triangular form and the effects of the row operations.

**Next:** [Check rank and determinant by elimination](../../../_Curriculum/S01/CSE103_Linear_Algebra/labs/LAB3_Check_Rank_And_Determinant.md).
