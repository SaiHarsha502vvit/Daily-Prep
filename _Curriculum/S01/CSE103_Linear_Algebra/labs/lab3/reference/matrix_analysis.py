"""Analyze the exact rank and, for a square matrix, the determinant."""
from fractions import Fraction


def analyze(rows):
    matrix = [[Fraction(value) for value in row] for row in rows]
    row_count, column_count = len(matrix), len(matrix[0])
    pivot_row = 0
    determinant = Fraction(1)

    for column in range(column_count):
        source = next((row for row in range(pivot_row, row_count)
                       if matrix[row][column] != 0), None)
        if source is None:
            continue

        if source != pivot_row:
            matrix[pivot_row], matrix[source] = matrix[source], matrix[pivot_row]
            determinant = -determinant

        pivot = matrix[pivot_row][column]
        determinant *= pivot
        for row in range(pivot_row + 1, row_count):
            scale = matrix[row][column] / pivot
            if scale:
                for index in range(column, column_count):
                    matrix[row][index] -= scale * matrix[pivot_row][index]

        pivot_row += 1
        if pivot_row == row_count:
            break

    if row_count != column_count:
        return pivot_row, None
    if pivot_row < row_count:
        return pivot_row, Fraction(0)
    return pivot_row, determinant
