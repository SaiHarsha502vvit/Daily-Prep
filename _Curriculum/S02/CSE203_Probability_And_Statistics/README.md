# CSE203 — Probability & Statistics

**Folder:** S02 · **Programme:** [B4-PROB](../../PROGRAMME.md#b4--fourth-semester) · **Prerequisites:** [Discrete Mathematics](../../S01/CSE101_Discrete_Mathematics/README.md), [Linear Algebra](../../S01/CSE103_Linear_Algebra/README.md)

---

## Why This Course

Every CS decision involves uncertainty. How fast is this algorithm on average? Is this drug effective or just noisy data? Will this recommendation be clicked? Should I deploy v2 or wait for more A/B test data?

Use probability models to state what can happen, estimate how often it may happen, and explain which assumptions support the result. The chapters derive the formulas used in the labs and assessments.

---

## Study and assessment

Start with the 12 chapters and their solved challenges in the order below. Allow six weeks at about six hours per week for reading and assessment.

| Weeks | Chapters and work | Outcome |
| --- | --- | --- |
| 1–2 | 01–06, including the counting and Bayes challenges | Define a sample space, distinguish conditioning from independence, and derive an expectation from a distribution. |
| 3 | 07–10 and [Sheet 1](exercises/SHEET1_Probability_Models.md), [Lab 1](labs/LAB1_Load_Balancing_Tails.md) | Compute a tail probability, explain the effect of dependence, and compare an exact result with a bound. |
| 4 | 11–12 and [Sheet 2](exercises/SHEET2_Inference.md), [Lab 2](labs/LAB2_Compare_Two_Proportions.md) | Design and interpret a fixed-sample experiment using a declared test, interval, and minimum effect. |
| 5 | [Calibration project](project/PROJECT_Check_Experiment_Calibration.md) | Compare simulated decisions with exact outcome probabilities for a known data-generating process. |
| 6 | [90-minute final exam](exam/EXAM.md) | Transfer the models to fresh examples with justified assumptions and calculations. |

Use the stated rubrics when grading. Suggested weights are 20% for the two labs, 20% for the two sheets, 25% for the project, and 35% for the final. The assessed path uses Python 3 and no third-party packages. Chapters 07–12 use basic derivatives and integrals, sums, and square roots.

### Verification

Both lab checkers passed their references on Python 3.13 and rejected targeted calculation and eligibility errors. Checks cover larger binomial tails, both experiment groups, and completed test runs. Exact arithmetic and enumeration reproduced the worked sheet and exam answers. The calibration reference passed the hand case and reproduced the eligible mass independently for each scenario. The assessed path and the repaired examples were checked. A full line-by-line review of all 12 existing chapters remains open.

### Further reading

- For counting, conditional probability, and discrete distributions, use [MIT 6.041SC, Unit I](https://ocw.mit.edu/courses/6-041sc-probabilistic-systems-analysis-and-applied-probability-fall-2013/pages/unit-i/).
- For random variables, inequalities, and convergence, use the [MIT 18.600 lecture notes](https://ocw.mit.edu/courses/18-600-probability-and-random-variables-fall-2019/pages/lecture-notes/).
- For tests and confidence intervals on two proportions, use [Penn State STAT 200, Inference for Two Samples](https://online.stat.psu.edu/stat200/Lesson09).

## Course Arc

```
Unit 1: What Is Probability?
  Ch01 — Probability Axioms & Sample Spaces
  Ch02 — Counting: Permutations & Combinations
  Ch03 — Conditional Probability & Independence
  Ch04 — Bayes' Theorem & the Total Probability Law

Unit 2: Random Variables
  Ch05 — Discrete Random Variables & Expectation
  Ch06 — Common Discrete Distributions
  Ch07 — Continuous Random Variables & the PDF
  Ch08 — The Normal Distribution & the Central Limit Theorem

Unit 3: Multiple Variables & Convergence
  Ch09 — Joint Distributions, Covariance & Correlation
  Ch10 — Inequalities, LLN & Convergence

Unit 4: Statistical Inference
  Ch11 — Hypothesis Testing & p-values
  Ch12 — Confidence Intervals, CLT Applications & A/B Testing
```

---

## Chapter Index

| # | Title | Topics |
|---|-------|--------|
| [01](01_Probability_Axioms_Sample_Spaces.md) | Probability Axioms & Sample Spaces | Kolmogorov axioms, events, unions, complements |
| [02](02_Counting_Permutations_Combinations.md) | Counting: Permutations & Combinations | Multiplication rule, factorials, C(n,k), inclusion-exclusion |
| [03](03_Conditional_Probability_Independence.md) | Conditional Probability & Independence | P(A\|B), product rule, independence definition |
| [04](04_Bayes_Theorem_Total_Probability.md) | Bayes' Theorem & Total Probability | LOTP, Bayes, prior/posterior, base-rate neglect |
| [05](05_Discrete_Random_Variables_Expectation.md) | Discrete Random Variables & Expectation | PMF, CDF, E[X], linearity, variance |
| [06](06_Common_Discrete_Distributions.md) | Common Discrete Distributions | Bernoulli, Binomial, Geometric, Poisson |
| [07](07_Continuous_Random_Variables_PDF.md) | Continuous Random Variables & PDF | PDF, CDF, E[X], uniform, exponential |
| [08](08_Normal_Distribution_CLT.md) | Normal Distribution & CLT | Gaussian, Z-scores, CLT derivation, applications |
| [09](09_Joint_Distributions_Covariance.md) | Joint Distributions, Covariance & Correlation | Joint PMF/PDF, marginals, independence, Cov, Corr |
| [10](10_Inequalities_LLN_Convergence.md) | Inequalities, LLN & Convergence | Markov, Chebyshev, law of large numbers, convergence |
| [11](11_Hypothesis_Testing_P_Values.md) | Hypothesis Testing & p-values | Null/alternative, Type I/II errors, t-test, p-value meaning |
| [12](12_Confidence_Intervals_AB_Testing.md) | Confidence Intervals & A/B Testing | CI derivation, t-CI, A/B testing, statistical power |

---

## Prerequisites in Action

| Prior Course | What You'll Use |
|-------------|----------------|
| CSE101 Discrete Math | Sets and counting (sample spaces), proof by inclusion-exclusion |
| CSE103 Linear Algebra | Covariance matrix, PCA as variance maximization, multivariate Gaussian |

---

## Why This Matters for CS

| Topic | CS Application |
|-------|---------------|
| Bayes' Theorem | Spam filters, medical diagnosis, Naive Bayes classifier |
| Distributions | Algorithm average-case analysis (Quicksort pivot), network traffic modeling |
| CLT | Why the standardized mean of independent draws with a common distribution and finite positive variance approaches a normal distribution |
| Hypothesis testing | A/B testing for feature launches, drug trials, benchmark comparisons |
| Confidence intervals | "95% CI for latency: [42ms, 58ms]" — what this actually guarantees |
| Correlation | Feature selection in ML, Simpson's paradox |
