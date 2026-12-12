from fractions import Fraction


def solve(rows):
    """Reduce a rectangular augmented matrix over the rationals."""
    matrix = [[Fraction(value) for value in row] for row in rows]
    equation_count = len(matrix)
    variable_count = len(matrix[0]) - 1
    pivot_row = 0
    pivots = []
    for column in range(variable_count + 1):
        source = next((row for row in range(pivot_row, equation_count)
                       if matrix[row][column] != 0), None)
        if source is None:
            continue
        matrix[pivot_row], matrix[source] = matrix[source], matrix[pivot_row]
        divisor = matrix[pivot_row][column]
        leading = [value / divisor for value in matrix[pivot_row]]
        matrix[pivot_row] = leading
        for index, row in enumerate(matrix):
            if index != pivot_row and row[column] != 0:
                scale = row[column]
                matrix[index] = [value - scale * basis for value, basis in zip(row, leading)]
        pivots.append(column)
        pivot_row += 1
        if pivot_row == equation_count:
            break

    if pivots and pivots[-1] == variable_count:
        pivots.pop()
        return "inconsistent", matrix, pivots
    status = "unique" if len(pivots) == variable_count else "infinite"
    return status, matrix, pivots
