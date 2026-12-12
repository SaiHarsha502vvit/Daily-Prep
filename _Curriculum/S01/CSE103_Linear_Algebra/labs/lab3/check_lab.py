"""Check the lab contract against determinants of small minors."""
import importlib.util
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from random import Random
import sys
import unittest


def determinant(rows):
    if len(rows) == 1:
        return Fraction(rows[0][0])
    result = Fraction(0)
    sign = 1
    for column, entry in enumerate(rows[0]):
        minor = [row[:column] + row[column + 1:] for row in rows[1:]]
        result += sign * entry * determinant(minor)
        sign = -sign
    return result


def rank_from_minors(rows):
    for size in range(min(len(rows), len(rows[0])), 0, -1):
        for row_indexes in combinations(range(len(rows)), size):
            for column_indexes in combinations(range(len(rows[0])), size):
                minor = [[rows[row][column] for column in column_indexes] for row in row_indexes]
                if determinant(minor) != 0:
                    return size
    return 0


class MatrixAnalysisTests(unittest.TestCase):
    def test_row_swaps_and_fractional_pivots(self):
        self.assertEqual(candidate.analyze([[0, 2], [3, 1]]), (2, Fraction(-6)))
        rows = [[Fraction(1, 3), 2], [1, Fraction(1, 2)]]
        self.assertEqual(candidate.analyze(rows), (2, Fraction(-11, 6)))

    def test_singular_and_zero_matrices(self):
        self.assertEqual(candidate.analyze([[1, 2], [2, 4]]), (1, Fraction(0)))
        self.assertEqual(candidate.analyze([[0, 0], [0, 0]]), (0, Fraction(0)))
        self.assertEqual(candidate.analyze([[0]]), (0, Fraction(0)))
        self.assertEqual(candidate.analyze([[5]]), (1, Fraction(5)))

    def test_rectangular_maps_and_untouched_input(self):
        rows = [[0, 1, 2], [0, 2, 4]]
        self.assertEqual(candidate.analyze(rows), (1, None))
        self.assertEqual(rows, [[0, 1, 2], [0, 2, 4]])
        self.assertEqual(candidate.analyze(((0, 1), (0, 0), (2, 0))), (2, None))
        self.assertEqual(candidate.analyze([[0, 0]]), (0, None))

    def test_exactness_types_and_shapes(self):
        big = 10**20
        self.assertEqual(candidate.analyze([[big + 1, 1], [1, big]]),
                         (2, Fraction((big + 1) * big - 1)))
        tiny = Fraction(1, 10**12)
        self.assertEqual(candidate.analyze([[tiny, 0], [0, tiny]]),
                         (2, Fraction(1, 10**24)))
        self.assertEqual(candidate.analyze([[1, 1], [1, 1 + tiny]]),
                         (2, tiny))
        for rows, expected in (([[5]], (1, Fraction(5))), ([[0]], (0, Fraction(0))),
                               ([[0, 0], [0, 0]], (0, Fraction(0))),
                               ([[1, 2], [2, 4]], (1, Fraction(0)))):
            result = candidate.analyze(rows)
            self.assertEqual(result, expected)
            self.assertIs(type(result), tuple)
            self.assertIs(type(result[0]), int)
            self.assertIsInstance(result[1], Fraction)
        four = [[2, 0, 0, 1], [0, 0, 3, 0], [0, 1, 0, 0], [1, 0, 0, 0]]
        self.assertEqual(candidate.analyze(four), (4, Fraction(3)))
        result = candidate.analyze([[0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1], [1, 0, 0, 0]])
        self.assertEqual(result, (4, Fraction(-1)))
        self.assertIsInstance(result[1], Fraction)
        self.assertEqual(candidate.analyze(((0, 1), (1, 0))), (2, Fraction(-1)))
        # pivot columns beyond the row count, and a leading all-zero column
        self.assertEqual(candidate.analyze([[0, 0, 0, 1], [0, 0, 0, 0], [0, 0, 0, 0]]), (1, None))
        self.assertEqual(candidate.analyze([[0, 0, 1, 0], [0, 0, 0, 1]]), (2, None))
        self.assertEqual(candidate.analyze([[0, 0], [0, 0], [0, 1]]), (1, None))
        self.assertEqual(candidate.analyze([[0, 1, 0, 0, 0], [0, 0, 0, 0, 1], [0, 0, 0, 0, 2]]), (2, None))
        self.assertEqual(candidate.analyze([[1, 0], [0, 1], [0, 0]]), (2, None))
        snapshot = [[Fraction(1, 2), 0, 3], [0, 0, 1], [4, 0, 5]]
        copy = [list(r) for r in snapshot]
        candidate.analyze(snapshot)
        self.assertEqual(snapshot, copy)
        self.assertTrue(all(type(r) is list for r in snapshot))

    def test_against_minor_oracle(self):
        random = Random(103)
        for height, width in ((2, 2), (3, 3), (3, 4), (4, 3)):
            for _ in range(32):
                rows = [[Fraction(random.randint(-3, 3), random.randint(1, 3))
                         for _ in range(width)] for _ in range(height)]
                expected_det = determinant(rows) if height == width else None
                with self.subTest(rows=rows):
                    result = candidate.analyze(rows)
                    self.assertIsInstance(result, tuple)
                    self.assertEqual(result, (rank_from_minors(rows), expected_det))
                    self.assertIs(type(result[0]), int)
                    if height == width:
                        self.assertIsInstance(result[1], Fraction)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    path = Path(sys.argv.pop(1))
    spec = importlib.util.spec_from_file_location("candidate", path)
    candidate = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(candidate)
    except SystemExit as error:
        raise SystemExit("Candidate exited before the checker could run") from error
    unittest.main(verbosity=2)
