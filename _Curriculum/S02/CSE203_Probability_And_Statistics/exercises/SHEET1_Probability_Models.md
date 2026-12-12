# Sheet 1. Choose and check a probability model

Allow 65 minutes. This sheet is worth 30 points. State the sample space or assumptions that justify each calculation. You can use the chapters and a calculator. Try all three problems before opening the answers.

## Problems

1. **Sample without replacement (10 points).** A build produces six artifacts. Two have checksum failures. A verifier selects three different artifacts uniformly from the six. Find the probability that it selects exactly one faulty artifact. Find the probability that it selects at least one. If the verifier instead makes three independent picks with replacement, compute the new probability that it sees a faulty artifact at least once.
2. **Explain an alert (10 points).** Of 10,000 test jobs, 200 have a genuine product regression. An alert fires for 90% of the jobs with regressions and 4% of the other jobs. Draw a two-by-two table, compute the probability that an alerted job has a regression, and give the expected number of missed regressions per 10,000 jobs. Keep both alert rates fixed and find the smallest regression prevalence for which at least half of alerts are genuine.
3. **Check an availability model (10 points).** A batch has 8 independent validation requests, each with a 1/4 probability of being retried once. Give the probability of exactly 2 retries, the expected number of retries, and its variance. Next suppose all 8 requests share one dependency and retry together with probability 1/4. Compute the same quantities. Identify the assumption that explains the difference.

<details>
<summary>Worked answers and marking</summary>

1. There are `C(6,3) = 20` equally likely subsets. Exactly one fault gives `C(2,1) × C(4,2) = 12` subsets, for `3/5` (4 points). No fault gives `C(4,3) = 4` subsets, so at least one has probability `1 − 4/20 = 4/5` (3 points). The independent picks each avoid both faults with probability `4/6`, so the new result is `1 − (4/6)^3 = 19/27` (3 points).
2. Each cell is the class total multiplied by its relevant conditional rate (3 points).

   | Job outcome | Alert | No alert |
   | --- | ---: | ---: |
   | Regression | 180 | 20 |
   | No regression | 392 | 9408 |

   There are 572 alerts, so the posterior probability is `180/572 = 45/143 ≈ 31.47%` (2 points). The expected number of missed regressions is 20 (1 point). For prevalence `p`, half the alerts are genuine when true alerts and false alerts are equally frequent. Solve `0.90p ≥ 0.04(1 − p)` to get `p ≥ 2/47 ≈ 4.26%` (4 points).
3. With independent retries, `X ~ Binomial(8, 1/4)`. Then `P(X = 2) = C(8,2)(1/4)^2(3/4)^6 = 5103/16384 ≈ 0.3115` (3 points). The mean is `8 × 1/4 = 2` and the variance is `8 × (1/4) × (3/4) = 3/2` (2 points). With a shared dependency, `X` is 8 with probability 1/4 and 0 otherwise. Exactly two retries has probability zero. The mean is 2 and variance is `64 × (1/4) × (3/4) = 12` (3 points). Linearity of expectation applies in both cases. Under independence the retry indicators have zero covariance. In the shared case their covariance terms increase the variance (2 points).

</details>
