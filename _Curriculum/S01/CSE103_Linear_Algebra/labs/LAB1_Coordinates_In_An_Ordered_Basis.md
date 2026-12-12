> [B2-LA syllabus](../README.md) · [Coordinates in a basis](../02_Linear_Independence_Basis.md#coordinates-in-a-basis)

# Lab 1. Recover exact coordinates

Allow 90 minutes. Use Python 3.10 or later and run commands from `labs/`. A vector is a pair of integers or `fractions.Fraction` values. A candidate basis is an ordered pair of those vectors. Your function returns a two-element tuple of `Fraction` values or raises `ValueError` for a dependent basis.

1. For basis `((2,1),(1,2))`, solve for the coordinates of `(5,4)` and `(1,0)` by elimination. Reconstruct both original vectors from the answers.
2. Copy [the starter](lab1/coordinates.py). Implement `coordinates(vector, basis)`. Treat basis vectors as columns. Use exact arithmetic and keep the input values unchanged. Reject a dependent pair even when the requested vector is zero.
3. Run `python lab1/check_lab.py PATH_TO_YOUR_COPY`. The [checker](lab1/check_lab.py) tests worked cases, dependent pairs and 243 vectors generated from known coefficients.
4. Choose a basis with a zero first coordinate whose determinant is a noninteger fraction. Add a case of your own. Explain why division by the first coordinate fails even when the basis is valid.

**Assessment, 10 points.** Three for the trace and reconstruction, four for the implementation and three for the new test and explanation.

<details><summary>Reference and expected result</summary>

Run `python lab1/check_lab.py lab1/reference/coordinates.py` against the [reference](lab1/reference/coordinates.py). Expect five tests and `OK`. The second coordinate pair is `(2/3, -1/3)`. With the ordered basis `((0,1/2),(2/3,0))`, the vector `(2,3)` has coordinates `(6,3)`. The first nonzero pivot can be found by swapping equations. The two-by-two determinant formula also avoids division by the first entry.

</details>
