# Chapter 12 — Spectral Theorem & PCA

> [< Previous: 11 Diagonalization](11_Diagonalization.md) | [Course Index](README.md) | [Next → 13 SVD Definition](13_SVD_Definition.md)

---

**Unit 5, step 3.** Use the orthonormal bases from [Chapter 08](08_Orthogonality_Gram_Schmidt.md) to diagonalize a symmetric matrix. In the [PCA challenge](#section-challenge), check centering and compare subspaces when eigenvalues tie.

## The Most Important Special Case

We've seen that arbitrary square matrices may not be diagonalizable, may have complex eigenvalues, and have eigenvectors that are rarely orthogonal. These complications vanish for one crucial class: **symmetric matrices**.

Symmetric matrices (A = Aᵀ) arise everywhere in applications:
- **Covariance matrices** in statistics and ML
- **Hessians** in optimization (second derivatives)
- **Laplacian matrices** in graph theory and PDEs
- **Correlation matrices** in finance
- **Kernel matrices** in SVMs and Gaussian Processes

The Spectral Theorem says: for symmetric matrices, the eigen-decomposition is perfect — real eigenvalues, orthonormal eigenvectors, always diagonalizable.

---

## The Spectral Theorem

**Theorem:** If A is a real symmetric matrix (A = Aᵀ, A ∈ ℝⁿˣⁿ), then:

1. All eigenvalues of A are **real**.
2. Eigenvectors corresponding to distinct eigenvalues are **orthogonal**.
3. A has n linearly independent eigenvectors (A is always diagonalizable).
4. There exists an orthogonal matrix Q (Qᵀ = Q⁻¹) such that:

**A = QΛQᵀ**

Where Λ = diag(λ₁, ..., λₙ) contains the (real) eigenvalues and the columns of Q are the orthonormal eigenvectors.

This is the **eigendecomposition** (or spectral decomposition) of A.

---

## Proof Sketch

**Why eigenvalues are real.** Write v* for the conjugate transpose. Because A is real symmetric, A* = A, so v*Av equals its own conjugate and is real. From Av = λv we have v*Av = λv*v. The factor v*v is positive for a nonzero eigenvector, so λ is real.

**Why eigenvectors are orthogonal:** If Av₁ = λ₁v₁ and Av₂ = λ₂v₂ with λ₁ ≠ λ₂:
```
λ₁(v₁·v₂) = (λ₁v₁)·v₂ = (Av₁)·v₂ = v₁ᵀAᵀv₂ = v₁ᵀAv₂ = v₁·(λ₂v₂) = λ₂(v₁·v₂)
(λ₁ - λ₂)(v₁·v₂) = 0
Since λ₁ ≠ λ₂: v₁·v₂ = 0. ✓
```

**Why an orthonormal eigenbasis exists.** Choose a real unit eigenvector q. For every x perpendicular to q, qᵀAx = (Aq)ᵀx = λqᵀx = 0, so A maps q's orthogonal complement into itself. The restriction is still symmetric in an orthonormal basis. Repeat on the lower-dimensional space until the eigenvectors span the original space.

---

## Outer Product Form (Spectral Decomposition)

The decomposition A = QΛQᵀ can be written as a sum of rank-1 matrices:

**A = λ₁q₁q₁ᵀ + λ₂q₂q₂ᵀ + ... + λₙqₙqₙᵀ = Σᵢ λᵢqᵢqᵢᵀ**

Each term qᵢqᵢᵀ is the projection matrix onto the i-th eigenvector. The matrix A is a **weighted sum of projections**, with weights = eigenvalues.

**Geometric reading:** Applying A to any vector v:
```
Av = Σᵢ λᵢqᵢqᵢᵀv = Σᵢ λᵢ(v·qᵢ)qᵢ
```

- Find the component of v along each eigenvector (dot products v·qᵢ).
- Scale each component by its eigenvalue λᵢ.
- Sum the scaled eigenvector components.

A is "stretching space" by λᵢ along the qᵢ direction — and these directions are orthogonal. Perfect geometric clarity.

---

## Worked Example: Spectral Decomposition

```
A = | 5  2 |     (symmetric: Aᵀ = A ✓)
    | 2  2 |

STEP 1: Find eigenvalues
trace = 7, det = 10 - 4 = 6
λ² - 7λ + 6 = 0 → (λ-1)(λ-6) = 0
λ₁ = 1, λ₂ = 6

STEP 2: Find orthonormal eigenvectors

For λ₁ = 1: (A - I)v = 0
| 4  2 |v = 0 → 4v₁ + 2v₂ = 0 → v₁ = -v₂/2
| 2  1 |
Unnormalized: (1, -2)
||v₁|| = √5
q₁ = (1/√5, -2/√5)

For λ₂ = 6: (A - 6I)v = 0
|-1  2 |v = 0 → -v₁ + 2v₂ = 0 → v₁ = 2v₂
| 2 -4 |
Unnormalized: (2, 1)
||v₂|| = √5
q₂ = (2/√5, 1/√5)

Verify orthogonality: q₁·q₂ = 2/5 - 2/5 = 0 ✓

STEP 3: Form Q and verify A = QΛQᵀ

Q = | 1/√5   2/√5 |    Λ = | 1  0 |
    |-2/√5   1/√5 |        | 0  6 |

QΛ = | 1/√5   12/√5 |
     |-2/√5    6/√5 |

QΛQᵀ = | 1/√5   12/√5 || 1/√5  -2/√5 |
        |-2/√5    6/√5 || 2/√5   1/√5 |

(1,1) entry: 1/5 + 24/5 = 25/5 = 5 ✓
(1,2) entry: -2/5 + 12/5 = 10/5 = 2 ✓
(2,2) entry: 4/5 + 6/5 = 10/5 = 2 ✓ (and symmetric)

OUTER PRODUCT FORM:
A = 1·q₁q₁ᵀ + 6·q₂q₂ᵀ

q₁q₁ᵀ = (1/5)| 1  -2 |    q₂q₂ᵀ = (1/5)| 4  2 |
               |-2   4 |                  | 2  1 |

Check: 1·q₁q₁ᵀ + 6·q₂q₂ᵀ = (1/5)| 1  -2 | + (6/5)| 4  2 |
                                     |-2   4 |        | 2  1 |
= (1/5)| 1+24   -2+12 | = (1/5)| 25  10 | = | 5  2 | = A ✓
       |-2+12   4+6   |         | 10   10|   | 2  2 |
```

---

## Positive Definite Matrices

A symmetric matrix A is **positive definite** (PD) if for all non-zero x:

**xᵀAx > 0**

By the spectral theorem, A = QΛQᵀ, so:
```
xᵀAx = xᵀQΛQᵀx = (Qᵀx)ᵀΛ(Qᵀx) = yᵀΛy = Σᵢ λᵢyᵢ²
```

For any nonzero x, y = Qᵀx is nonzero. Positive eigenvalues make the sum positive. Conversely, take y to be the j-th coordinate vector: the sum is then λⱼ, so that eigenvalue must be positive.

**Therefore: A is positive definite iff all eigenvalues are positive.**

| Class | Condition on eigenvalues | Application |
|-------|--------------------------|-------------|
| Positive definite (PD) | All λᵢ > 0 | Convex optimization, invertible |
| Positive semidefinite (PSD) | All λᵢ ≥ 0 | Covariance matrices (rank-deficient possible) |
| Indefinite | Mixed positive and negative λᵢ | Saddle points in optimization |
| Negative definite | All λᵢ < 0 | Concave maximization |

A covariance matrix is positive semidefinite. For centered data Z, ZᵀZ/n is the average of the positive semidefinite outer products of its rows.

```python
import numpy as np

# Check if matrix is positive definite: all eigenvalues > 0
A = np.array([[5, 2], [2, 2]])
eigenvalues = np.linalg.eigvalsh(A)   # eigvalsh for symmetric
print(eigenvalues)   # [1., 6.] — both positive → PD ✓
print(np.all(eigenvalues > 0))  # True
```

---

## Principal Component Analysis (PCA)

PCA is one of the most important algorithms in data science. It finds the orthogonal directions of maximum variance in data. The theory is entirely the Spectral Theorem applied to covariance matrices.

### Setup

**Data:** n observations, each a point in ℝᵈ. Stack as rows: X ∈ ℝⁿˣᵈ.

**Center:** Subtract the mean: X̃ = X - 1·μᵀ where μ = (1/n)Xᵀ1.

This chapter uses C = X̃ᵀX̃/n for the covariance of the supplied observations. For the usual sample covariance estimate with an estimated mean, use divisor n − 1 when n > 1. Changing the positive divisor rescales eigenvalues and preserves the principal directions and explained-variance ratios when total variance is positive.

### The PCA Objective

**Find the direction u₁ (unit vector) that maximizes the variance of projected data:**

```
Var(projection onto u₁) = (1/n) Σᵢ (x̃ᵢ·u₁)² = (1/n)||X̃u₁||² = u₁ᵀ(X̃ᵀX̃/n)u₁ = u₁ᵀCu₁
```

Maximize u₁ᵀCu₁ subject to ||u₁|| = 1.

**Solution via Lagrange multipliers:**
```
Maximize u₁ᵀCu₁ - λ(u₁ᵀu₁ - 1)
∂/∂u₁: 2Cu₁ - 2λu₁ = 0
Cu₁ = λu₁
```

This is the eigenvalue equation! The optimal direction u₁ is the eigenvector of C corresponding to the LARGEST eigenvalue λ₁. The maximum variance achieved is λ₁.

Order an orthonormal eigenbasis q₁, …, q_d by decreasing eigenvalue. For any unit u perpendicular to q₁, the projected variance is Σᵢ₌₂ᵈ λᵢ(u·qᵢ)². The squared coefficients sum to one, so the largest possible value is λ₂, attained at q₂. Apply the same argument after excluding more directions. A tie permits different orthonormal directions within the tied eigenspace.

### Full PCA Algorithm

```python
import numpy as np

def pca(X, k):
    """
    Compute top-k principal components of data matrix X.
    X: shape (n, d) — n observations, d features
    k: number of principal components to return
    Returns: components (d×k), scores (n×k), explained_variance_ratio (k,)
    """
    # 1. Center the data
    mu = X.mean(axis=0)
    X_centered = X - mu
    
    # 2. Compute covariance matrix
    n = X.shape[0]
    C = (X_centered.T @ X_centered) / n   # shape (d, d), symmetric
    
    # 3. Eigendecomposition (use eigh for symmetric matrices)
    eigenvalues, eigenvectors = np.linalg.eigh(C)
    
    # 4. Sort by descending eigenvalue
    idx = np.argsort(eigenvalues)[::-1]
    eigenvalues = eigenvalues[idx]
    eigenvectors = eigenvectors[:, idx]   # columns = principal directions
    
    # 5. Select top-k components
    components = eigenvectors[:, :k]      # shape (d, k)
    scores = X_centered @ components      # shape (n, k) — projected data
    
    # 6. Explained variance ratio
    total_variance = eigenvalues.sum()
    explained_ratio = eigenvalues[:k] / total_variance
    
    return components, scores, explained_ratio

# Example: 2D data with elongated shape
np.random.seed(42)
X = np.random.randn(100, 2) @ np.array([[3, 1], [0, 0.5]])  # correlated features
components, scores, ratios = pca(X, k=2)
print("Principal directions:\n", components)
print("Variance explained:", ratios)
```

---

## PCA: Geometric Interpretation and Example

```
EXAMPLE: 4 data points in ℝ²

X = | 2   1 |
    | 1   2 |
    |-1  -2 |
    |-2  -1 |

Mean: μ = (0, 0) (already centered)

Covariance: C = (1/4)XᵀX = (1/4)| 2  1 -1 -2 | | 2   1 |
                                  | 1  2 -2 -1 | | 1   2 |
                                                 |-1  -2 |
                                                 |-2  -1 |

= (1/4)| 4+1+1+4   2+2+2+2 | = (1/4)| 10  8 | = | 2.5  2.0 |
       | 2+2+2+2   1+4+4+1 |         |  8  10|   | 2.0  2.5 |

Eigenvalues of C:
trace = 5, det = 6.25 - 4 = 2.25
λ² - 5λ + 2.25 = 0 → λ = (5 ± √(25-9))/2 = (5 ± 4)/2
λ₁ = 4.5, λ₂ = 0.5

Eigenvectors:
For λ₁ = 4.5: C - 4.5I = | -2  2 | → v = (1, 1)/√2
                           |  2 -2 |

For λ₂ = 0.5: C - 0.5I = | 2  2 | → v = (1, -1)/√2
                           | 2  2 |

PC1 direction: (1/√2, 1/√2) — the y=x diagonal (main elongation)
PC2 direction: (1/√2, -1/√2) — the y=-x diagonal

Variance explained by PC1: 4.5/5.0 = 90%
Variance explained by PC2: 0.5/5.0 = 10%

INTERPRETATION:
The data lies mostly along the y=x diagonal. PC1 captures 90% of variance.
If we project onto PC1 only, we discard 10% of the total variance. That percentage measures squared reconstruction error relative to the centered data's total squared norm.
```

---

## Dimensionality Reduction via PCA

The power: replace d-dimensional data with k-dimensional data (k << d) while preserving most information.

**Reconstruction:**
```
X̃ ≈ X_k = scores · componentsᵀ = (X_centered @ Q_k) @ Q_kᵀ
```

This is projection onto the k-dimensional subspace spanned by the top k eigenvectors.

**How much to keep?** Plot the **explained variance ratio** and look for the "elbow":

```
Eigenvalues (sorted): 10, 5, 3, 1, 0.5, 0.3, 0.2
Total variance: 20

Cumulative:
k=1: 50%, k=2: 75%, k=3: 90%, k=4: 95%, k=5: 97.5%, ...

Often keep k where cumulative ≥ 95% (or wherever the elbow is).
```

---

## Section Challenge

> ### Face Recognition via Eigenfaces
>
> (A simplified version of the famous Eigenfaces algorithm)
>
> You have a matrix X ∈ ℝ⁴ˣ⁶ where each row is a 6-pixel (flattened 2×3) grayscale face image, and each column is a pixel location. The data matrix (already centered) is:
>
> ```
> X̃ = |  1  -1   0  2  -1  -1 |
>      | -1   1   2  0  -1  -1 |
>      |  1  -1  -2  0   1   1 |
>      | -1   1   0 -2   1   1 |
> ```
>
> **Q1:** Check centering. Compute the 6×6 covariance matrix C = (1/4)X̃ᵀX̃.
>
> **Q2:** Let r₁ and r₂ be the first two rows. Show that they are orthogonal, have the same norm, and span the four rows.
>
> **Q3:** Normalize r₁ and r₂ to obtain q₁ and q₂. Find their eigenvalues and explain why these directions are not individually unique.
>
> **Q4:** Find the rank of C. Compare it with the largest possible rank for four centered samples in six dimensions.
>
> **Q5:** Compute the two PCA scores for every face and state how much variance the two directions retain.

<details>
<summary>Full answers</summary>

```text
Q1. Opposite rows cancel, so every column has mean zero.

C = | 1  -1  -1   1   0   0 |
    |-1   1   1  -1   0   0 |
    |-1   1   2   0  -1  -1 |
    | 1  -1   0   2  -1  -1 |
    | 0   0  -1  -1   1   1 |
    | 0   0  -1  -1   1   1 |

For example, C[3,4] = (0·2 + 2·0 + (-2)·0 + 0·(-2))/4 = 0
using one-based indexes.

Q2. Row 3 is -r₂ and row 4 is -r₁. The dot product r₁·r₂ is zero.
Both squared norms are eight. Thus the row span has dimension two.

Q3. Write the normalized rows as column vectors q₁ and q₂.
The opposite rows contribute the same outer products, so
  C = (r₁ᵀr₁ + r₂ᵀr₂)/2 = 4(q₁q₁ᵀ + q₂q₂ᵀ).
Therefore Cq₁ = 4q₁ and Cq₂ = 4q₂. The other eigenvalues are zero.
Any orthonormal basis of this two-dimensional eigenspace is valid.
Individual directions can differ across runs or solvers.

Q4. The rank is two, so exactly two eigenvalues are positive.
Four centered rows sum to zero, so their rank is at most three.
The opposite pairs in this example give the stronger bound of two.

Q5. Scores in the chosen basis (q₁, q₂):
  Face 1: ( √8,  0 )
  Face 2: (  0,  √8)
  Face 3: (  0, -√8)
  Face 4: (-√8,  0 )

Both components retain all the variance, and their sum of eigenvalues
is eight. Either single component retains half. A different valid basis
can rotate or reflect the scores while preserving their distances.
```

</details>

---

## The Geometry of Symmetric Transformations

A symmetric matrix A = QΛQᵀ applies a specific geometric recipe to any vector v:

1. **Rotate or reflect by Qᵀ.** Express v in the eigenvector basis (no geometric distortion, just relabeling).
2. **Scale along each axis by λᵢ:** Diagonal scaling — different stretching/shrinking along each principal direction.
3. **Undo the orthogonal change of coordinates with Q.** Return to original coordinates.

In an orthonormal eigenbasis, each coordinate scales independently.

---

## Common Mistakes

**Mistake 1: Confusing PCA with SVD**
- Centering and the covariance divisor define this PCA calculation. [Chapter 14 derives the equivalent computation directly from the centered data matrix](14_SVD_Applications.md#3-pca-via-svd).

**Mistake 2: Forgetting to center data before PCA**
- Without centering, the second-moment matrix includes an extra outer product of the mean. This term can change the leading direction.

**Mistake 3: Interpreting negative eigenvalues of a covariance matrix**
- For nonempty centered data $Z$, the exact covariance $C=Z^\top Z/n$ is positive semidefinite because $x^\top C x=\lVert Zx\rVert^2/n\ge0$. `np.linalg.eigh` computes eigenvalues of a symmetric or Hermitian matrix and may return negative eigenvalues. A small negative eigenvalue relative to the matrix scale can come from rounding. A substantial one warrants checking how the covariance was formed.

**Mistake 4: Choosing k by "95% variance" blindly**
- The right k depends on context. For visualization: k=2 or 3. For compression: choose where the eigenvalue plot elbows. For ML: validate downstream task performance.

---

## Connections

- **Chapter 10 — Eigenvalues:** Spectral theorem = the "perfect case" of eigenvalue theory for symmetric matrices.
- **Chapter 11 — Diagonalization:** A = QΛQᵀ is diagonalization with the orthogonal matrix Q. Special case: P = Q, P⁻¹ = Qᵀ.
- **Chapter 09 — Projections:** Each term qᵢqᵢᵀ in the outer product expansion is the projection matrix onto qᵢ. PCA finds the best k-dimensional projection subspace.
- **Chapter 13 — SVD:** A real symmetric positive semidefinite matrix has an SVD with the same orthonormal basis and diagonal as its ordered spectral decomposition. Negative eigenvalues require sign changes in the corresponding left singular vectors when using that eigenbasis.

---

> [< Previous: 11 Diagonalization](11_Diagonalization.md) | [Course Index](README.md) | [Next → 13 SVD Definition](13_SVD_Definition.md)
