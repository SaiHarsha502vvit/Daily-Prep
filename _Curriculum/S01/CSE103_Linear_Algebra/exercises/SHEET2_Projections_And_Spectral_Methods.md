> [Syllabus](../README.md) · [Orthogonality](../08_Orthogonality_Gram_Schmidt.md) · [SVD applications](../14_SVD_Applications.md)

# Sheet 2. Projection, eigenbases, and low-rank approximation

Allow 75 minutes. Give exact answers where possible. The sheet is worth 40 points. Questions move from a hand calculation to choosing a rank under a storage and error constraint.

1. **Projection (10 points).** Let $a_1=(1,1,0)$, $a_2=(1,0,1)$, and $b=(2,1,0)$. Use Gram–Schmidt to find an orthogonal basis of the span of $a_1,a_2$. Project $b$ onto that span, give its coefficients in the original columns, and verify the residual.
2. **Diagonalization (10 points).** Let $A=\begin{pmatrix}3&1\\0&2\end{pmatrix}$. Find an eigenbasis with eigenvalues in descending order. Use it to compute $A^n(0,1)^\top$ for any integer $n\ge0$. Check $n=1$ directly.
3. **Centering and PCA (10 points).** Four observations are $(2,0),(-2,0),(0,1),(0,-1)$. Use divisor four. Find the covariance, first principal direction, and explained variance fraction. Translate every observation by $(0,5)$. What changes if you form the second-moment matrix without centering? Explain what happens if you do center.
4. **Rank and storage (10 points).** Let $M=\begin{pmatrix}3&0\\0&0\\0&4\end{pmatrix}$. Give its positive singular values. Find the smallest rank whose best approximation has squared Frobenius error at most nine. Write that approximation and compare the number of factor scalars with the original entries.

<details><summary>Worked answers and marking</summary>

1. Start with $u_1=a_1$. Since $a_2\cdot u_1=1$ and $u_1\cdot u_1=2$, $u_2=a_2-u_1/2=(1/2,-1/2,1)$ (3). The projection is $p=(3/2)u_1+(1/3)u_2=(5/3,4/3,1/3)$ (3). Substituting for $u_2$ gives original coefficients $(4/3,1/3)$ (2). The residual $(1/3,-1/3,-1/3)$ has dot product zero with each original column (2).
2. The triangular matrix has eigenvalues 3 and 2. Corresponding eigenvectors are $(1,0)$ and $(-1,1)$, which are independent (4). The initial vector is their sum, so the result is $(3^n-2^n,2^n)$ (4). For $n=1$ the result is $(1,2)$, the second column of $A$ (2).
3. The observations have mean zero and covariance $\operatorname{diag}(2,1/2)$ (3). The first principal direction is $(1,0)$ up to sign and its variance fraction is $2/(2+1/2)=4/5$ (3). Without centering, translation adds $\operatorname{diag}(0,25)$ to the second-moment matrix. The leading direction then points along the second coordinate (2). With centering, subtracting the new mean cancels the translation, leaving the original covariance and principal directions (2).
4. $M^\top M=\operatorname{diag}(9,16)$, so the singular values are 4 and 3 (3). Rank zero has squared error 25. Rank one keeps only the third-row, second-column entry of 4 and has squared error 9, so it meets the bound at the smallest rank (4). Rank-one factors store $1(3+2+1)=6$ scalars, equal to the original six entries. This fixture has no reduction in scalar count (3).

</details>
