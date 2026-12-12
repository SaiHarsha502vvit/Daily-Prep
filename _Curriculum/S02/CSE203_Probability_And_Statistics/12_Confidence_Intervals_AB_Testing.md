# Chapter 12 — Confidence Intervals & A/B Testing

> [← 11 Hypothesis Testing & p-values](11_Hypothesis_Testing_P_Values.md) | [Course Index](README.md)

---

## The Problem: A Sample Gave Us a Number. How Wrong Could We Be?

You measure average response time for 100 servers: X̄ = 47ms. But you only sampled 100 of 10,000 servers. How far off is 47ms from the true fleet mean?

You run an A/B test. Group A converts at 6.2%, Group B at 7.8%. Is that gap real — or could the true rates be tied and you just got unlucky samples?

A **confidence interval** directly answers the first question. **A/B testing** formalizes the second. Both are built on the CLT from Chapter 08 and the hypothesis testing logic from Chapter 11.

---

## The Confidence Interval: Inverting a Hypothesis Test

**Setup:** True population mean μ is unknown. You observe sample mean X̄ from n observations with known σ (or large n so s ≈ σ).

From CLT: X̄ ~ Normal(μ, σ²/n).

Standardize: Z = (X̄ - μ) / (σ/√n) ~ Normal(0,1).

We know: P(-z_{α/2} ≤ Z ≤ z_{α/2}) = 1 - α.

Substitute and rearrange:

```
P(-z_{α/2} ≤ (X̄ - μ)/(σ/√n) ≤ z_{α/2}) = 1 - α

P(X̄ - z_{α/2}·σ/√n ≤ μ ≤ X̄ + z_{α/2}·σ/√n) = 1 - α
```

**95% Confidence Interval** (α = 0.05, z_{α/2} = z_{0.025} = 1.96):

```
CI = X̄ ± 1.96 × σ/√n
```

**This is the key formula in all of applied statistics.**

**Worked example:** Response times, X̄ = 47ms, σ = 10ms, n = 100.

```
CI = 47 ± 1.96 × 10/√100 = 47 ± 1.96 × 1 = 47 ± 1.96 = (45.04, 48.96)
```

The 95% CI for the true fleet mean is (45.0, 49.0)ms.

---

## What "95% Confidence" Actually Means

This is the most misunderstood concept in statistics. Commit this:

**The interval is random. μ is fixed (but unknown).**

Before you collect data: 95% of the intervals you WOULD construct this way contain μ.

After you collect data: your specific interval either contains μ or it doesn't. There is no probability — it's a fact you just don't know.

**The correct interpretation:**
"We used a procedure that generates intervals containing the true parameter 95% of the time."

**NOT correct:**
- "There's a 95% probability μ is in (45, 49)." ← μ is fixed, not random.
- "We're 95% sure the true mean is in this range." ← Same problem.

**Analogy:** A broken clock is either right or wrong. You can't say "it's 95% right." But if you have 100 broken clocks and 95 of them show the correct time, you can say "95% of these clocks are right."

---

## The t-Distribution: When σ is Unknown

In practice, σ is usually unknown — you use the sample standard deviation s.

Replace σ/√n with s/√n, and replace z_{α/2} with t_{α/2, n-1} (the critical value from the t-distribution with n-1 degrees of freedom):

```
CI = X̄ ± t_{α/2, n-1} × s/√n
```

The t-distribution has heavier tails than Normal because estimating σ from data adds uncertainty. As n → ∞, t_{n-1} → Normal(0,1), so t_{α/2} → z_{α/2}.

| n | t_{0.025, n-1} | vs z = 1.96 |
|---|----------------|-------------|
| 5 | 2.776 | 42% wider |
| 10 | 2.228 | 14% wider |
| 30 | 2.042 | 4% wider |
| 100 | 1.984 | 1% wider |
| ∞ | 1.960 | same |

For an independent sample from a normal population, the t-interval is exact at any sample size with a defined sample variance. For other populations it is an approximation. Skew and heavy tails can require much larger samples. A sample of 30 is a rule of thumb.

---

## Margin of Error and Sample Size Calculation

**Margin of error:** E = z_{α/2} × σ/√n

To achieve a desired margin of error E with confidence 1-α:

```
E = z_{α/2} × σ/√n

Solve for n:   n = (z_{α/2} × σ / E)²
```

**Worked example:** You want a 95% CI for response time with E = ±2ms, and σ ≈ 10ms (from historical data).

```
n = (1.96 × 10 / 2)² = (9.8)² = 96.04 → n = 97 requests.
```

To cut the margin in half, quadruple the sample size (because √n appears in the denominator).

---

## CI for Proportions

For a binary outcome (click/no-click, success/failure, conversion/not), the natural estimator is the sample proportion p̂ = X/n.

By CLT (using p̂ as the estimator):

```
SE(p̂) = √(p̂(1-p̂)/n)

95% CI for p: p̂ ± 1.96 × √(p̂(1-p̂)/n)
```

**Worked example:** 82 conversions in 1000 visitors. p̂ = 82/1000 = 0.082.

```
SE = √(0.082 × 0.918 / 1000) = √(0.0000753) ≈ 0.00867

95% CI: 0.082 ± 1.96 × 0.00867 = 0.082 ± 0.017 = (0.065, 0.099)
```

True conversion rate is between 6.5% and 9.9% (95% confidence).

---

## A/B Testing: The Full Framework

An A/B test is a two-sample hypothesis test combined with a CI on the difference.

**Setup:**
- Control (A): nA observations, conversion rate p̂_A
- Treatment (B): nB observations, conversion rate p̂_B
- We want to know: is p_B > p_A?

**Step 1 — State hypotheses:**
```
H₀: p_A = p_B (no difference)
H₁: p_B > p_A (B is better, one-tailed)
   OR
H₁: p_A ≠ p_B (either can be better, two-tailed)
```

**Step 2 — Choose α and β before seeing data:**
Typical: α = 0.05 (5% false positive rate), power = 1-β = 0.80 (80% chance of detecting a true effect).

**Step 3 — Calculate required sample size:**

```
For a two-sample proportion test:

n = (z_α + z_β)² × [p̄(1-p̄) × 2] / (p_A - p_B)²

where p̄ = (p_A + p_B)/2, z_α and z_β are critical values for the chosen α and power.
```

For α = 0.05 (one-tailed): z_α = 1.645
For β = 0.20 (80% power): z_β = 0.842

**Step 4 — Run the experiment.**
Collect exactly n observations per group. Do NOT peek at results and stop early (this inflates Type I error).

**Step 5 — Compute the test statistic:**
```
z = (p̂_B - p̂_A) / SE_diff

SE_diff = √(p̂_pooled × (1-p̂_pooled) × (1/nA + 1/nB))
         where p̂_pooled = (X_A + X_B)/(nA + nB)
```

**Step 6 — Compare to critical value or compute p-value.**

**Step 7. Estimate the difference with an unpooled interval.**

```
SE_interval = √(p̂_A(1−p̂_A)/n_A + p̂_B(1−p̂_B)/n_B)
Approximate 95% CI = (p̂_B − p̂_A) ± 1.96 × SE_interval
```

This tells you the range of plausible true differences — both statistical significance AND practical magnitude.

---

## Full A/B Test Example

Button A (blue): 480 conversions in 8000 visitors → p̂_A = 0.060.
Button B (green): 544 conversions in 8000 visitors → p̂_B = 0.068.

**H₀:** p_A = p_B. **H₁:** p_A ≠ p_B (two-tailed).

```
p̂_pooled = (480 + 544) / (8000 + 8000) = 1024/16000 = 0.064

SE_diff = √(0.064 × 0.936 × (1/8000 + 1/8000))
        = √(0.0599 × 0.00025)
        = √(0.00001498)
        ≈ 0.00387

z = (0.068 - 0.060) / 0.00387 = 0.008 / 0.00387 ≈ 2.07

p-value (two-tailed) = 2 × (1 - Φ(|z|)) ≈ 0.03871 using unrounded z
```

p = 0.03871 < α = 0.05. Reject H₀.

**95% CI on the difference:**
```
SE_interval = √(0.060 × 0.940/8000 + 0.068 × 0.932/8000) ≈ 0.003869
0.008 ± 1.96 × SE_interval ≈ (0.000416, 0.015584)
```

The approximate 95% interval runs from 0.04 to 1.56 percentage points. The interval procedure has approximately 95% coverage under the sampling assumptions. In this experiment it leaves a wide range of plausible improvements. Compare that range with the minimum improvement you specified before collecting data. [Penn State STAT 200](https://online.stat.psu.edu/stat200/Lesson09)

---

## Common A/B Testing Pitfalls

**Pitfall 1: Peeking (early stopping)**
Stopping the first time a fixed-sample test gives p < 0.05 can raise the experiment-wide Type I error. With ten independent, size-0.05 tests, it is 1 − 0.95¹⁰ ≈ 0.401. Repeated looks at accumulating data share observations. The actual error rate depends on the schedule and stopping rule.

Fix: Decide sample size upfront using a power calculation. Run until you hit it. Or use sequential testing methods (e.g., SPRT, always-valid p-values).

**Pitfall 2: Multiple variants (A/B/C/D testing)**
Running 4 variants and declaring the winner inflates Type I error via multiple comparisons. Use Bonferroni or False Discovery Rate correction when comparing more than 2 groups.

**Pitfall 3: Long-run vs short-run effects**
A/B tests measure the effect during the test period. Users adapt — a "novelty effect" can make B look good initially but fade over time. Consider holdout experiments over longer periods for meaningful changes.

**Pitfall 4: Segment effects**
Button B may be better for mobile users and worse for desktop users. The overall effect can mask an interaction. Specify meaningful groups before the test. Estimate the difference between group effects and account for multiple comparisons when testing several groups.

**Pitfall 5: Survivor bias in selection**
Reporting only experiments with favourable results biases the evidence used for decisions. Record all planned experiments and their outcomes. Identical-treatment A/A tests help check whether the overall pipeline is calibrated. A finite set will show sampling variation around its expected false rejection rate.

---

## The CI-Hypothesis Test Duality

This is one of the deep unifying results of frequentist statistics:

```
Reject H₀: μ = μ₀  (two-tailed at level α)
⟺
μ₀ is NOT in the 100(1-α)% confidence interval for μ
```

The equivalence holds when the interval is constructed by inverting the same family of tests. The two-proportion test above uses a pooled standard error and the approximate interval uses an unpooled one. Near the cutoff, the two procedures can disagree. Report how each result was calculated.

---

## Section Challenge

> ### A/B Test Power and Confidence Intervals
>
> Your e-commerce site has a baseline checkout conversion rate of p_A = 0.04 (4%). You believe a new checkout flow (B) will improve this to p_B = 0.05 (5%) — a 1 percentage-point lift.
>
> **Q1:** Compute the required sample size per group to detect this difference with α = 0.05 (two-tailed) and 80% power. Use the formula:
> n = (z_{α/2} + z_β)² × 2 × p̄(1-p̄) / (p_B - p_A)², where p̄ = (p_A+p_B)/2 = 0.045.
>
> **Q2:** You run the experiment. Results: Group A: 400 conversions in 10,000. Group B: 510 conversions in 10,000. Compute p̂_A and p̂_B. Compute the pooled proportion. Compute the test statistic z and p-value (two-tailed).
>
> **Q3:** Compute the 95% CI on the difference (p_B - p_A). Does it contain 0? Is the result practically meaningful for a business that wants at least 0.5pp improvement to justify the rollout?
>
> **Q4:** In another experiment, your colleague says "p = 0.023 is very significant, so p_B - p_A is at least 1.5pp." Identify the error and explain what the correct interpretation is.
>
> **Q5 (Stretch):** You run 3 variants (A, B, C) simultaneously. All three are pairwise-compared at α = 0.05. What upper bound on the family-wise error rate can you give without assuming independent tests? Propose a Bonferroni correction and identify which quantity the Benjamini-Hochberg procedure controls under its assumptions.

<details>
<summary>Full answers</summary>

```
Q1: Required sample size

p_A = 0.04, p_B = 0.05, p̄ = 0.045
α = 0.05 (two-tailed): z_{α/2} = z_{0.025} = 1.96
80% power (β = 0.20): z_β = z_{0.20} = 0.842

n = (z_{α/2} + z_β)² × 2 × p̄(1-p̄) / (p_B - p_A)²
  = (1.96 + 0.842)² × 2 × 0.045 × 0.955 / (0.05 - 0.04)²
  = (2.802)² × 2 × 0.042975 / (0.01)²
  ≈ 6748.11
Round up to 6749 observations per group under this approximate design formula.

──────────────────────────────────────────────────────

Q2: Test statistic

p̂_A = 400/10000 = 0.04
p̂_B = 510/10000 = 0.051

p̂_pooled = (400 + 510)/(10000 + 10000) = 910/20000 = 0.0455

SE_diff = √(0.0455 × 0.9545 × 0.0002)
        = √(0.00000868595)
        ≈ 0.002947

z = 0.011 / SE_diff ≈ 3.732
p-value (two-tailed) = 2 × (1 − Φ(|z|)) ≈ 0.000190
Reject equality at the 5% level under the stated test assumptions.

──────────────────────────────────────────────────────

Q3: 95% CI and practical significance

For the interval, estimate the two group variances separately:
SE_interval = √(0.04 × 0.96/10000 + 0.051 × 0.949/10000)
            = √(0.0000086799)
            ≈ 0.002946

95% CI on B − A ≈ 0.011 ± 1.96 × SE_interval
               ≈ (0.005226, 0.016774)

The observed lift is 1.1 percentage points. The whole interval is above
the 0.5 percentage point threshold under this model. The lower endpoint
is about 0.523 percentage points, so it clears the threshold narrowly.

──────────────────────────────────────────────────────

Q4: Identifying the error

The claim "p = 0.023 means p_B - p_A is at least 1.5pp" is wrong.

The p-value tells us P(data as extreme | H₀ true).
A small p-value provides evidence AGAINST H₀ being true.
It says NOTHING about the magnitude of the effect.

A tiny effect (e.g., 0.01pp) could have p < 0.001 with a large enough sample.
A large effect could have p = 0.5 with a tiny sample.

The p-value IS NOT:
- The probability the effect is zero
- A measure of the effect size
- Evidence that the effect exceeds any threshold

The correct interpretation: "p = 0.023 means that, IF the two variants had equal
conversion rates, we'd observe a difference this large (or larger) about 2.3% of the time.
This is surprising enough to reject the null at α = 0.05."

To claim the effect is at least 1.5pp, look at the 95% CI lower bound.
If the CI lower bound is > 0.015, THEN you can claim the effect exceeds 1.5pp.

──────────────────────────────────────────────────────

Q5: Multiple comparisons with 3 variants

3 variants → 3 pairwise comparisons: (A vs B), (A vs C), (B vs C).

Every pair shares a group with another pair. The formula 1 − 0.95³
assumes independent rejection events, which the design does not supply.

The union bound gives P(at least one false rejection) ≤ 3 × 0.05 = 0.15.
Bonferroni tests each comparison at 0.05/3. The same union bound then
gives family-wise error at most 0.05 for any dependence between tests.

Benjamini-Hochberg (BH) controls the expected fraction of false
rejections among all rejections, using fraction zero when none reject.
For valid independent p-values, or under the applicable positive
dependence condition, find the largest k with p_(k) ≤ 0.05 × k/3.
Reject all hypotheses in positions 1 through k.

For sorted p-values 0.018, 0.024, 0.078, the largest passing rank is 2.
BH rejects both of the first two despite 0.018 exceeding 0.05/3.
Bonferroni rejects none. The method comparison assumes the BH conditions
hold and does not infer them from the three p-values.
```

[R stats documentation and references for multiple testing](https://search.r-project.org/R/refmans/stats/html/p.adjust.html)

</details>

---

### Reproduce the A/B calculations

Run this block with Python 3. Each row uses independent groups and shows
the signed lift, the pooled z statistic, its two-sided p-value, and the
unpooled 95% interval. The lift and interval are in percentage points.

```python
from math import erfc, sqrt

for label, x_a, n_a, x_b, n_b in (
    ("button", 480, 8000, 544, 8000),
    ("exercise", 400, 10000, 510, 10000),
):
    a = x_a / n_a
    b = x_b / n_b
    lift = b - a
    pooled = (x_a + x_b) / (n_a + n_b)
    se_null = sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    se_interval = sqrt(a * (1 - a) / n_a + b * (1 - b) / n_b)
    z = lift / se_null
    p_value = erfc(abs(z) / sqrt(2))
    lower = 100 * (lift - 1.96 * se_interval)
    upper = 100 * (lift + 1.96 * se_interval)
    print(f"{label}: {100 * lift:+.3f} pp, z={z:.3f}, p={p_value:.6f}, CI=({lower:.3f}, {upper:.3f}) pp")
```

```text
button: +0.800 pp, z=2.067, p=0.038711, CI=(0.042, 1.558) pp
exercise: +1.100 pp, z=3.732, p=0.000190, CI=(0.523, 1.677) pp
```

## The Course in Retrospect: One Big Arc

Twelve chapters, one derivation chain:

```
Axioms (Ch01)
  └─► Counting (Ch02)
        └─► Conditional Probability (Ch03)
              └─► Bayes' Theorem (Ch04)
                    └─► Random Variables / Expectation (Ch05)
                          └─► Discrete Distributions (Ch06)
                                └─► Continuous RVs / PDF (Ch07)
                                      └─► Normal / CLT (Ch08)
                                            └─► Joint Distributions (Ch09)
                                                  └─► Inequalities / LLN (Ch10)
                                                        └─► Hypothesis Testing (Ch11)
                                                              └─► Confidence Intervals / A/B Testing (Ch12)
```

Every result was derived from the Kolmogorov axioms. No formula was given without a proof or derivation. The CLT (Ch08) was the hinge — everything before built to it, everything after uses it.

The three fundamental tools you now have:

| Tool | Question | Core formula |
|------|----------|-------------|
| Confidence Interval | How uncertain is this estimate? | X̄ ± z · σ/√n |
| Hypothesis Test | Could this be noise? | p-value = tail probability for the test statistic under H₀ |
| Power Analysis | How big does n need to be? | n = (z_α + z_β)² σ² / Δ² |

These three underlie every data-driven decision in software engineering: load testing, A/B experiments, monitoring, capacity planning, ML model evaluation.

---

## What Comes Next

This course is the foundation for:

- **Bayesian inference** (replace fixed α with prior distributions → posterior distributions)
- **Linear regression** (E[Y|X] = β₀ + β₁X, with hypothesis tests on β₁)
- **Machine learning theory** (bias-variance tradeoff, VC dimension, PAC learning)
- **Causal inference** (moving from correlation to causation: instrumental variables, DiD, RCTs)
- **Time series** (autocorrelation, ARIMA, spectral analysis)

---

> [← 11 Hypothesis Testing & p-values](11_Hypothesis_Testing_P_Values.md) | [Course Index](README.md)
