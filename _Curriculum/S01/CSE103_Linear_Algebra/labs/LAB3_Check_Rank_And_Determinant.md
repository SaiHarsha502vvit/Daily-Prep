> [B2-LA syllabus](../README.md) · [Rank and null space](../03_Subspaces_Rank_Null_Space.md) · [Determinants](../06_Determinants.md)

# Lab 3. Check rank and determinant by elimination

Allow two hours. Use Python 3.10 or later. Run the commands from `labs/`. Input is a nonempty rectangular array of rows with at least one column. The outer sequence and its rows may be lists or tuples. Entries may mix integers and `fractions.Fraction` values.

1. Reduce `[[0, 2], [3, 1]]` by hand. Count the pivots and explain how the row swap changes the determinant.
2. Copy [the starter](lab3/matrix_analysis.py) and implement `analyze(rows)`. Return the tuple `(rank, determinant)` with rank as an `int`. For a square matrix, the determinant is a `Fraction`, including zero. For a nonsquare matrix, report its rank and return `None` for the determinant. Preserve the input.
3. Track the effect of each row operation on the determinant. You can leave pivot rows unscaled and subtract multiples of them from lower rows. If you normalize a pivot row, record the divisor before changing the row.
4. Run `python lab3/check_lab.py PATH_TO_YOUR_COPY`. Expect five tests and `OK`. The checker compares your results against determinants of small square submatrices for 128 seeded cases.
5. Construct a rectangular matrix with full column rank and at least one zero row. Explain why its map is injective and give a target outside its image.

**Assessment, 10 points.** Three for the hand trace, four for the implementation and checks, and three for the independent case and explanation.

<details><summary>Reference and expected results</summary>

Run `python lab3/check_lab.py lab3/reference/matrix_analysis.py` for the [reference](lab3/reference/matrix_analysis.py). The swapped matrix has diagonal entries 3 and 2, giving determinant 6 after the swap. The original determinant is −6 and the rank is 2. For the independent case, use rows `[[1,0],[0,1],[0,0]]`. The two columns are independent, so the kernel is zero. The output always has third coordinate zero, so `(0,0,1)` is outside the image.

</details>
