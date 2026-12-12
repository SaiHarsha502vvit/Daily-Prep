"""Check classification and canonical augmented row reduction."""
import importlib.util
from fractions import Fraction
from pathlib import Path
import sys
import unittest


class SystemTests(unittest.TestCase):
    def test_swap_and_fractions(self):
        rows = ((0, 2, 1), (3, 1, 2))
        expected = ("unique", [[1, 0, Fraction(1, 2)], [0, 1, Fraction(1, 2)]], [0, 1])
        result = candidate.solve(rows)
        self.assertEqual(result, expected)
        self.assertTrue(all(isinstance(value, Fraction) for row in result[1] for value in row))

    def test_exact_thirds_with_a_repeated_constraint(self):
        rows = [[3, 0, 1], [0, 3, 2], [6, 0, 2]]
        self.assertEqual(candidate.solve(rows), (
            "unique", [[1, 0, Fraction(1, 3)], [0, 1, Fraction(2, 3)], [0, 0, 0]], [0, 1]
        ))

    def test_free_variable(self):
        rows = [[1, 2, 3, 4], [2, 4, 6, 8]]
        self.assertEqual(candidate.solve(rows), ("infinite", [[1, 2, 3, 4], [0, 0, 0, 0]], [0]))
        self.assertEqual(rows, [[1, 2, 3, 4], [2, 4, 6, 8]])

    def test_inconsistency_and_augmented_pivot(self):
        rows = [[1, 1, 2], [2, 2, 5]]
        self.assertEqual(candidate.solve(rows), ("inconsistent", [[1, 1, 0], [0, 0, 1]], [0]))

    def test_overdetermined_with_full_coefficient_rank_and_no_solution(self):
        rows = [[1, 0, 1], [0, 1, 1], [1, 1, 3]]
        self.assertEqual(candidate.solve(rows), (
            "inconsistent", [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0, 1]
        ))

    def test_overdetermined_with_free_variable(self):
        rows = [[1, 1, 2], [2, 2, 4], [3, 3, 6]]
        self.assertEqual(candidate.solve(rows), (
            "infinite", [[1, 1, 2], [0, 0, 0], [0, 0, 0]], [0]
        ))

    def test_contradiction_followed_by_a_zero_row(self):
        for rows in ([[1, 1, 2], [2, 2, 5], [0, 0, 0]], [[0, 0, 0], [1, 1, 2], [2, 2, 5]]):
            with self.subTest(rows=rows):
                self.assertEqual(candidate.solve(rows), (
                    "inconsistent", [[1, 1, 0], [0, 0, 1], [0, 0, 0]], [0]
                ))

    def test_swap_preserves_caller_rows(self):
        rows = [[0, 1, 1], [1, 0, 2]]
        self.assertEqual(candidate.solve(rows), ("unique", [[1, 0, 2], [0, 1, 1]], [0, 1]))
        self.assertEqual(rows, [[0, 1, 1], [1, 0, 2]])

    def test_exact_large_and_fractional_inputs(self):
        scale = 10**20 + 1
        denominator = scale**2 - 1
        rows = [[scale, 1, 1], [1, scale, 2]]
        self.assertEqual(candidate.solve(rows), (
            "unique",
            [[1, 0, Fraction(scale - 2, denominator)], [0, 1, Fraction(2 * scale - 1, denominator)]],
            [0, 1],
        ))
        for offset in range(1, 9):
            p = Fraction(2 * offset + 1, 7)
            q = Fraction(1 - offset, 11)
            rows = [[0, 1, q], [Fraction(1, 3), 2, p / 3 + 2 * q], [0, -2, -2 * q]]
            with self.subTest(p=p, q=q):
                self.assertEqual(candidate.solve(rows), (
                    "unique", [[1, 0, p], [0, 1, q], [0, 0, 0]], [0, 1]
                ))

    def test_zero_system(self):
        self.assertEqual(candidate.solve([[0, 0, 0]]), ("infinite", [[0, 0, 0]], []))
        self.assertEqual(candidate.solve([[0, 0, 3]]), ("inconsistent", [[0, 0, 1]], []))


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
