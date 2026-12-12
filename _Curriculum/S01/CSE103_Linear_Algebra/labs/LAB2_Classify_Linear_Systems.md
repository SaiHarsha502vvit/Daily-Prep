> [B2-LA syllabus](../README.md) · [Gaussian elimination](../05_Linear_Systems_Gaussian_Elimination.md)

# Lab 2. Classify a linear system by its pivots

Allow two hours. Run commands from `labs/`. Use Python 3.10 or later. Input is a nonempty rectangular matrix of augmented rows with at least one coefficient and a final right-hand-side column. All entries are integers or fractions.

1. Reduce `[[1,1,2],[2,2,5]]` by hand. Mark any pivot in the augmented column and explain its meaning.
2. Copy [the starter](lab2/systems.py). Implement `solve(rows)`. Return the tuple `(status, matrix, pivots)`. Use `unique`, `infinite`, or `inconsistent` as the status. Return the full augmented matrix in reduced row echelon form as a list of lists of `Fraction` values. Put zero rows at the bottom. Each pivot is one with zeros above and below it, including a pivot in the right-hand-side column when the system is inconsistent. Return `pivots` as a list of zero-based coefficient pivot columns. Preserve the input.
3. Run `python lab2/check_lab.py PATH_TO_YOUR_COPY`. Expect ten tests and `OK`. Verify that your solver swaps rows when a later row supplies the needed pivot.
4. Add a consistent overdetermined system with exactly one solution. Show why the equation count alone cannot settle uniqueness.

**Assessment, 10 points.** Three for row traces, four for the implementation and three for the additional fixture and explanation.

<details><summary>Reference and expected result</summary>

Run `python lab2/check_lab.py lab2/reference/systems.py` for the [reference](lab2/reference/systems.py). The contradiction reduces to `[[1,1,0],[0,0,1]]`, with the pivot in the last column recording `0 = 1`. For the extra case, `x=2`, `y=3`, `x+y=5` has three equations and a unique solution because the third equation agrees and both coefficient columns have pivots.

</details>
