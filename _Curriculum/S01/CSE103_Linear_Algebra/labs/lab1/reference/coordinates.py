"""Recover the exact coefficients of a vector in an ordered 2D basis."""

from fractions import Fraction


def coordinates(vector, basis):
    (x, y) = vector
    (a, c), (b, d) = basis
    determinant = a * d - b * c
    if determinant == 0:
        raise ValueError("basis columns are linearly dependent")
    return Fraction(d * x - b * y, determinant), Fraction(a * y - c * x, determinant)
