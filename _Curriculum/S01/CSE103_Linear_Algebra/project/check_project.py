"""Check the artifact by reconstructing images with known optimal errors."""
import importlib.util
from pathlib import Path
import sys
import unittest

import numpy as np


class CompressionTests(unittest.TestCase):
    def check_compression(self, image, rank, expected_values, expected_error_sq):
        before = image.copy()
        result = candidate.compress(image, rank)
        self.assertIsInstance(result, tuple)
        left, values, right_t = result
        for array in result:
            self.assertIsInstance(array, np.ndarray)
            self.assertEqual(array.dtype.kind, "f")
            self.assertTrue(np.isfinite(array).all())
        self.assertEqual(left.shape, (image.shape[0], rank))
        self.assertEqual(values.shape, (rank,))
        self.assertEqual(right_t.shape, (rank, image.shape[1]))
        self.assertTrue(np.all(values >= 0))
        self.assertTrue(np.all(values[:-1] >= values[1:]))
        np.testing.assert_allclose(left.T @ left, np.eye(rank), atol=1e-10)
        np.testing.assert_allclose(right_t @ right_t.T, np.eye(rank), atol=1e-10)
        np.testing.assert_allclose(values, expected_values, rtol=1e-10, atol=1e-10)
        rebuilt = (left * values) @ right_t
        error_sq = np.linalg.norm(before.astype(float) - rebuilt, "fro") ** 2
        self.assertAlmostEqual(error_sq, expected_error_sq, places=8)
        np.testing.assert_array_equal(image, before)
        return rebuilt

    def test_rank_sweep_on_two_bands(self):
        image = np.zeros((8, 10))
        image[:4, :5] = 3
        image[4:, 5:] = 1
        values = np.array([3 * np.sqrt(20), np.sqrt(20)])
        for rank in (0, 1, 2):
            with self.subTest(rank=rank):
                self.check_compression(image, rank, values[:rank], [200, 20, 0][rank])

    def test_tall_rank_one_integer_input(self):
        image = np.outer(np.array([1, 2, 3, 4, 5], dtype=np.uint8), [1, 2])
        image.setflags(write=False)
        rebuilt = self.check_compression(image, 1, [np.sqrt(275)], 0)
        np.testing.assert_allclose(rebuilt, image, atol=1e-10)

    def test_tied_singular_values(self):
        image = np.array([[4., 0., 0.], [0., 4., 0.]])
        self.check_compression(image, 1, [4], 16)
        self.check_compression(image, 2, [4, 4], 0)

    def test_zero_image_retains_requested_shape(self):
        self.check_compression(np.zeros((2, 4)), 2, [0, 0], 0)

    def test_distinct_modes_with_unaligned_columns(self):
        image = np.array([[3., 1.], [1., 3.], [0., 0.]])
        self.check_compression(image, 1, [4], 4)

    def test_rejects_invalid_images(self):
        for image in (
            [[1]], np.array(1), np.array([1]), np.empty((0, 2)), np.empty((2, 0)),
            np.array([[np.nan]]), np.array([[np.inf]]), np.array([[1 + 1j]]),
            np.array([["1"]]), np.array([[True]]), np.array([[-0.01]]), np.array([[256]])
        ):
            with self.subTest(image=image), self.assertRaises(ValueError):
                candidate.compress(image, 0)

    def test_rejects_invalid_ranks(self):
        for rank in (-1, 3, 1.0, True, "1"):
            with self.subTest(rank=rank), self.assertRaises(ValueError):
                candidate.compress(np.eye(2), rank)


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
