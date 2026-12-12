> [B2-LA syllabus](../README.md) · [Rank and null space](../03_Subspaces_Rank_Null_Space.md) · [Determinants](../06_Determinants.md)

# Sheet 1. Coordinates, elimination, and linear maps

Allow 75 minutes. Show how you derived each answer and use exact arithmetic. The sheet is worth 40 points.

1. In the ordered basis $((1,2),(2,1))$, find the coordinates of $(4,5)$. Reconstruct the vector from your answer. Explain why that reconstruction has unique coefficients. (8 points)
2. The equations are $x+2y=4$ and $2x+4y=b$. Classify the solution set for every real $b$. If a solution exists, express all solutions with a single parameter. What changes when you append $y=1$? (10 points)
3. Consider $T:\mathbb R^3\to\mathbb R^2$ given by $T(x,y,z)=(x+z,2x+2z)$. Write its matrix. Find bases for its kernel and image. Give a target with no preimage and a target with more than one preimage. (12 points)
4. Let $A$ have rows $(0,2,1)$, $(3,1,1)$, and $(0,0,4)$. Compute the determinant by row operations and infer the rank. Explain how multiplying the first row by two changes the determinant and the rank. (10 points)

<details><summary>Worked answers and marking</summary>

1. The component equations are $\alpha+2\beta=4$ and $2\alpha+\beta=5$ (2). Twice the second equation minus the first gives $3\alpha=6$, so $\alpha=2$ and $\beta=1$ (2). Reconstruction gives $2(1,2)+(2,1)=(4,5)$ (2). The determinant of the basis matrix is $1-4=-3$, so the matrix has two pivots and the basis columns are independent. Their independence gives unique coordinates (2).
2. Subtract twice the first row from the second to get $0=b-8$ (3). If $b\ne8$ the system is inconsistent. If $b=8$ it has solutions $(4-2t,t)$ for all real $t$ (4). Adding $y=1$ selects $(2,1)$ when $b=8$. For $b\ne8$, the contradiction persists (3).
3. The matrix has rows $(1,0,1)$ and $(2,0,2)$ (2). Zero output requires $x=-z$ and leaves $y$ free. A kernel basis is $\{(-1,0,1),(0,1,0)\}$ (4). An image basis is $\{(1,2)\}$ (3). The target $(0,1)$ violates the output relation and has no preimage. The target $(1,2)$ has preimages $(1,0,0)$ and $(0,0,1)$ (3).
4. One swap of the first two rows gives an upper-triangular matrix with diagonal $3,2,4$ (3). Its determinant is $24$, so the original determinant is $-24$ (3). Nonzero determinant implies rank three (2). Doubling the first row doubles the determinant to $-48$ and preserves rank because row scaling by two is reversible (2).

</details>
