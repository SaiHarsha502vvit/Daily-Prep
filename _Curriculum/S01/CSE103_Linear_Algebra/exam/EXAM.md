> [B2-LA syllabus](../README.md) · [Sheet 1](../exercises/SHEET1_Coordinates_Elimination_And_Maps.md) · [Sheet 2](../exercises/SHEET2_Projections_And_Spectral_Methods.md)

# B2-LA final examination

Allow 90 minutes. The exam is worth 100 points. Use exact arithmetic. Show the equations, row operations, or identities behind your result. Suggested pacing is 15, 15, 16, 16, and 18 minutes, leaving 10 minutes for review. Work without software. The answer key is for checking your attempt.

## Questions

1. **Elimination and rank (18 points).** Let $A=\begin{pmatrix}1&2&1\\2&4&2\\0&1&1\end{pmatrix}$ and $b=(3,6,1)^\top$. Reduce the augmented system, classify its solution set, and give a basis of the kernel of $A$. What happens to solvability if the middle entry of $b$ becomes 5?
2. **Basis coordinates and determinant (20 points).** Let $B=\begin{pmatrix}0&2\\3&1\end{pmatrix}$ have basis vectors as columns. Compute $\det B$ by row operations, retaining any sign or scale changes. Find the coordinates of $(4,5)$ in those columns and explain why they are unique. If you swap the two basis vectors, what happens to the coordinates and determinant?
3. **Projection and least squares (18 points).** Fit $y=\alpha+\beta t$ to $(0,1),(1,3),(2,2)$. Write the design matrix and normal equations. Solve them, give the residual vector in observation order, and verify orthogonality to both columns. Explain why this test establishes optimality.
4. **Diagonalization and powers (20 points).** For $T=\begin{pmatrix}4&2\\0&2\end{pmatrix}$ find an eigenbasis, give $P$ and $D$ with $TP=PD$, and compute $T^n(1,1)^\top$ for integers $n\ge0$. Is $\begin{pmatrix}2&1\\0&2\end{pmatrix}$ diagonalizable? Justify your answer.
5. **PCA and SVD (24 points).** Let the rows of $Z$ be $(3,1),(3,-1),(-3,1),(-3,-1)$. Use covariance divisor four. Compute the covariance, first principal direction, and one-component scores. Find the two singular values of $Z$, the fraction of variance kept by one component, and the squared Frobenius reconstruction error for rank one. If every row is translated by $(1,2)$, explain how to reconstruct the translated rows from one component.

<details><summary>Model answers and marking</summary>

1. Subtract twice row 1 from row 2, swap rows 2 and 3, then subtract twice the new row 2 from row 1. The reduced rows are $(1,0,-1\mid1),(0,1,1\mid1),(0,0,0\mid0)$ (6). With free $z=t$, every solution is $(1+t,1-t,t)$, so there are infinitely many (4). The homogeneous direction $(1,-1,1)$ forms a kernel basis (4). Replacing 6 by 5 makes subtraction produce $0=-1$, so the system is inconsistent (4).
2. One swap gives rows $(3,1),(0,2)$. The triangular determinant is 6, so $\det B=-6$ (6). Solve $2\beta=4$ and $3\alpha+\beta=5$ to obtain $(\alpha,\beta)=(1,2)$. Check $1(0,3)+2(2,1)=(4,5)$ (6). The nonzero determinant makes the columns independent, so coordinates are unique (4). The swapped basis gives coordinates $(2,1)$ and determinant $6$ (4).
3. The design matrix has rows $(1,0),(1,1),(1,2)$ and the target is $(1,3,2)$ (3). The normal equations are $3\alpha+3\beta=6$ and $3\alpha+5\beta=7$ (4). The coefficients are $\alpha=3/2$ and $\beta=1/2$ (3). The fitted vector is $(3/2,2,5/2)$, so the residual is $(-1/2,1,-1/2)$. Its dot products with $(1,1,1)$ and $(0,1,2)$ are both zero (4). For any other fit, the change in fitted values lies in the column space. Pythagoras adds that change's squared norm to the squared residual, proving optimality (4).
4. The eigenvalues are 4 and 2. One choice uses columns $(1,0)$ and $(-1,1)$ for $P$, with $D=\operatorname{diag}(4,2)$. Award these points for any valid eigenbasis with matching diagonal entries (7). Multiplication of each column by its eigenvalue verifies $TP=PD$ (3). The initial vector is twice the first column plus the second. The result is $(2\cdot4^n-2^n,2^n)^\top$ (6). The second matrix has only eigenvalue 2 of multiplicity two. The eigenspace has dimension one, so it lacks an eigenbasis (4).
5. The columns are centered and orthogonal with squared norms 36 and 4. Thus the covariance is $\operatorname{diag}(9,1)$ (5). With first direction $(1,0)$ the scores are $(3,3,-3,-3)$ (5). Reversing the direction and all score signs also earns credit. The singular values are 6 and 2, since their squares are the eigenvalues of $Z^\top Z$ (4). One component retains $9/(9+1)=90\%$ (4). The discarded singular value squared is $2^2=4$ (4). Subtract the translated mean $(1,2)$ before projecting, then add it to each reconstructed row. This gives $(4,2),(4,2),(-2,2),(-2,2)$ (2).

</details>
