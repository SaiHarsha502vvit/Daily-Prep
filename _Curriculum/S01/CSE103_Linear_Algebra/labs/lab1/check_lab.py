"""Check exact coordinates and dependence using original vectors."""
import importlib.util
from fractions import Fraction
from itertools import product
from pathlib import Path
import sys
import unittest


class CoordinateTests(unittest.TestCase):
    def test_worked_examples(self):
        basis = ((2, 1), (1, 2))
        self.assertEqual(candidate.coordinates((5, 4), basis), (2, 1))
        self.assertEqual(candidate.coordinates((1, 0), basis), (Fraction(2, 3), Fraction(-1, 3)))
        self.assertEqual(candidate.coordinates((5, 4), basis[::-1]), (1, 2))
        self.assertEqual(candidate.coordinates((0, 0), basis), (0, 0))

    def test_dependent_basis(self):
        for basis in (((1, 2), (2, 4)), ((0, 0), (1, 0)), ((0, 0), (0, 0))):
            with self.subTest(basis=basis), self.assertRaises(ValueError):
                candidate.coordinates((0, 0), basis)

    def test_fractional_basis_and_small_nonzero_determinant(self):
        half = Fraction(1, 2)
        self.assertEqual(candidate.coordinates((1, 1), ((half, 0), (0, half))), (2, 2))
        scale = Fraction(1, 10**12)
        self.assertEqual(candidate.coordinates((1, 1), ((1, 0), (0, scale))), (1, 10**12))
        for basis in (((2, 4), (1, 2)), ((half, 1), (1, 2)), ((0, 1), (0, 5))):
            with self.subTest(basis=basis), self.assertRaises(ValueError):
                candidate.coordinates((1, 1), basis)

    def test_large_denominator(self):
        left, right = 1000003, 1000033
        denominator = left * right - 1
        result = candidate.coordinates((1, 1), ((left, 1), (1, right)))
        self.assertEqual(result, (Fraction(right - 1, denominator), Fraction(left - 1, denominator)))

    def test_recover_generated_coordinates_exactly(self):
        for basis in (((2, 1), (1, 2)), ((0, 3), (2, 1)), ((1, -3), (4, 0))):
            (a, c), (b, d) = basis
            coefficients = [Fraction(n, 3) for n in range(-4, 5)]
            for alpha, beta in product(coefficients, repeat=2):
                vector = (a * alpha + b * beta, c * alpha + d * beta)
                actual = candidate.coordinates(vector, basis)
                self.assertIsInstance(actual, tuple)
                self.assertEqual(actual, (alpha, beta))
                self.assertTrue(all(isinstance(value, Fraction) for value in actual))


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
