from itertools import product
from math import isclose
from pathlib import Path
import sys
from statistics import NormalDist
import unittest


class ProportionTests(unittest.TestCase):
    def test_known_experiment(self):
        actual = self.summarize(400, 10000, 510, 10000)
        expected = (0.011, 3.73236426456, 0.00018969092, 0.00522551268, 0.01677448732)
        self.assertIsInstance(actual, tuple)
        self.assertEqual(len(actual), 5)
        for got, target in zip(actual, expected):
            self.assertAlmostEqual(got, target, places=9)

    def test_group_order_and_unequal_sizes(self):
        normal = NormalDist()
        for size_a, size_b, successes_a, successes_b in product(
            (50, 115, 1000), (64, 220), (10, 25, 40), (12, 32, 54)
        ):
            with self.subTest(counts=(successes_a, size_a, successes_b, size_b)):
                a = successes_a / size_a
                b = successes_b / size_b
                pooled = (successes_a + successes_b) / (size_a + size_b)
                lift, z, p, lower, upper = self.summarize(successes_a, size_a, successes_b, size_b)
                self.assertAlmostEqual(lift, b - a)
                self.assertAlmostEqual(
                    z * z, lift**2 * size_a * size_b / ((size_a + size_b) * pooled * (1 - pooled))
                )
                self.assertTrue(isclose(p, 2 * normal.cdf(-abs(z)), abs_tol=1e-12))
                self.assertAlmostEqual((upper + lower) / 2, lift)
                self.assertAlmostEqual(
                    ((upper - lower) / 3.92)**2, (1 - a) * a / size_a + (1 - b) * b / size_b
                )
                for original, swapped in zip(
                    (-lift, -z, p, -upper, -lower),
                    self.summarize(successes_b, size_b, successes_a, size_a),
                ):
                    self.assertAlmostEqual(original, swapped)

    def test_small_cells_and_invalid_counts(self):
        for counts in (
            (9, 20, 10, 20), (10, 19, 10, 20), (10, 20, 9, 20), (10, 20, 11, 20),
            (10, 20, -1, 0), (10, 20, 21, 20), (20, 20, 10, 20), (10, 20, 20, 20),
            (10.5, 25, 11, 25), (10.0, 20, 10, 20), (10, 20.0, 10, 20),
            (10, 20, 10, 20.0), ("10", 20, 10, 20), (None, 20, 10, 20),
            (10, 20, 10, True),
        ):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                self.summarize(*counts)
        self.assertEqual(self.summarize(10, 20, 10, 20)[2], 1.0)


def setup(submission):
    ProportionTests.summarize = staticmethod(submission.summarize)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
    from check_python_submission import check

    raise SystemExit(check(__file__, ProportionTests, setup))
