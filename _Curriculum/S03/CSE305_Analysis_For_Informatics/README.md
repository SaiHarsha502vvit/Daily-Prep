# CSE305: Analysis for Informatics

> **Navigation**: [Semester S03](../README.md) | [Programme entry B3-AN](../../PROGRAMME.md#b3--third-semester) | [Lesson standard](../../TEMPLATES/LEARNING_DOC_STANDARD.md)

| | |
| --- | --- |
| **What you can do afterwards** | (1) Decide whether a sequence or series converges, and prove it with an ε-argument or a named test. (2) Use continuity and the intermediate value theorem to show that a root exists, and bisection to find it. (3) Differentiate, and bound the error of a Taylor polynomial. (4) Compute integrals exactly and decide when an improper integral is finite. (5) Find the extrema of a function of several variables, with and without a constraint. |
| **Modelled on** | TUM MA0902 *Analysis für Informatik* (8 ECTS) |
| **Time** | 16 weeks, about 8 hours a week |
| **Before you start** | School algebra and functions. [CSE101](../../S01/CSE101_Discrete_Mathematics/README.md): quantifiers (its chapter 2, section 4.3 is the "for every ε > 0" pattern this course uses all the time), proof by induction and contradiction. Basic Python for the labs. |
| **Status** | In development (2026-12-13). Lectures 1 to 4 are written and independently reviewed; lectures 5 to 12, the labs, the sheets and the exam are not written yet. |

## Why you need this course

A computer only ever does finitely many steps, so why does a programmer need limits? Because almost every question about a program that runs "long enough" is a question about a limit:

- **Does it converge?** An iterative method (Newton's method, gradient descent, PageRank) is a sequence. Whether it settles, and how fast, is lecture 2 and lecture 3.
- **How big is the error?** `math.sin` and `math.exp` are computed from polynomials. The Taylor remainder (lecture 7) tells you how many terms give a correct double.
- **How fast does it grow?** "O(n log n)" is a statement about a limit of a ratio. Lecture 6 gives you the tool (L'Hôpital) to compare growth rates exactly.
- **Where is the minimum?** Training a model means finding where a gradient is zero. Lectures 11 and 12 are that, in several variables and under constraints.
- **What is the probability?** A continuous distribution is a density, and a probability is an integral of it (lectures 8 and 9).

## Plan

| Week | Lecture | Lab or sheet |
| --- | --- | --- |
| 1 | [1. Real numbers: why the rationals have holes, and completeness](01_Real_Numbers_And_Completeness.md) | |
| 2 | [2. Sequences and limits: the ε-N definition, monotone sequences](02_Sequences_And_Limits.md) | Sheet 1 |
| 3 to 4 | [3. Series: geometric, harmonic, comparison, ratio and root tests, alternating series, rearrangement](03_Series.md) | Lab 1: convergence, measured and proved |
| 5 | [4. Continuity and the intermediate value theorem](04_Continuity_And_The_IVT.md) | Sheet 2 |
| 6 | 5. The derivative: definition, rules, the chain rule | Lab 2: bisection and Newton |
| 7 | 6. The mean value theorem, monotonicity, L'Hôpital | |
| 8 | 7. Taylor polynomials and the remainder | Sheet 3, Lab 3: how many terms? |
| 9 to 10 | 8. The Riemann integral and the fundamental theorem | |
| 11 | 9. Integration techniques and improper integrals | Sheet 4, Lab 4: exact against approximate |
| 12 | 10. Power series, exp and log | |
| 13 to 14 | 11. Several variables: partial derivatives, gradient, chain rule | Sheet 5 |
| 15 | 12. Extrema and Lagrange multipliers | Lab 5: a constrained optimum |
| 16 | Revision and final exam | Exam |

The labs use only Python's standard library: `fractions` for exact arithmetic and `decimal` for chosen precision, so every bound in the course is checked by running code, and nothing needs installing.

## What counts for your result

| Part | Weight |
| --- | --- |
| Five labs (graded by a checker) | 30% |
| Five exercise sheets (worked answers, marked by the key) | 20% |
| Final exam (120 minutes, written) | 50% |

## Reading

The lectures are written to be read on their own. For a second explanation, two standard books fit this course: Stephen Abbott, *Understanding Analysis* (2nd edition, 2015), and Kenneth A. Ross, *Elementary Analysis: The Theory of Calculus* (2nd edition, 2013), which covers the same ground with more examples. The chapter titles below were read from the publisher's contents pages on 2026-12-12.

| Lectures | Abbott | Ross |
| --- | --- | --- |
| 1 | Ch 1 *The Real Numbers* | Ch 1 *Introduction* |
| 2 and 3 | Ch 2 *Sequences and Series* | Ch 2 *Sequences* (for lecture 2) |
| 4 | Ch 4 *Functional Limits and Continuity* | Ch 3 *Continuity* |
| 5 to 7 | Ch 5 *The Derivative* | Ch 5 *Differentiation* |
| 8 and 9 | Ch 7 *The Riemann Integral* | Ch 6 *Integration* |
| 10 | Ch 6 *Sequences and Series of Functions* | Ch 4 *Sequences and Series of Functions* |

Neither book covers several variables, which is the subject of lectures 11 and 12.

## Where you meet this again

| Course | What it uses from here |
| --- | --- |
| [CSE304 Numerical Methods](../CSE304_Numerical_Methods/README.md) | [Numerical differentiation](../CSE304_Numerical_Methods/07_Numerical_Differentiation.md) and [integration](../CSE304_Numerical_Methods/08_Numerical_Integration.md) approximate what lectures 5, 7 and 8 define exactly; their error terms are Taylor remainders. |
| [CSE203 Probability and Statistics](../../S02/CSE203_Probability_And_Statistics/README.md) | [Continuous random variables](../../S02/CSE203_Probability_And_Statistics/07_Continuous_Random_Variables_PDF.md) are densities and integrals (lectures 8 and 9). |
| [CSE202 Algorithms and Complexity](../../S02/CSE202_Algorithms_And_Complexity/README.md) | Growth rates and asymptotic comparisons are limits of ratios (lectures 2 and 6). |
| [Math for ML](../../../25_Python_ML_DL_NLP/04_Math_For_ML.md) | Its calculus part uses gradients and the chain rule (lectures 5 and 11) to explain how models learn. |
