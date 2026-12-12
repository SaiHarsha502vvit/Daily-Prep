"""Check the artifact by reconstructing images with known optimal errors."""
import importlib.util
from pathlib import Path
import subprocess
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
            self.assertIs(array.dtype.type, np.float64)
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
        np.testing.assert_allclose(error_sq, expected_error_sq, rtol=1e-10, atol=1e-8)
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
            np.zeros((2, 3, 4)), np.array([[1 + 1j]]),
            np.array([["1"]]), np.array([[True]]), np.array([[-0.01]]), np.array([[256]])
        ):
            with self.subTest(image=image), self.assertRaises(ValueError):
                candidate.compress(image, 0)

    def test_rejects_invalid_ranks(self):
        for rank in (-1, 3, 1.0, True, np.int64(1), "1"):
            with self.subTest(rank=rank), self.assertRaises(ValueError):
                candidate.compress(np.zeros((2, 4)), rank)

    def test_rejects_nonfinite_pixels_before_factorization(self):
        for pixel in (np.nan, np.inf, -np.inf):
            with self.subTest(pixel=pixel):
                with self.assertRaises(ValueError) as rejection:
                    candidate.compress(np.array([[pixel]]), 0)
                self.assertNotIsInstance(rejection.exception, np.linalg.LinAlgError)

    def test_preserves_inclusive_pixel_bounds_and_unsigned_values(self):
        image = np.array([[255, 0], [0, 128]], dtype=np.uint8)
        rebuilt = self.check_compression(image, 2, [255, 128], 0)
        np.testing.assert_allclose(rebuilt, image, atol=1e-10)

    def test_varied_images_at_every_rank(self):
        rng = np.random.default_rng(103)
        for shape in ((1, 7), (7, 1), (2, 5), (5, 3), (4, 4), (6, 7)):
            images = (rng.integers(0, 256, size=shape, dtype=np.uint8),
                      rng.uniform(0, 255, size=shape))
            for image in images:
                singular_values = np.linalg.svd(image.astype(np.float64), compute_uv=False)
                for rank in range(min(shape) + 1):
                    with self.subTest(shape=shape, dtype=image.dtype, rank=rank):
                        discarded = singular_values[rank:]
                        self.check_compression(image, rank, singular_values[:rank],
                                               discarded @ discarded)


COMPLETION = "Verified compression checker passed {count} tests."


def run_candidate(path):
    global candidate
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("candidate", path)
    candidate = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(candidate)
    except SystemExit as error:
        raise SystemExit("Candidate exited before the checker could run") from error
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CompressionTests)
    count = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.testsRun != count:
        return 1
    print(COMPLETION.format(count=count), flush=True)
    return 0


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--candidate":
        return run_candidate(Path(sys.argv[2]))
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python check_project.py PATH_TO_YOUR_COPY")
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--candidate", sys.argv[1]],
        text=True, stdout=subprocess.PIPE,
    )
    print(result.stdout, end="")
    expected = COMPLETION.format(count=unittest.defaultTestLoader
                                 .loadTestsFromTestCase(CompressionTests).countTestCases())
    if result.returncode != 0 or expected not in result.stdout.splitlines():
        raise SystemExit("Submission did not complete all checks successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
