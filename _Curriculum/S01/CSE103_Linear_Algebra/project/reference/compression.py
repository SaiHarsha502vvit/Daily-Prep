"""Reference implementation of the image toolkit's low-rank approximation."""
import numpy as np


def compress(image, rank):
    """Return (left, singular_values, right_t) for the requested rank."""
    if not isinstance(image, np.ndarray) or image.ndim != 2 or not image.size:
        raise ValueError("image must be a nonempty two-dimensional array")
    if image.dtype.kind not in "iuf" or not np.all(np.isfinite(image)):
        raise ValueError("pixel values must be finite real numbers")
    if np.any(image < 0) or np.any(image > 255):
        raise ValueError("pixel values must be between 0 and 255")
    if type(rank) is not int or not 0 <= rank <= min(image.shape):
        raise ValueError("rank must be an integer between zero and the smaller dimension")

    left, singular_values, right_t = np.linalg.svd(image.astype(np.float64), full_matrices=False)
    return left[:, :rank], singular_values[:rank], right_t[:rank, :]
