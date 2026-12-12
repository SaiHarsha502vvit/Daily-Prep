# Chapter 14 — SVD Applications

> [< Previous: 13 SVD Definition](13_SVD_Definition.md) | [Course Index](README.md)

---

**Unit 5, step 5.** Reuse the factors from [Chapter 13](13_SVD_Definition.md) to compare approximation errors, connect SVD to PCA, and work through the [ratings challenge](#section-challenge).

## SVD as a Universal Tool

The SVD A = UΣVᵀ is not just a mathematical curiosity — it is the engine powering image compression, recommendation systems, NLP, search engines, and numerical solvers. This chapter applies SVD to four major domains:

1. **Low-rank approximation** — compress data while preserving most information
2. **The pseudoinverse** — solve any least squares problem, even for rank-deficient matrices
3. **PCA via SVD** — the numerically stable approach to Principal Component Analysis
4. **Search engines (LSA)** — Latent Semantic Analysis for document retrieval

---

## 1. Low-Rank Approximation (Eckart–Young Theorem)

**Setup:** You have matrix A ∈ ℝᵐˣⁿ with SVD A = UΣVᵀ. The outer product form:

**A = σ₁u₁v₁ᵀ + σ₂u₂v₂ᵀ + ... + σᵣuᵣvᵣᵀ**

Each term σᵢuᵢvᵢᵀ is a **rank-1 matrix** (outer product of two vectors).

**Question.** What is the closest matrix of rank at most k to A in the Frobenius norm? The squared norm of A − B is the sum of its squared entries.

**Eckart–Young theorem.** Among all matrices of rank at most k, the following truncated SVD minimizes both the Frobenius and spectral-norm errors.

**Aₖ = σ₁u₁v₁ᵀ + σ₂u₂v₂ᵀ + ... + σₖuₖvₖᵀ**

The approximation error is:

**||A − Aₖ||_F² = σₖ₊₁² + σₖ₊₂² + … + σᵣ².** In the spectral norm, the error is σₖ₊₁. For k ≥ r both errors are zero. For 1 ≤ k < r, the Frobenius-norm minimizer is unique exactly when σₖ > σₖ₊₁. For instance, either coordinate-axis projector is a best rank-one approximation of I₂.

Each retained term accounts for σᵢ² of the squared Frobenius norm. The theorem gives the smallest reconstruction error under that norm. A feature important to another task can still lie in a discarded direction.

---

## Image Compression via SVD

An image is a matrix M ∈ ℝᵐˣⁿ (grayscale: pixel intensities). SVD gives M = UΣVᵀ.

**Storage comparison:**
- Full image: m·n numbers
- Rank-k approximation: k·m (U-columns) + k (singular values) + k·n (V-columns) = k(m+n+1) numbers

**Compression ratio:** m·n / [k(m+n+1)]. For a 1080×1920 image with k=50, the factors store 150,050 scalars instead of 2,073,600 pixels, about 13.82 times fewer entries. Actual file sizes also depend on the encoding and bytes per entry.

```python
import numpy as np

# Combine two independent separable patterns into a rank-two image.
grid = np.arange(100) * 0.1
M = np.outer(np.sin(grid), np.cos(grid))
M += 0.4 * np.outer(np.cos(2 * grid), np.sin(2 * grid))

# SVD
U, s, Vt = np.linalg.svd(M, full_matrices=False)

def low_rank_approx(U, s, Vt, k):
    return U[:, :k] @ np.diag(s[:k]) @ Vt[:k, :]

# Reconstruct at various ranks
for k in [1, 2, 5, 20]:
    Mk = low_rank_approx(U, s, Vt, k)
    error = np.linalg.norm(M - Mk, 'fro')
    remaining = np.sqrt(sum(sv**2 for sv in s[k:]))  # Eckart-Young error
    print(f"k={k}: ||M-Mk||_F = {error:.4f}, predicted = {remaining:.4f}")
    # They match! ✓

# Energy analysis
total_energy = sum(s**2)
for k in [1, 2, 5, 20]:
    energy_k = sum(s[:k]**2)
    print(f"k={k}: captures {100*energy_k/total_energy:.1f}% of total energy")
```

### Concrete Numerical Example

```
A = | 3  6 |    (a rank-1 matrix of size 3×2 with a perturbation)
    | 4  8 |
    | 0  0.5|

Without the final 0.5 entry, the second column is twice the first.

This matrix is approximately rank-1 (columns proportional).
col1 ≈ (3,4,0), col2 ≈ (6,8,0.5)

SVD gives:
σ₁ ≈ 11.189 and σ₂ ≈ 0.223. The rank-1 approximation discards the second term, with Frobenius reconstruction error σ₂.

Best rank-1 approximation:
A₁ = σ₁ · u₁ · v₁ᵀ

This removes the small σ₂ term, giving a clean rank-1 matrix.
The compressed representation stores just u₁ (3 numbers), σ₁ (1 number),
v₁ᵀ (2 numbers) = 6 numbers instead of 3×2 = 6 numbers.
(For this toy example, no compression gain; for 1000×1000, the gain is dramatic.)
```

---

## 2. The Pseudoinverse A⁺

**The problem:** Solve Ax = b where A may be:
- Non-square (more equations than unknowns, or vice versa)
- Rank-deficient (infinitely many least-squares solutions)

The **Moore-Penrose pseudoinverse** A⁺ handles all cases:

**Definition:** Given SVD A = UΣVᵀ with singular values σ₁ ≥ ... ≥ σᵣ > 0 (r = rank(A)):

**A⁺ = V Σ⁺ Uᵀ**

Where Σ⁺ is the "inverse" diagonal: replace each non-zero σᵢ with 1/σᵢ, leave zeros as zeros.

```
Σ = | σ₁  0   0  |     Σ⁺ = | 1/σ₁   0     0  |
    |  0  σ₂  0  |           |  0    1/σ₂   0  |
    |  0   0  0  |           |  0     0     0  |
```

**Properties:**

| Scenario | What A⁺ gives |
|----------|---------------|
| A square, invertible | A⁺ = A⁻¹ (exact) |
| A overdetermined, full column rank | A⁺b = (AᵀA)⁻¹Aᵀb (least-squares solution) |
| A underdetermined, full row rank | A⁺b = Aᵀ(AAᵀ)⁻¹b (minimum-norm solution) |
| A rank-deficient | A⁺b = minimum-norm least-squares solution |

The pseudoinverse gives the "best" solution in every case — no special cases needed.

### Why A⁺ = VΣ⁺Uᵀ Works

```
AA⁺ = UΣVᵀ · VΣ⁺Uᵀ = UΣΣ⁺Uᵀ

ΣΣ⁺ = | σ₁  0 | | 1/σ₁  0 | = | 1  0 |   (r×r identity block, zeros below)
       |  0  0 | |  0    0 |   | 0  0 |

AA⁺ = U | Iᵣ   0  | Uᵀ = projection onto C(A)
         |  0   0  |

Similarly, A⁺A = V | Iᵣ  0 | Vᵀ = projection onto C(Aᵀ) (the row space)
                    |  0  0 |
```

AA⁺ projects onto C(A); A⁺A projects onto C(Aᵀ). The pseudoinverse is the "right" generalization of the inverse for any matrix.

### Numerical Example

```
A = | 1  2 |    b = | 5 |
    | 3  4 |        |11 |
    | 5  6 |        |17 |

(3×2 overdetermined system, full column rank)

SVD: A = UΣVᵀ (computed numerically)
σ₁ ≈ 9.53, σ₂ ≈ 0.51

A⁺ = VΣ⁺Uᵀ

x̂ = A⁺b = (AᵀA)⁻¹Aᵀb  (since A has full column rank)

AᵀA = | 1  3  5 || 1  2 | = | 35  44 |
      | 2  4  6 || 3  4 |   | 44  56 |
                 | 5  6 |

Aᵀb = | 1·5+3·11+5·17 | = | 5+33+85 | = | 123 |
      | 2·5+4·11+6·17 |   | 10+44+102|   | 156 |

det(AᵀA) = 35·56 - 44² = 1960 - 1936 = 24

(AᵀA)⁻¹ = (1/24)| 56  -44 |
                  |-44   35 |

x̂ = (1/24)| 56  -44 || 123 | = (1/24)| 56·123 - 44·156 |
           |-44   35 || 156 |         |-44·123 + 35·156 |

= (1/24)| 6888 - 6864 | = (1/24)| 24 | = | 1 |
        |-5412 + 5460 |         | 48 |   | 2 |

x̂ = (1, 2)

Verify: A(1,2)ᵀ = (5, 11, 17) = b ✓  (perfect fit — b ∈ C(A)!)
```

```python
import numpy as np

A = np.array([[1,2],[3,4],[5,6]], dtype=float)
b = np.array([5, 11, 17], dtype=float)

# Pseudoinverse
A_plus = np.linalg.pinv(A)  # internally uses SVD
x_hat = A_plus @ b
print(x_hat)  # [1., 2.]

# Alternatively (same result for full-column-rank case)
x_lstsq, *_ = np.linalg.lstsq(A, b, rcond=None)
print(x_lstsq)  # [1., 2.]
```

---

## 3. PCA via SVD

In Chapter 12, we computed PCA by:
1. Form covariance matrix C = X̃ᵀX̃/n
2. Eigendecompose C = QΛQᵀ
3. Principal components = columns of Q

The problem: forming X̃ᵀX̃ squares the condition number of X̃. For ill-conditioned data, this causes numerical errors.

**The SVD approach:**

Apply SVD directly to the centered data matrix X̃:

**X̃ = UΣVᵀ**

Then X̃ᵀX̃ = VΣᵀUᵀUΣVᵀ = V(ΣᵀΣ)Vᵀ. The factor Σ can be rectangular.

So the columns of V ARE the eigenvectors of X̃ᵀX̃ (= principal components), and the covariance eigenvalues are the squared singular values divided by n, with zeros for any additional null directions.

```python
import numpy as np

def pca_svd(X, k):
    """PCA via SVD — numerically stable."""
    n = X.shape[0]
    mu = X.mean(axis=0)
    X_centered = X - mu
    
    # SVD of centered data (NOT of X.T @ X)
    U, s, Vt = np.linalg.svd(X_centered, full_matrices=False)
    
    # Principal components (right singular vectors)
    components = Vt[:k].T           # shape (d, k)
    
    # Scores (projections)
    scores = U[:, :k] * s[:k]       # shape (n, k) — equivalent to X_centered @ components
    
    # Explained variance
    variance = s**2 / n
    total_var = variance.sum()
    explained_ratio = variance[:k] / total_var
    
    return components, scores, explained_ratio

# Example: iris-like dataset
np.random.seed(0)
X = np.random.randn(150, 4) @ np.array([[2,1,0,0],[0,1.5,0,0],[0,0,0.5,0],[0,0,0,0.3]])
components, scores, ratios = pca_svd(X, k=2)
print(f"PC1: {ratios[0]:.1%} variance, PC2: {ratios[1]:.1%} variance")
```

For centered data of full column rank, κ₂(X̃ᵀX̃) = κ₂(X̃)². For example, κ₂(X̃) = 1000 gives κ₂(X̃ᵀX̃) = 10⁶. Forming the covariance can make small directions harder to resolve in floating point. Applying SVD directly to centered data avoids forming the squared matrix.

---

## 4. Latent Semantic Analysis (LSA) for Search Engines

**Problem:** Traditional keyword search fails when queries and documents use different words for the same concept ("car" vs "automobile").

**LSA Solution:** Use SVD to find latent (hidden) semantic structure.

### Setup

Build a **term-document matrix** A where:
- Rows = words (terms)
- Columns = documents
- Aᵢⱼ = TF-IDF weight of word i in document j (or raw count)

```
            Doc1   Doc2   Doc3   Doc4
  car        2      0      0      1
  auto       0      1      0      0
  driver     1      1      0      1
  engine     1      0      1      0
  fuel       0      0      2      0
  road       1      1      0      2
```

A = [[2,0,0,1],[0,1,0,0],[1,1,0,1],[1,0,1,0],[0,0,2,0],[1,1,0,2]]

### SVD Reveals Latent Topics

```
A = UΣVᵀ

U (term-topic matrix): column k = "topic k" in word space
V (doc-topic matrix): column k = "topic k" in document space
Σ: importance of each topic

The approximation Aₖ = UₖΣₖVₖᵀ represents term and document weight patterns in k directions.

In the first left singular vector, car, driver, and road have the
largest loading magnitudes. Auto has a much smaller loading.

Topic 2 (σ₂) might correspond to "engines/fuel" —
with high weights for engine, fuel.
```

### Query and Retrieval

To find documents relevant to query q (a new word vector):

1. Project q into topic space: q_topics = Σₖ⁻¹ Uₖᵀ q
2. Compare the query against rows of Vₖ. The example uses dot-product scores. Divide each score by the product of the query and document norms if using cosine similarity.
3. Return the requested number of documents in descending score order. This number is independent of the retained rank.

```python
import numpy as np

# Term-document matrix (6 terms × 4 docs)
A = np.array([
    [2, 0, 0, 1],   # car
    [0, 1, 0, 0],   # auto
    [1, 1, 0, 1],   # driver
    [1, 0, 1, 0],   # engine
    [0, 0, 2, 0],   # fuel
    [1, 1, 0, 2],   # road
], dtype=float)

# SVD with rank-2 approximation
U, s, Vt = np.linalg.svd(A, full_matrices=False)
k = 2
Uk, sk, Vtk = U[:, :k], s[:k], Vt[:k, :]

# Query: "automobile" (synonym for car/auto)
# "automobile" not in vocabulary — use its semantic representation
# Assume "automobile" loads onto terms: car=1, auto=1, driver=0, ...
q = np.array([1, 1, 0, 0, 0, 0], dtype=float)

# Project query to topic space
q_topics = np.linalg.solve(np.diag(sk), Uk.T @ q)  # shape (k,)

# Document topic vectors (rows of Vtk.T, each of length k)
doc_scores = Vtk.T @ q_topics  # shape (4,) — similarity scores

print("Document relevance scores:", doc_scores)
# Doc 1 and Doc 4 should score highest (they mention "car")
# Doc 2 should also score (mentions "auto")
# Doc 3 (fuel/engine) should score lowest
```

---

## 5. Numerical Rank and Thresholding

**Problem.** Rounding or noise can turn exact zeros into small computed singular values. Numerical rank depends on the tolerance and matrix scale.

**Answer:** Choose a threshold ε and count singular values above it.

```python
import numpy as np


def numerical_rank(A, threshold=1e-10):
    """Compute numerical rank via SVD thresholding."""
    _, s, _ = np.linalg.svd(A)
    # Normalize threshold relative to largest singular value
    tol = threshold * s[0]
    return np.sum(s > tol)

# Example: rank-2 matrix corrupted by floating-point noise
rng = np.random.default_rng(42)
U_true = rng.standard_normal((100, 2))
V_true = rng.standard_normal((50, 2))
A_rank2 = U_true @ V_true.T
A_noisy = A_rank2 + 1e-12 * rng.standard_normal((100, 50))

print(numerical_rank(A_noisy))  # Should print 2 (ignores the 1e-12 noise)
print(numerical_rank(A_noisy, threshold=1e-14))  # 50 in the seeded fixture
```

A library rank routine may choose a default tolerance based on dimensions and machine precision. The example deliberately uses an explicit relative threshold.

---

## Section Challenge

> ### SVD-Powered Recommendation System
>
> A music streaming service records user-song ratings (1-5 stars). The rating matrix R (users × songs) has many missing entries (users haven't rated every song). This is a **matrix completion** problem — approximate R with a low-rank matrix.
>
> ```
> R = | 5  4  ?  1  1 |    ? = unrated
>     | 4  5  ?  2  1 |
>     | ?  ?  4  5  5 |
>     | 1  1  5  4  ? |
>     | 1  2  4  ?  4 |
> ```
>
> **Q1:** Replace the missing entries with the column means (a common preprocessing step). Call this matrix R̃.
>
> **Q2:** Center each row of R̃ by subtracting the row mean. This removes differences in users' average rating levels. It leaves differences in the spread of their ratings.
>
> **Q3:** Write the rank-one approximation of the centered matrix Z from its leading SVD factors. Explain how to turn it back into a ratings estimate.
>
> **Q4:** Compute the singular values of the centered matrix and report the fraction of its squared Frobenius norm captured by the first two. Inspect the loadings before interpreting the directions.
>
> **Q5 (Stretch):** A new user rates: Song 1 = 5, Song 2 = 4 (and the rest unknown). How would you predict their rating for Song 4 using the SVD latent space?

<details>
<summary>Full answers</summary>

```
Q1: Fill missing entries with column means

Column means (ignoring ?):
Col 1: (5+4+1+1)/4 = 2.75
Col 2: (4+5+1+2)/4 = 3.0
Col 3: (4+4+5)/3 = 4.33
Col 4: (1+2+5+4)/4 = 3.0
Col 5: (1+1+5+4)/4 = 2.75

R̃ = | 5    4    4.33  1    1    |
     | 4    5    4.33  2    1    |
     | 2.75 3.0  4     5    5    |
     | 1    1    5     4    2.75 |
     | 1    2    4     3.0  4    |

────────────────────────────────────────────

Q2: Center by subtracting row means

Row means:
R̃ row means:
  Row 1: (5+4+4.33+1+1)/5 = 3.066
  Row 2: (4+5+4.33+2+1)/5 = 3.266
  Row 3: (2.75+3+4+5+5)/5 = 3.95
  Row 4: (1+1+5+4+2.75)/5 = 2.75
  Row 5: (1+2+4+3+4)/5 = 2.8

Centered R̃ (approximately):
       S1     S2    S3    S4    S5
U1: [ 1.93   0.93  1.26 -2.07 -2.07]
U2: [ 0.73   1.73  1.07 -1.27 -2.27]
U3: [-1.20  -0.95  0.05  1.05  1.05]
U4: [-1.75  -1.75  2.25  1.25  0.00]
U5: [-1.80  -0.80  1.20  0.20  1.20]

────────────────────────────────────────────

Q3. Let Z be the centered matrix above. Compute its singular values and vectors.
The rank-one approximation of Z is Z₁ = σ₁u₁v₁ᵀ.
Add the row means to obtain the corresponding approximation to ratings.

Q4. The singular values are approximately 5.967, 3.472, 1.177, 1.110, 0.
The first two components capture about 70.8% and 24.0% of the centered
matrix's squared Frobenius norm, or 94.8% together. The first direction
contrasts Songs 1–2 with Songs 4–5. Inspect the loadings before naming
the second direction. The ratings alone do not identify musical genres.

Q5. Apply the same preprocessing to the new user's song vector. Let x be
the resulting centered row, and let V₂ contain the two retained right
singular vectors. The score row is xV₂. Reconstruct it as (xV₂)V₂ᵀ, then
restore the new user's row mean. This gives about 2.99 for Song 4.
The estimate is close to the imputed Song 4 mean of 3.0. Users 1 and 2 rated that song 1 and 2, so the matches in their first two ratings do not justify this prediction on their own. Test the
model on held-out ratings before trusting its predictions.
```

</details>

---

## Summary: When to Use Which Decomposition

| Situation | Best decomposition | Reason |
|-----------|-------------------|--------|
| Symmetric matrix | Spectral theorem A = QΛQᵀ | Simpler, orthogonal Q |
| Square invertible matrix | LU or eigendecomposition | Context-dependent |
| Least squares (full rank A) | QR decomposition | Stable, fast |
| Least squares (rank-deficient A) | SVD → pseudoinverse | Universal |
| Data analysis / compression | SVD | Best low-rank approximation |
| PCA (production) | SVD on X̃ | Avoids squaring condition number |
| Recommendation systems | SVD | Latent factor discovery |
| Checking rank numerically | SVD | Inspect the singular values and choose a tolerance. Rank-revealing QR is an alternative. |

---

## Common Mistakes

**Mistake 1: Confusing SVD with eigendecomposition**
- SVD: A = UΣVᵀ, works for any m×n matrix. U and V are different.
- Eigendecomposition: A = PDP⁻¹, only for square matrices. P's columns are eigenvectors. P may not be orthogonal.
- For real symmetric positive semidefinite A, choose U = V = Q and Σ = Λ in descending order. A general symmetric matrix has singular values |λᵢ|. When using its eigenbasis for V, pair each negative eigenvalue with a left vector of opposite sign.

**Mistake 2: Using `np.linalg.eig(A.T @ A)` to get singular values**
- This squares the condition number. For ill-conditioned A, the singular values computed this way are inaccurate.
- Always use `np.linalg.svd(A)` directly.

**Mistake 3: Applying low-rank approximation to sparse data without care**
- SVD-based approximation makes dense matrices from sparse ones. For million×million matrices (Netflix), this is memory-infeasible. Use stochastic SVD (randomized algorithms) or matrix factorization (ALS, SGD).

**Mistake 4: Forgetting to center and scale before SVD/PCA**
- Without centering, the second-moment matrix includes the mean's outer product, which can change the principal directions.
- Without standardizing features: features with large numeric range dominate. Consider `StandardScaler` before PCA.

---

## Course Summary: The Linear Algebra Arc

Looking back across all 14 chapters:

| Unit | Chapters | Core Question |
|------|----------|---------------|
| **Foundations** | 01-03 | What ARE vectors, independence, and subspaces? |
| **Matrices** | 04-07 | How do linear transformations work? How do we solve Ax = b? |
| **Orthogonality** | 08-09 | What's the "nicest" coordinate system? What's the closest solution? |
| **Eigenstructure** | 10-12 | What does a transformation fundamentally DO in its natural directions? |
| **SVD** | 13-14 | The universal decomposition: works for ANY matrix, any shape, any rank |

Every chapter was preparation for SVD. The singular value decomposition unifies:
- Linear systems (via pseudoinverse)
- Least squares (via optimal solution)
- Dimensionality reduction (via low-rank approximation)
- Spectral theory (as generalization of eigendecomposition)

Master the SVD and you understand the engine that powers most of modern data science.

---

## Connections (Complete Arc)

- **Chapter 01 — Vectors:** The raw material. Singular vectors are special vectors in input/output spaces.
- **Chapter 02 — Independence:** Rank = number of independent singular directions (non-zero σᵢ).
- **Chapter 03 — Subspaces:** SVD explicitly gives bases for all four fundamental subspaces.
- **Chapter 05 — Linear Systems:** Pseudoinverse solves the "best" system when no exact solution exists.
- **Chapter 08 — Gram-Schmidt:** The U and V matrices in SVD have orthonormal columns — they're the "ideal" orthonormal bases for input and output spaces.
- **Chapter 09 — Least Squares:** A⁺ = VΣ⁺Uᵀ is the most general least-squares formula.
- **Chapter 12 — Spectral Theorem:** SVD for symmetric PSD matrices = spectral theorem. A = UΣVᵀ with U=V.

---

> [< Previous: 13 SVD Definition](13_SVD_Definition.md) | [Course Index](README.md)
>
> [Course practice and assessment status](README.md#b2-la--linear-algebra)
