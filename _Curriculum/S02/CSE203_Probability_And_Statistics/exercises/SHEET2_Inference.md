# Sheet 2. Distinguish evidence from a decision

Allow 60 minutes. This sheet is worth 30 points. Use a calculator and a standard normal table or Python. Show which probability model and standard error you use.

## Problems

1. **A bound and an approximation (10 points).** Each of 64 independent jobs has mean runtime 12 seconds and standard deviation 4 seconds. Let the job runtimes have a common distribution. Bound the probability that the sample mean differs from 12 by at least 1 second with Chebyshev's inequality. Estimate it with the CLT. Explain how to report both numbers when the runtime distribution is unknown.
2. **A fixed experiment (10 points).** Capability A succeeds for 210 of 3,000 users. Capability B succeeds for 255 of 3,000 independently assigned users. Compute the observed lift, the two-sided pooled z-test p-value, and the unpooled 95% interval. A rollout is worthwhile only if the improvement is greater than 1 percentage point. Does the 95% interval establish that?
3. **Choose an error rate (10 points).** A test plan specifies four comparisons of four proposed changes against the same control. The p-values are 0.006, 0.018, 0.024, and 0.069. Apply Bonferroni at family-wise level 0.05. Derive the family-wise guarantee. A colleague proposes computing the joint false rejection probability as if the four test statistics were independent. Explain the problem.

<details>
<summary>Worked answers and marking</summary>

1. The mean is 12 and the variance of the sample mean is `16/64 = 0.25` square seconds (3 points). Chebyshev gives probability at most `0.25 / 1² = 0.25` (3 points). The standard error is 0.5 second. The event lies at least two standard errors away, so the normal estimate is `2Φ(−2) ≈ 0.0455` (2 points). The bound holds for the stated finite variance. The estimate uses a normal approximation whose accuracy depends on the underlying distribution and sample size (2 points).
2. A succeeds at 7%, B at 8.5%, so B minus A is 1.5 percentage points (2 points). The pooled success proportion is `465/6000 = 0.0775`. The pooled standard error is about 0.006904, yielding `z ≈ 2.173` and `p ≈ 0.0298` (4 points). The unpooled standard error is about 0.006901 and the interval is approximately 0.147 to 2.853 percentage points (3 points). The interval includes effects smaller than one percentage point. It does not establish the rollout threshold (1 point).
3. The per-comparison cutoff is `0.05/4 = 0.0125`. Only 0.006 passes (4 points). For each true null, the chance it passes is at most 0.0125. The union bound sums these probabilities, giving at most `4 × 0.0125 = 0.05` (4 points). The shared control contributes to all four comparisons, so the statistics generally depend on one another. With independent tests whose true-null rejection rates all equal 0.0125, the exact family-wise probability would be `1 − (1 − 0.0125)^4 ≈ 0.04907`. The Bonferroni bound above holds for dependent tests as well (2 points).

</details>
