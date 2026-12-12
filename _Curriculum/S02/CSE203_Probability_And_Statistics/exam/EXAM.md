# Final exam. Probability and statistics

Allow 90 minutes. The exam is worth 100 points. A calculator and standard normal table are allowed. For calculation questions show the model, intermediate steps, and units where applicable. Use `Φ(−2) ≈ 0.0228`, `Φ(−1.77) ≈ 0.0384`, and `z₀.₉₇₅ ≈ 1.96` if needed.

## Questions

1. **Sampling and conditioning (25 points).** A review queue has four complete reports and three incomplete reports. Select two different reports uniformly. Compute the probability both reports are incomplete and the probability at least one is incomplete. Given that the sample contains at least one incomplete report, compute the probability both are incomplete. Then replace the first selected report before the second draw. Compute the new probability both draws are incomplete and explain which assumption changed.
2. **Joint distributions (25 points).** Two integration checks return 1 for a failed check and 0 otherwise. The joint probabilities for `(X,Y) = (0,0), (0,1), (1,0), (1,1)` are 0.65, 0.10, 0.15, and 0.10. Find the two failure probabilities, the covariance, and whether the checks are independent. Derive the mean and variance of the number of failures. Explain how treating the checks as independent would affect that variance.
3. **Bounds and the CLT (25 points).** Independent runs of a process have a common distribution with mean 80 ms and standard deviation 20 ms. For the mean of 100 runs, give a Chebyshev bound and a normal approximation for the probability that it differs from 80 ms by at least 4 ms. Explain which calculation provides a guarantee under the stated assumptions. Find the smallest integer sample size for which Chebyshev gives a bound of at most 0.10.
4. **Evaluate a change (25 points).** Independent groups A and B have 100 and 125 successes, respectively, in 1,000 observations each. Use a two-sided pooled z test for equality and an unpooled 95% interval for B minus A. Give the estimates and conclusions at level 0.05. A rollout requires evidence of a lift greater than one percentage point. Does your interval support it? A second outcome was tested against the same control and both tests were planned. Give a Bonferroni cutoff for the two tests and explain why it applies despite the shared group.

## Model answers and marking

<details>
<summary>Answers</summary>

1. The unordered sample space contains `C(7,2) = 21` equally likely pairs (5). Both incomplete gives `C(3,2)/21 = 1/7` (4). No incomplete gives `C(4,2)/21 = 2/7`, so at least one gives `5/7` (5). Both implies at least one, yielding the conditional probability `(1/7)/(5/7) = 1/5` (5). With replacement the two events are independent and both have probability `3/7`, so the result is `9/49` (6).
2. The marginals are `P(X=1)=0.25` and `P(Y=1)=0.20` (4). Their joint failure probability 0.10 differs from the product 0.05, so they are dependent. The covariance is `0.10 − 0.05 = 0.05` (7). The expected number of failures is 0.45 (4). The variance is `0.25×0.75 + 0.20×0.80 + 2×0.05 = 0.4475` (7). Independence would drop the covariance contribution and underestimate the variance by 0.10 (3).
3. Independence gives sample mean variance `400/100 = 4 ms²` and standard error 2 ms (5). The Chebyshev bound is `4/16 = 0.25` (5). The CLT estimate is `2Φ(−2) ≈ 0.0455`. The supplied rounded value gives 0.0456, which also earns full credit (5). Chebyshev gives an upper bound without assuming normal runtimes. The normal result is an approximation with accuracy that depends on the distribution and size (5). Solve `400/(16n) ≤ 0.10`, giving minimum `n = 250`. This gives a bound of exactly 0.10 (5).
4. Rates are 0.100 and 0.125, for a lift of 0.025 (4). Pooled rate is 0.1125. Pooled SE is approximately 0.01413, so `z ≈ 1.77`, `p ≈ 0.077`, and the test fails to reject at 0.05 (7). The unpooled SE is approximately 0.01412. The interval is approximately `(−0.0027, 0.0527)` as proportions (6). The interval includes values below 0.01, so it does not establish the threshold (4). Bonferroni uses `0.05/2 = 0.025` because the union bound for false rejection events does not require independence (4).

</details>
