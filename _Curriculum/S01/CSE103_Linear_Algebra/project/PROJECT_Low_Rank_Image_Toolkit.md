> [Syllabus](../README.md) · [Existing image compression example](../14_SVD_Applications.md#image-compression-via-svd)

# Project. Add low-rank reconstruction to the image toolkit

The [original capstone](../README.md#week-16--capstone) outlines several image operations. Implement its low-rank image feature. Choose the smallest rank that meets a given reconstruction-error bound, then compare its storage cost. Allow six hours. Use Python 3.10 or later with NumPy installed in the same environment. See the syllabus for the verified versions. The checker generates its own images.

## Interface and acceptance criteria

Copy [the starter](compression.py) and implement `compress(image, rank)`. A valid image is a nonempty two-dimensional NumPy array of signed integers, unsigned integers, or real floating-point numbers. Entries are finite and between 0 and 255 inclusive. Boolean images are invalid. Rank is a built-in Python `int` between 0 and the smaller image dimension, inclusive. Booleans and NumPy scalar integers are invalid ranks. Raise `ValueError` for invalid inputs. Reject nonfinite data before factorization. Leave the input array unchanged.

Return a tuple `(left, singular_values, right_t)` of NumPy arrays with dtype `float64`. For an m-by-n image and rank k, shapes are (m, k), (k,), and (k, n). Keep the k largest singular values in descending order. Columns of `left` and rows of `right_t` are orthonormal. Reconstruct the approximation with `(left * singular_values) @ right_t`. With k = 0 this product gives the zero image. Keep the raw reconstruction for error measurement. Display clipping can change its error and rank.

From the course root, run the checker on your submission. Expect ten tests, `OK`, and the completion message.

```text
python project/check_project.py PATH_TO_YOUR_COPY
```

The [reference](reference/compression.py) runs with `python project/check_project.py project/reference/compression.py`.

## Measure a storage trade-off

Use an 8-by-10 image with its upper-left 4-by-5 block filled with 3, its lower-right 4-by-5 block filled with 1, and zeros elsewhere. For ranks 0, 1, and 2, record the squared Frobenius error and the number of stored scalars. For each nonzero rank, compute factor storage as k(m+n+1). These are counts of stored entries. File headers and byte widths affect actual space. Choose the smallest k with squared error at most 20. Repeat the measurements on a rectangular image you create yourself and explain how its singular values affect your choice.

## Milestones

1. Spend two hours implementing input validation, factorization, and reconstruction.
2. Spend two hours running the checker and measuring both image fixtures.
3. Spend two hours documenting the results and writing the independent boundary test.

## Deliverables and grading

| Evidence | Points |
| --- | ---: |
| Correct input handling, shapes, and reconstruction. The checker accepts the submission. | 40 |
| Reproducible rank sweep for both images. Report commands, dimensions, errors, and storage counts. | 30 |
| Explain why discarded singular values determine the squared error. Use the orthogonality of the outer-product terms and justify the chosen rank under the stated error budget. | 20 |
| Include one additional boundary test and explain what defect it would expose. | 10 |

<details><summary>Reference measurements</summary>

The two constant blocks have orthogonal row and column directions. Their singular values are 3√20 and √20. The squared errors for k = 0, 1, and 2 are 200, 20, and 0 respectively. The factor storage counts are 0, 19, and 38 scalars against 80 original pixels. Rank one is the smallest rank meeting the error budget. If the cutoff splits a block of equal singular values, different valid factors can reconstruct different best approximations with the same error.

</details>
